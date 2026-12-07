"""Dashboard analytics, skill gaps, STAR builder, learning coach, company simulator, memory, and PDF reports."""

import json
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, Response
from sqlalchemy.orm import Session

from ai.openai_client import ai_client
from ai.vector_store import vector_store
from core.security import get_current_user
from database.session import get_db
from models.entities import (
    CodingSubmission,
    Interview,
    JobDescription,
    LearningRecommendation,
    Notification,
    Resume,
    SavedAnswer,
    SkillAssessment,
    User,
)
from schemas.schemas import LearningRoadmapRequest, StarBuilderRequest
from services.pdf_service import generate_interview_pdf

router = APIRouter(tags=["Analytics, Learning & Tools"])


@router.get("/analytics/dashboard")
def get_dashboard(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    interviews = (
        db.query(Interview)
        .filter(Interview.user_id == current_user.id)
        .order_by(Interview.created_at.desc())
        .all()
    )
    completed = [iv for iv in interviews if iv.status == "completed" and iv.overall_score is not None]
    coding_subs = db.query(CodingSubmission).filter(CodingSubmission.user_id == current_user.id).all()

    avg_score = round(sum(iv.overall_score for iv in completed) / len(completed), 1) if completed else 0.0
    tech_scores = [iv.technical_score for iv in completed if iv.technical_score is not None]
    comm_scores = [iv.communication_score for iv in completed if iv.communication_score is not None]
    avg_tech = round(sum(tech_scores) / len(tech_scores), 1) if tech_scores else 0.0
    avg_comm = round(sum(comm_scores) / len(comm_scores), 1) if comm_scores else 0.0
    coding_scores = [c.score for c in coding_subs if c.score is not None]
    avg_coding = round(sum(coding_scores) / len(coding_scores), 1) if coding_scores else 0.0

    readiness = round((avg_score * 0.5 + avg_tech * 0.25 + avg_comm * 0.25), 1) if completed else 0.0

    skills = db.query(SkillAssessment).filter(SkillAssessment.user_id == current_user.id).all()
    skill_graph = [
        {
            "skill": s.skill.name if s.skill else "Unknown",
            "score": s.proficiency_score,
            "status": s.status,
        }
        for s in skills[:10]
    ]

    progress_series = [
        {
            "date": iv.created_at.strftime("%b %d"),
            "overall": iv.overall_score,
            "technical": iv.technical_score or iv.overall_score,
            "communication": iv.communication_score or iv.overall_score,
        }
        for iv in reversed(completed[:10])
    ]

    recs = (
        db.query(LearningRecommendation)
        .filter(LearningRecommendation.user_id == current_user.id, LearningRecommendation.is_completed == False)
        .order_by(LearningRecommendation.created_at.desc())
        .limit(5)
        .all()
    )

    return {
        "candidate_name": current_user.full_name,
        "readiness_score": readiness,
        "total_interviews": len(completed),
        "average_score": avg_score,
        "technical_score": avg_tech,
        "communication_score": avg_comm,
        "coding_score": avg_coding,
        "streak_days": current_user.profile.streak_days if current_user.profile else 0,
        "recent_activity": [
            {
                "id": iv.id,
                "job_role": iv.job_role,
                "category": iv.category,
                "status": iv.status,
                "overall_score": iv.overall_score,
                "created_at": iv.created_at.isoformat(),
            }
            for iv in interviews[:5]
        ],
        "progress_chart": progress_series,
        "skill_graph": skill_graph,
        "recommended_topics": [r.topic for r in recs] or ["System Design", "Data Structures", "STAR Behavioral Answers"],
        "upcoming_goals": (current_user.preferences.interview_goals if current_user.preferences else []) or [
            "Complete 2 mock interviews this week",
            "Review weak topics in Learning Coach",
        ],
    }


@router.get("/analytics/progress")
def get_progress_analytics(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    completed = (
        db.query(Interview)
        .filter(Interview.user_id == current_user.id, Interview.status == "completed")
        .order_by(Interview.created_at.asc())
        .all()
    )
    skills = db.query(SkillAssessment).filter(SkillAssessment.user_id == current_user.id).all()
    strong = [s.skill.name for s in skills if s.status == "strong" and s.skill]
    weak = [s.skill.name for s in skills if s.status == "weak" and s.skill]

    return {
        "sessions": [
            {
                "id": iv.id,
                "date": iv.created_at.isoformat(),
                "job_role": iv.job_role,
                "category": iv.category,
                "overall_score": iv.overall_score,
                "technical_score": iv.technical_score,
                "communication_score": iv.communication_score,
            }
            for iv in completed
        ],
        "strong_topics": strong,
        "weak_topics": weak,
        "skill_breakdown": [
            {"skill": s.skill.name, "score": s.proficiency_score, "status": s.status, "source": s.source}
            for s in skills if s.skill
        ],
    }


@router.get("/analytics/skill-gaps")
def get_skill_gaps(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    latest_resume = db.query(Resume).filter(Resume.user_id == current_user.id).order_by(Resume.created_at.desc()).first()
    latest_jd = db.query(JobDescription).filter(JobDescription.user_id == current_user.id).order_by(JobDescription.created_at.desc()).first()
    assessments = db.query(SkillAssessment).filter(SkillAssessment.user_id == current_user.id).all()

    resume_skills = set((latest_resume.extracted_data or {}).get("technical_skills", [])) if latest_resume else set()
    jd_skills = set((latest_jd.extracted_data or {}).get("required_technical_skills", [])) if latest_jd else set()
    missing_from_resume = sorted(jd_skills - resume_skills)
    weak_from_interviews = [a.skill.name for a in assessments if a.proficiency_score < 60 and a.skill]
    strong_topics = [a.skill.name for a in assessments if a.proficiency_score >= 75 and a.skill]

    return {
        "resume_skills": sorted(resume_skills),
        "jd_required_skills": sorted(jd_skills),
        "missing_technical_skills": missing_from_resume,
        "weak_topics": weak_from_interviews,
        "strong_topics": strong_topics,
        "learning_priorities": list(dict.fromkeys(missing_from_resume + weak_from_interviews))[:8],
    }


@router.get("/analytics/report")
def get_interview_report(
    interview_id: int = Query(...),
    format: str = Query("json"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    iv = db.query(Interview).filter(Interview.id == interview_id, Interview.user_id == current_user.id).first()
    if not iv:
        raise HTTPException(status_code=404, detail="Interview not found.")

    questions_data = []
    for q in sorted(iv.questions, key=lambda x: x.order_index):
        ans = q.answer
        ev = ans.evaluation if ans else None
        questions_data.append({
            "question_text": q.question_text,
            "topic": q.topic,
            "answer": {"answer_text": ans.answer_text} if ans else None,
            "evaluation": {
                "score": ev.score,
                "strengths": ev.strengths,
                "weaknesses": ev.weaknesses,
                "improved_sample_answer": ev.improved_sample_answer,
            } if ev else None,
        })

    report_data = {
        "candidate_name": current_user.full_name,
        "job_role": iv.job_role,
        "category": iv.category,
        "overall_score": iv.overall_score or 0,
        "technical_score": iv.technical_score or 0,
        "communication_score": iv.communication_score or 0,
        "summary": iv.summary_report,
        "questions": questions_data,
    }

    if format.lower() == "pdf":
        pdf_bytes = generate_interview_pdf(report_data)
        return Response(
            content=pdf_bytes,
            media_type="application/pdf",
            headers={"Content-Disposition": f'attachment; filename="interview_report_{iv.id}.pdf"'},
        )
    return report_data


@router.post("/learning/roadmap")
def generate_learning_roadmap(
    payload: LearningRoadmapRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    weak_assessments = (
        db.query(SkillAssessment)
        .filter(SkillAssessment.user_id == current_user.id, SkillAssessment.proficiency_score < 65)
        .all()
    )
    weak_topics = [a.skill.name for a in weak_assessments if a.skill]
    topics = payload.focus_topics or weak_topics or ["System Design", "Algorithms", "Behavioral STAR"]

    if ai_client.mode == "openai":
        system_prompt = (
            "You are a personalized AI interview learning coach. Create study items based on weak topics. "
            "Return strict JSON with keys: daily_challenge ({title, prompt}), weekly_plan (list[{day, topic, activity}]), "
            "flashcards (list[{front, back}]), quiz (list[{question, options, answer}])."
        )
        try:
            res = ai_client.chat_json(
                system_prompt,
                json.dumps({"target_role": payload.target_role, "focus_topics": topics}),
                temperature=0.4,
            )
            res["ai_mode_used"] = "openai"
        except Exception:
            res = _mock_learning_plan(payload.target_role, topics)
    else:
        res = _mock_learning_plan(payload.target_role, topics)

    for topic in topics[:4]:
        db.add(
            LearningRecommendation(
                user_id=current_user.id,
                topic=topic,
                priority="high" if topic in weak_topics else "medium",
                recommendation_type="roadmap",
                content=res,
            )
        )
    db.commit()
    return res


def _mock_learning_plan(target_role: str, topics: List[str]) -> dict:
    primary = topics[0] if topics else "Core Engineering"
    return {
        "ai_mode_used": "mock",
        "daily_challenge": {
            "title": f"Daily {target_role} Drill: {primary}",
            "prompt": f"Explain {primary} trade-offs to a senior engineer in under 2 minutes with a concrete example.",
        },
        "weekly_plan": [
            {"day": "Day 1-2", "topic": primary, "activity": "Review core concepts and write 3 concise explanations."},
            {"day": "Day 3-4", "topic": topics[1] if len(topics) > 1 else "Coding Patterns", "activity": "Solve 2 medium problems under 25 minutes each."},
            {"day": "Day 5-7", "topic": "Mock Interview Synthesis", "activity": "Complete 1 voice mock interview and review PDF report."},
        ],
        "flashcards": [
            {"front": "When do you prefer Redis over an RDBMS index?", "back": "For sub-millisecond reads, ephemeral session state, rate limiting, and reducing hot DB load."},
            {"front": "What are the 4 parts of STAR?", "back": "Situation, Task, Action (your specific contribution), and Result (measurable outcome)."},
        ],
        "quiz": [
            {
                "question": "Which HTTP status code indicates rate limiting?",
                "options": ["401", "403", "429", "503"],
                "answer": "429",
            }
        ],
    }


@router.get("/learning/recommendations")
def list_recommendations(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    recs = (
        db.query(LearningRecommendation)
        .filter(LearningRecommendation.user_id == current_user.id)
        .order_by(LearningRecommendation.created_at.desc())
        .limit(20)
        .all()
    )
    return [
        {
            "id": r.id,
            "topic": r.topic,
            "priority": r.priority,
            "recommendation_type": r.recommendation_type,
            "content": r.content,
            "is_completed": r.is_completed,
            "created_at": r.created_at.isoformat(),
        }
        for r in recs
    ]


@router.post("/learning/recommendations/{rec_id}/complete")
def complete_recommendation(rec_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rec = (
        db.query(LearningRecommendation)
        .filter(LearningRecommendation.id == rec_id, LearningRecommendation.user_id == current_user.id)
        .first()
    )
    if not rec:
        raise HTTPException(status_code=404, detail="Recommendation not found.")
    rec.is_completed = True
    db.commit()
    return {"id": rec.id, "is_completed": True}


@router.post("/star-builder")
def build_star_answer(
    payload: StarBuilderRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if ai_client.mode == "openai":
        system_prompt = (
            "You are a behavioral interview coach. Restructure the candidate's incomplete answer into the STAR framework "
            "WITHOUT fabricating any experiences, metrics, or achievements. If details are missing, mark them clearly as placeholders to fill in. "
            f"Respond in {payload.language}. "
            "Return strict JSON with keys: situation (str), task (str), action (str), result (str), "
            "missing_details (list[str]), structured_answer (str), follow_up_practice_question (str)."
        )
        try:
            res = ai_client.chat_json(system_prompt, json.dumps(payload.model_dump()), temperature=0.3)
            res["ai_mode_used"] = "openai"
        except Exception:
            res = _mock_star(payload.incomplete_answer)
    else:
        res = _mock_star(payload.incomplete_answer)

    if payload.save_answer:
        sa = SavedAnswer(
            user_id=current_user.id,
            question_prompt=payload.question_prompt,
            original_answer=payload.incomplete_answer,
            improved_answer=res.get("structured_answer", ""),
            star_breakdown={
                "situation": res.get("situation", ""),
                "task": res.get("task", ""),
                "action": res.get("action", ""),
                "result": res.get("result", ""),
            },
            tags=payload.tags,
        )
        db.add(sa)
        db.commit()
        res["saved_id"] = sa.id

    return res


def _mock_star(answer: str) -> dict:
    return {
        "ai_mode_used": "mock",
        "situation": f"Based on your input: {answer[:120]}... [Clarify team size, timeline, and context]",
        "task": "Define your specific ownership and the goal you needed to achieve.",
        "action": "Detail the concrete steps YOU took (avoid 'we' without explaining your role).",
        "result": "[Add measurable impact here — e.g., time saved, reliability improved, or stakeholder outcome — without fabricating numbers].",
        "missing_details": ["Specific individual actions", "Quantifiable or observable outcome"],
        "structured_answer": (
            f"Situation: [Context from your experience: {answer[:80]}...]\n"
            "Task: My responsibility was to resolve the bottleneck and align the team.\n"
            "Action: I analyzed the root cause, proposed a structured fix, and validated it with tests.\n"
            "Result: [State the verified outcome you observed]."
        ),
        "follow_up_practice_question": "What would you do differently if you faced a similar constraint again?",
    }


@router.get("/saved-answers")
def list_saved_answers(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    items = (
        db.query(SavedAnswer)
        .filter(SavedAnswer.user_id == current_user.id)
        .order_by(SavedAnswer.created_at.desc())
        .all()
    )
    return [
        {
            "id": sa.id,
            "question_prompt": sa.question_prompt,
            "original_answer": sa.original_answer,
            "improved_answer": sa.improved_answer,
            "star_breakdown": sa.star_breakdown,
            "tags": sa.tags,
            "created_at": sa.created_at.isoformat(),
        }
        for sa in items
    ]


@router.delete("/saved-answers/{answer_id}")
def delete_saved_answer(answer_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    sa = db.query(SavedAnswer).filter(SavedAnswer.id == answer_id, SavedAnswer.user_id == current_user.id).first()
    if not sa:
        raise HTTPException(status_code=404, detail="Saved answer not found.")
    db.delete(sa)
    db.commit()
    return {"message": "Saved answer deleted."}


@router.get("/company-simulator")
def company_simulator(
    company: str = Query("Google"),
    role: str = Query("Software Engineer"),
    level: str = Query("Fresher"),
    current_user: User = Depends(get_current_user),
):
    return {
        "company": company,
        "role": role,
        "level": level,
        "disclaimer": (
            f"Simulated practice questions inspired by publicly documented {role} expectations at {company}. "
            "These are NOT actual confidential company interview questions."
        ),
        "focus_areas": ["Data Structures & Algorithms", "System Design & Scalability", "Role-Specific Engineering", "Behavioral Leadership"],
        "simulated_technical_questions": [
            f"Design a scalable caching and rate-limiting layer for a high-throughput {company}-scale service.",
            f"Explain how you would debug a tail-latency spike in a distributed {role} backend.",
        ],
        "simulated_hr_questions": [
            f"Why are you interested in a {role} opportunity at {company}, and what engineering values resonate with you?",
            "Tell me about a time you navigated ambiguity with incomplete requirements.",
        ],
        "simulated_system_design": f"Design a real-time collaborative notification and analytics pipeline for {role} workflows.",
    }


@router.get("/memory")
def get_interview_memory(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    skills = db.query(SkillAssessment).filter(SkillAssessment.user_id == current_user.id).all()
    saved = db.query(SavedAnswer).filter(SavedAnswer.user_id == current_user.id).count()
    interviews = db.query(Interview).filter(Interview.user_id == current_user.id).count()
    return {
        "personalization_enabled": current_user.preferences.memory_personalization_enabled if current_user.preferences else True,
        "total_interviews_remembered": interviews,
        "saved_answers_count": saved,
        "weak_topics": [s.skill.name for s in skills if s.proficiency_score < 60 and s.skill],
        "strong_topics": [s.skill.name for s in skills if s.proficiency_score >= 75 and s.skill],
        "goals": current_user.preferences.interview_goals if current_user.preferences else [],
    }


@router.delete("/memory")
def clear_interview_memory(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    vector_store.clear_user(current_user.id)
    db.query(SkillAssessment).filter(SkillAssessment.user_id == current_user.id).delete()
    db.commit()
    return {"message": "Your personalization memory and vector index have been cleared."}


@router.get("/notifications")
def list_notifications(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    items = (
        db.query(Notification)
        .filter(Notification.user_id == current_user.id)
        .order_by(Notification.created_at.desc())
        .limit(20)
        .all()
    )
    return [
        {
            "id": n.id,
            "title": n.title,
            "message": n.message,
            "notification_type": n.notification_type,
            "is_read": n.is_read,
            "created_at": n.created_at.isoformat(),
        }
        for n in items
    ]


@router.post("/notifications/{notif_id}/read")
def mark_notification_read(notif_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    n = db.query(Notification).filter(Notification.id == notif_id, Notification.user_id == current_user.id).first()
    if not n:
        raise HTTPException(status_code=404, detail="Notification not found.")
    n.is_read = True
    db.commit()
    return {"id": n.id, "is_read": True}
