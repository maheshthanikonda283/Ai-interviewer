"""Interview REST APIs and Voice STT/TTS endpoints."""

from fastapi import APIRouter, Depends, File, Form, HTTPException, Response, UploadFile
from sqlalchemy.orm import Session

from ai.openai_client import ai_client
from core.security import get_current_user
from database.session import get_db
from models.entities import Interview, InterviewQuestion, InterviewSession, User
from schemas.schemas import (
    CopilotHintRequest,
    InterviewAnswerRequest,
    InterviewCreateRequest,
    InterviewEndRequest,
    InterviewEvaluateRequest,
    InterviewNextQuestionRequest,
    InterviewStartRequest,
)
from services.interview_service import (
    create_next_question,
    end_interview_session,
    generate_copilot_hints,
    start_interview_session,
    submit_and_evaluate_answer,
)

router = APIRouter(tags=["Mock Interview & Voice"])


@router.post("/interview/create")
def create_interview(
    payload: InterviewCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    interview = Interview(
        user_id=current_user.id,
        job_role=payload.job_role,
        experience_level=payload.experience_level,
        category=payload.category,
        difficulty=payload.difficulty,
        duration_minutes=payload.duration_minutes,
        mode=payload.mode,
        language=payload.language,
        target_company=payload.target_company,
        copilot_enabled=payload.copilot_enabled,
        resume_id=payload.resume_id,
        job_description_id=payload.job_description_id,
        status="created",
    )
    db.add(interview)
    db.commit()
    db.refresh(interview)
    return {
        "id": interview.id,
        "job_role": interview.job_role,
        "category": interview.category,
        "difficulty": interview.difficulty,
        "mode": interview.mode,
        "language": interview.language,
        "status": interview.status,
        "copilot_enabled": interview.copilot_enabled,
        "created_at": interview.created_at.isoformat(),
    }


@router.post("/interview/start")
def start_interview(
    payload: InterviewStartRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    interview = db.query(Interview).filter(Interview.id == payload.interview_id, Interview.user_id == current_user.id).first()
    if not interview:
        raise HTTPException(status_code=404, detail="Interview not found.")
    try:
        return start_interview_session(db, interview, current_user)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.post("/interview/answer")
def submit_answer(
    payload: InterviewAnswerRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    interview = db.query(Interview).filter(Interview.id == payload.interview_id, Interview.user_id == current_user.id).first()
    if not interview:
        raise HTTPException(status_code=404, detail="Interview not found.")
    question = (
        db.query(InterviewQuestion)
        .filter(InterviewQuestion.id == payload.question_id, InterviewQuestion.interview_id == interview.id)
        .first()
    )
    if not question:
        raise HTTPException(status_code=404, detail="Question not found.")

    return submit_and_evaluate_answer(
        db=db,
        interview=interview,
        question=question,
        user=current_user,
        answer_text=payload.answer_text,
        duration_seconds=payload.duration_seconds,
        voice_metrics=payload.voice_metrics,
    )


@router.post("/interview/evaluate")
def evaluate_existing_answer(
    payload: InterviewEvaluateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    interview = db.query(Interview).filter(Interview.id == payload.interview_id, Interview.user_id == current_user.id).first()
    if not interview:
        raise HTTPException(status_code=404, detail="Interview not found.")
    question = (
        db.query(InterviewQuestion)
        .filter(InterviewQuestion.id == payload.question_id, InterviewQuestion.interview_id == interview.id)
        .first()
    )
    if not question or not question.answer:
        raise HTTPException(status_code=404, detail="Question or answer not found.")

    return submit_and_evaluate_answer(
        db=db,
        interview=interview,
        question=question,
        user=current_user,
        answer_text=question.answer.answer_text,
        duration_seconds=question.answer.duration_seconds,
        voice_metrics=question.answer.voice_metrics,
    )


@router.post("/interview/next-question")
def next_question(
    payload: InterviewNextQuestionRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    interview = db.query(Interview).filter(Interview.id == payload.interview_id, Interview.user_id == current_user.id).first()
    if not interview:
        raise HTTPException(status_code=404, detail="Interview not found.")
    if interview.status == "completed":
        raise HTTPException(status_code=400, detail="Interview is already completed.")
    return create_next_question(db, interview, current_user)


@router.post("/interview/end")
def end_interview(
    payload: InterviewEndRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    interview = db.query(Interview).filter(Interview.id == payload.interview_id, Interview.user_id == current_user.id).first()
    if not interview:
        raise HTTPException(status_code=404, detail="Interview not found.")
    summary = end_interview_session(db, interview, current_user)
    return {"interview_id": interview.id, "status": interview.status, "summary": summary}


@router.post("/interview/{interview_id}/pause")
def pause_interview(
    interview_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    interview = db.query(Interview).filter(Interview.id == interview_id, Interview.user_id == current_user.id).first()
    if not interview:
        raise HTTPException(status_code=404, detail="Interview not found.")
    interview.status = "paused"
    session = db.query(InterviewSession).filter(InterviewSession.interview_id == interview.id).first()
    if session:
        session.is_paused = True
    db.commit()
    return {"status": "paused"}


@router.post("/interview/{interview_id}/resume")
def resume_interview(
    interview_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    interview = db.query(Interview).filter(Interview.id == interview_id, Interview.user_id == current_user.id).first()
    if not interview:
        raise HTTPException(status_code=404, detail="Interview not found.")
    interview.status = "in_progress"
    session = db.query(InterviewSession).filter(InterviewSession.interview_id == interview.id).first()
    if session:
        session.is_paused = False
    db.commit()
    return {"status": "in_progress"}


@router.post("/interview/copilot")
def copilot_hint(
    payload: CopilotHintRequest,
    current_user: User = Depends(get_current_user),
):
    return generate_copilot_hints(
        question_text=payload.question_text,
        partial_answer=payload.partial_answer,
        category=payload.category,
        language=payload.language,
    )


@router.get("/interview/history")
def interview_history(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    interviews = (
        db.query(Interview)
        .filter(Interview.user_id == current_user.id)
        .order_by(Interview.created_at.desc())
        .all()
    )
    return [
        {
            "id": iv.id,
            "job_role": iv.job_role,
            "experience_level": iv.experience_level,
            "category": iv.category,
            "difficulty": iv.difficulty,
            "mode": iv.mode,
            "language": iv.language,
            "target_company": iv.target_company,
            "status": iv.status,
            "overall_score": iv.overall_score,
            "technical_score": iv.technical_score,
            "communication_score": iv.communication_score,
            "question_count": len(iv.questions),
            "created_at": iv.created_at.isoformat(),
            "ended_at": iv.ended_at.isoformat() if iv.ended_at else None,
        }
        for iv in interviews
    ]


@router.get("/interview/{interview_id}")
def get_interview_detail(
    interview_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    iv = db.query(Interview).filter(Interview.id == interview_id, Interview.user_id == current_user.id).first()
    if not iv:
        raise HTTPException(status_code=404, detail="Interview not found.")

    questions_out = []
    for q in sorted(iv.questions, key=lambda x: x.order_index):
        ans = q.answer
        ev = ans.evaluation if ans else None
        questions_out.append({
            "id": q.id,
            "order_index": q.order_index,
            "question_text": q.question_text,
            "topic": q.topic,
            "difficulty": q.difficulty,
            "question_type": q.question_type,
            "is_follow_up": q.is_follow_up,
            "answer": {
                "id": ans.id,
                "answer_text": ans.answer_text,
                "duration_seconds": ans.duration_seconds,
                "voice_metrics": ans.voice_metrics,
            } if ans else None,
            "evaluation": {
                "score": ev.score,
                "technical_correctness": ev.technical_correctness,
                "relevance": ev.relevance,
                "completeness": ev.completeness,
                "communication_clarity": ev.communication_clarity,
                "strengths": ev.strengths,
                "weaknesses": ev.weaknesses,
                "missing_concepts": ev.missing_concepts,
                "technical_corrections": ev.technical_corrections,
                "suggested_improvements": ev.suggested_improvements,
                "improved_sample_answer": ev.improved_sample_answer,
                "star_breakdown": ev.star_breakdown,
                "follow_up_question": ev.follow_up_question,
                "ai_mode_used": ev.ai_mode_used,
            } if ev else None,
        })

    return {
        "id": iv.id,
        "job_role": iv.job_role,
        "experience_level": iv.experience_level,
        "category": iv.category,
        "difficulty": iv.difficulty,
        "duration_minutes": iv.duration_minutes,
        "mode": iv.mode,
        "language": iv.language,
        "target_company": iv.target_company,
        "copilot_enabled": iv.copilot_enabled,
        "status": iv.status,
        "overall_score": iv.overall_score,
        "technical_score": iv.technical_score,
        "communication_score": iv.communication_score,
        "summary_report": iv.summary_report,
        "questions": questions_out,
        "created_at": iv.created_at.isoformat(),
    }


@router.post("/voice/transcribe")
async def transcribe_voice(
    audio: UploadFile = File(...),
    language: str = Form("English"),
    current_user: User = Depends(get_current_user),
):
    data = await audio.read()
    if not data:
        raise HTTPException(status_code=400, detail="Empty audio payload.")
    if ai_client.mode == "openai":
        try:
            text = ai_client.transcribe_audio(data, filename=audio.filename or "speech.webm", language=language)
            return {"transcript": text, "provider": "openai-whisper"}
        except Exception as exc:
            raise HTTPException(status_code=502, detail=f"Speech transcription failed: {exc}")
    return {
        "transcript": "",
        "provider": "browser-fallback",
        "message": "OpenAI API key not configured; use browser Web Speech API for live transcription.",
    }


@router.post("/voice/tts")
def synthesize_speech(
    text: str = Form(...),
    voice: str = Form("alloy"),
    current_user: User = Depends(get_current_user),
):
    if ai_client.mode == "openai":
        try:
            audio_bytes = ai_client.text_to_speech(text[:4000], voice=voice)
            return Response(content=audio_bytes, media_type="audio/mpeg")
        except Exception as exc:
            raise HTTPException(status_code=502, detail=f"TTS failed: {exc}")
    raise HTTPException(status_code=503, detail="OpenAI TTS not configured; use browser speechSynthesis fallback.")
