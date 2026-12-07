"""Real-time WebSocket endpoint for live interviews, transcription updates, and adaptive AI turns."""

import json
from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Query
from sqlalchemy.orm import Session

from core.security import decode_token
from database.session import SessionLocal
from models.entities import Interview, InterviewQuestion, User
from services.interview_service import (
    create_next_question,
    end_interview_session,
    generate_copilot_hints,
    start_interview_session,
    submit_and_evaluate_answer,
)

router = APIRouter()


@router.websocket("/ws/interview/{interview_id}")
async def interview_websocket(
    websocket: WebSocket,
    interview_id: int,
    token: str = Query(...),
):
    payload = decode_token(token)
    if not payload or payload.get("type") != "access":
        await websocket.close(code=4001)
        return

    user_id = int(payload["sub"])
    db: Session = SessionLocal()

    try:
        user = db.query(User).filter(User.id == user_id, User.is_active == True).first()
        interview = db.query(Interview).filter(Interview.id == interview_id, Interview.user_id == user_id).first()
        if not user or not interview:
            await websocket.close(code=4004)
            return

        await websocket.accept()
        await websocket.send_json({
            "type": "connected",
            "interview_id": interview.id,
            "status": interview.status,
            "copilot_enabled": interview.copilot_enabled,
        })

        while True:
            raw_msg = await websocket.receive_text()
            msg = json.loads(raw_msg)
            event = msg.get("type")

            if event == "start":
                res = start_interview_session(db, interview, user)
                await websocket.send_json({"type": "question", **res})

            elif event == "transcript_partial":
                # Echo/acknowledge incremental transcription and optionally provide copilot hints
                partial = msg.get("text", "")
                await websocket.send_json({"type": "transcript_ack", "text": partial})
                if interview.copilot_enabled and len(partial.split()) >= 5:
                    q_id = msg.get("question_id")
                    q = db.query(InterviewQuestion).filter(InterviewQuestion.id == q_id).first()
                    if q:
                        hints = generate_copilot_hints(q.question_text, partial, interview.category, interview.language)
                        await websocket.send_json({"type": "copilot_hints", "hints": hints})

            elif event == "submit_answer":
                q_id = msg.get("question_id")
                answer_text = (msg.get("answer_text") or "").strip()
                duration_seconds = float(msg.get("duration_seconds", 0.0))
                voice_metrics = msg.get("voice_metrics")

                q = (
                    db.query(InterviewQuestion)
                    .filter(InterviewQuestion.id == q_id, InterviewQuestion.interview_id == interview.id)
                    .first()
                )
                if not q or not answer_text:
                    await websocket.send_json({"type": "error", "message": "Valid question_id and answer_text required."})
                    continue

                await websocket.send_json({"type": "status", "state": "evaluating"})
                eval_res = submit_and_evaluate_answer(
                    db=db,
                    interview=interview,
                    question=q,
                    user=user,
                    answer_text=answer_text,
                    duration_seconds=duration_seconds,
                    voice_metrics=voice_metrics,
                )
                await websocket.send_json({"type": "evaluation", "question_id": q.id, **eval_res})

                if msg.get("auto_next", True):
                    await websocket.send_json({"type": "status", "state": "generating_question"})
                    next_q = create_next_question(db, interview, user)
                    await websocket.send_json({"type": "question", "interview_id": interview.id, "question": next_q})

            elif event == "next_question":
                next_q = create_next_question(db, interview, user)
                await websocket.send_json({"type": "question", "interview_id": interview.id, "question": next_q})

            elif event == "pause":
                interview.status = "paused"
                db.commit()
                await websocket.send_json({"type": "status", "state": "paused"})

            elif event == "resume":
                interview.status = "in_progress"
                db.commit()
                await websocket.send_json({"type": "status", "state": "in_progress"})

            elif event == "end":
                summary = end_interview_session(db, interview, user)
                await websocket.send_json({"type": "completed", "summary": summary})

            elif event == "ping":
                await websocket.send_json({"type": "pong"})

    except WebSocketDisconnect:
        pass
    finally:
        db.close()
