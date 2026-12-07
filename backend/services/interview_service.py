"""Core Interview Engine Service: session lifecycle, adaptive questions, and evaluation."""

import json
import secrets
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from sqlalchemy.orm import Session

from ai.evaluation_engine import compute_communication_metrics, evaluate_answer
from ai.openai_client import ai_client
from ai.question_engine import generate_next_question
from ai.vector_store import vector_store
from models.entities import (
    EvaluationResult,
    Interview,
    InterviewQuestion,
    InterviewSession,
    JobDescription,
    Notification,
    Resume,
    Skill,
    SkillAssessment,
    User,
    UserAnswer,
)


def _get_interview_context(db: Session, interview: Interview, user: User) -> Dict[str, Any]:
    resume_summary = ""
    if interview.resume_id:
        r = db.query(Resume).filter(Resume.id == interview.resume_id, Resume.user_id == user.id).first()
        if r:
            resume_summary = r.raw_text[:2000]
    else:
        r = db.query(Resume).filter(Resume.user_id == user.id).order_by(Resume.created_at.desc()).first()
        if r:
            resume_summary = r.raw_text[:2000]

    jd_summary = ""
    if interview.job_description_id:
        jd = db.query(JobDescription).filter(JobDescription.id == interview.job_description_id, JobDescription.user_id == user.id).first()
        if jd:
            jd_summary = jd.raw_text[:2000]

    weak_topics = []
    if not user.preferences or user.preferences.memory_personalization_enabled:
        weak_assessments = (
            db.query(SkillAssessment)
            .filter(SkillAssessment.user_id == user.id, SkillAssessment.proficiency_score < 60)
            .all()
        )
        weak_topics = [sa.skill.name for sa in weak_assessments if sa.skill][:5]

    history = []
    topics_covered = []
    for q in sorted(interview.questions, key=lambda x: x.order_index):
        topics_covered.append(q.topic)
        ans = q.answer
        ev = ans.evaluation if ans else None
        history.append({
            "question": q.question_text,
            "topic": q.topic,
            "answer": ans.answer_text if ans else "",
            "score": ev.score if ev else None,
        })

    return {
        "resume_summary": resume_summary,
        "jd_summary": jd_summary,
        "weak_topics": weak_topics,
        "topics_covered": topics_covered,
        "history": history,
    }


def start_interview_session(db: Session, interview: Interview, user: User) -> Dict[str, Any]:
    if interview.status == "completed":
        raise ValueError("Interview is already completed.")

    session = db.query(InterviewSession).filter(InterviewSession.interview_id == interview.id).first()
    if not session:
        session = InterviewSession(
            interview_id=interview.id,
            session_token=secrets.token_urlsafe(24),
            current_difficulty=interview.difficulty,
            current_question_index=0,
            topics_covered=[],
        )
        db.add(session)

    interview.status = "in_progress"
    if not interview.started_at:
        interview.started_at = datetime.now(timezone.utc)

    # Generate first question if none exists yet
    if not interview.questions:
        ctx = _get_interview_context(db, interview, user)
        q_data = generate_next_question(
            user_id=user.id,
            job_role=interview.job_role,
            experience_level=interview.experience_level,
            category=interview.category,
            difficulty=interview.difficulty,
            language=interview.language,
            target_company=interview.target_company,
            topics_covered=[],
            history=[],
            resume_summary=ctx["resume_summary"],
            jd_summary=ctx["jd_summary"],
            weak_topics=ctx["weak_topics"],
        )
        question = InterviewQuestion(
            interview_id=interview.id,
            order_index=1,
            question_text=q_data["question_text"],
            topic=q_data["topic"],
            difficulty=q_data["difficulty"],
            question_type=q_data["question_type"],
            is_follow_up=q_data["is_follow_up"],
            ai_mode_used=q_data["ai_mode_used"],
        )
        db.add(question)
        session.current_question_index = 1
        session.topics_covered = [q_data["topic"]]
    else:
        question = sorted(interview.questions, key=lambda x: x.order_index)[-1]

    db.commit()
    db.refresh(question)
    db.refresh(session)

    return {
        "interview_id": interview.id,
        "session_token": session.session_token,
        "status": interview.status,
        "question": {
            "id": question.id,
            "order_index": question.order_index,
            "question_text": question.question_text,
            "topic": question.topic,
            "difficulty": question.difficulty,
            "question_type": question.question_type,
            "is_follow_up": question.is_follow_up,
            "ai_mode_used": question.ai_mode_used,
        },
    }


def submit_and_evaluate_answer(
    db: Session,
    interview: Interview,
    question: InterviewQuestion,
    user: User,
    answer_text: str,
    duration_seconds: float = 0.0,
    voice_metrics: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    comm_metrics = compute_communication_metrics(answer_text, duration_seconds, voice_metrics)

    ans = db.query(UserAnswer).filter(UserAnswer.question_id == question.id).first()
    if ans:
        ans.answer_text = answer_text
        ans.duration_seconds = duration_seconds
        ans.voice_metrics = comm_metrics
    else:
        ans = UserAnswer(
            question_id=question.id,
            interview_id=interview.id,
            answer_text=answer_text,
            duration_seconds=duration_seconds,
            voice_metrics=comm_metrics,
        )
        db.add(ans)
        db.flush()

    ev_data = evaluate_answer(
        question_text=question.question_text,
        answer_text=answer_text,
        job_role=interview.job_role,
        experience_level=interview.experience_level,
        category=interview.category,
        language=interview.language,
        question_type=question.question_type,
    )

    ev = db.query(EvaluationResult).filter(EvaluationResult.answer_id == ans.id).first()
    if not ev:
        ev = EvaluationResult(answer_id=ans.id, score=ev_data["score"])
        db.add(ev)

    ev.score = ev_data["score"]
    ev.technical_correctness = ev_data["technical_correctness"]
    ev.relevance = ev_data["relevance"]
    ev.completeness = ev_data["completeness"]
    ev.communication_clarity = ev_data["communication_clarity"]
    ev.strengths = ev_data["strengths"]
    ev.weaknesses = ev_data["weaknesses"]
    ev.missing_concepts = ev_data["missing_concepts"]
    ev.technical_corrections = ev_data["technical_corrections"]
    ev.suggested_improvements = ev_data["suggested_improvements"]
    ev.improved_sample_answer = ev_data["improved_sample_answer"]
    ev.star_breakdown = ev_data["star_breakdown"]
    ev.follow_up_question = ev_data["follow_up_question"]
    ev.ai_mode_used = ev_data.get("ai_mode_used", "mock")

    # Update session difficulty & skill assessment memory
    session = db.query(InterviewSession).filter(InterviewSession.interview_id == interview.id).first()
    if session:
        session.current_difficulty = ev_data.get("recommended_difficulty", session.current_difficulty)

    # Update SkillAssessment for the topic
    skill = db.query(Skill).filter(Skill.name == question.topic).first()
    if not skill:
        skill = Skill(name=question.topic, category=interview.category)
        db.add(skill)
        db.flush()
    assess = db.query(SkillAssessment).filter(SkillAssessment.user_id == user.id, SkillAssessment.skill_id == skill.id).first()
    status_label = "strong" if ev.score >= 78 else ("weak" if ev.score < 55 else "developing")
    if not assess:
        assess = SkillAssessment(
            user_id=user.id,
            skill_id=skill.id,
            proficiency_score=ev.score,
            source="interview",
            status=status_label,
        )
        db.add(assess)
    else:
        assess.proficiency_score = round((assess.proficiency_score * 0.5) + (ev.score * 0.5), 1)
        assess.status = "strong" if assess.proficiency_score >= 78 else ("weak" if assess.proficiency_score < 55 else "developing")

    # Index turn into user RAG memory if enabled
    if not user.preferences or user.preferences.memory_personalization_enabled:
        vector_store.index_chunks(
            user.id,
            [f"Q ({question.topic}): {question.question_text}\nA: {answer_text[:400]}\nScore: {ev.score}"],
            source="interview_memory",
        )

    db.commit()
    db.refresh(ev)

    return {
        "answer_id": ans.id,
        "voice_metrics": comm_metrics,
        "evaluation": ev_data,
    }


def create_next_question(db: Session, interview: Interview, user: User) -> Dict[str, Any]:
    session = db.query(InterviewSession).filter(InterviewSession.interview_id == interview.id).first()
    ctx = _get_interview_context(db, interview, user)
    current_diff = session.current_difficulty if session else interview.difficulty

    q_data = generate_next_question(
        user_id=user.id,
        job_role=interview.job_role,
        experience_level=interview.experience_level,
        category=interview.category,
        difficulty=current_diff,
        language=interview.language,
        target_company=interview.target_company,
        topics_covered=ctx["topics_covered"],
        history=ctx["history"],
        resume_summary=ctx["resume_summary"],
        jd_summary=ctx["jd_summary"],
        weak_topics=ctx["weak_topics"],
    )

    next_index = len(interview.questions) + 1
    question = InterviewQuestion(
        interview_id=interview.id,
        order_index=next_index,
        question_text=q_data["question_text"],
        topic=q_data["topic"],
        difficulty=q_data["difficulty"],
        question_type=q_data["question_type"],
        is_follow_up=q_data["is_follow_up"],
        ai_mode_used=q_data["ai_mode_used"],
    )
    db.add(question)
    if session:
        session.current_question_index = next_index
        session.topics_covered = list(set((session.topics_covered or []) + [q_data["topic"]]))

    db.commit()
    db.refresh(question)

    return {
        "id": question.id,
        "order_index": question.order_index,
        "question_text": question.question_text,
        "topic": question.topic,
        "difficulty": question.difficulty,
        "question_type": question.question_type,
        "is_follow_up": question.is_follow_up,
        "ai_mode_used": question.ai_mode_used,
    }


def end_interview_session(db: Session, interview: Interview, user: User) -> Dict[str, Any]:
    evals = []
    for q in interview.questions:
        if q.answer and q.answer.evaluation:
            evals.append(q.answer.evaluation)

    if evals:
        overall = round(sum(e.score for e in evals) / len(evals), 1)
        tech = round(sum(e.technical_correctness for e in evals) / len(evals), 1)
        comm = round(sum(e.communication_clarity for e in evals) / len(evals), 1)
    else:
        overall = tech = comm = 0.0

    strengths = []
    weaknesses = []
    for e in evals:
        strengths.extend(e.strengths or [])
        weaknesses.extend(e.weaknesses or [])

    summary = {
        "total_questions": len(interview.questions),
        "answered_questions": len(evals),
        "overall_score": overall,
        "technical_score": tech,
        "communication_score": comm,
        "top_strengths": list(dict.fromkeys(strengths))[:5],
        "areas_to_improve": list(dict.fromkeys(weaknesses))[:5],
        "disclaimer": "LLM-generated scores are practice guidance and not an objective measurement of candidate ability.",
    }

    interview.overall_score = overall
    interview.technical_score = tech
    interview.communication_score = comm
    interview.summary_report = summary
    interview.status = "completed"
    interview.ended_at = datetime.now(timezone.utc)

    # Update user streak
    if user.profile:
        user.profile.streak_days = (user.profile.streak_days or 0) + 1
        user.profile.last_practice_date = datetime.now(timezone.utc)

    db.add(
        Notification(
            user_id=user.id,
            title="Interview Completed",
            message=f"Completed {interview.job_role} ({interview.category}) with an overall practice score of {overall}/100.",
            notification_type="interview",
        )
    )
    db.commit()
    return summary


def generate_copilot_hints(question_text: str, partial_answer: str, category: str, language: str) -> Dict[str, Any]:
    if ai_client.mode == "openai":
        system_prompt = (
            "You are a Live Answer Copilot during an optional practice session. "
            "Do NOT write a full script for the user; provide concise keywords, answer structure cues, "
            "STAR reminders if behavioral, and technical concept hints. "
            f"Respond in {language}. Return strict JSON with keys: keywords (list[str]), "
            "structure_tips (list[str]), concept_hints (list[str]), star_reminder (str)."
        )
        try:
            res = ai_client.chat_json(
                system_prompt,
                json.dumps({"question": question_text, "partial_answer": partial_answer, "category": category}),
                temperature=0.4,
            )
            res["ai_mode_used"] = "openai"
            return res
        except Exception:
            pass

    is_behav = "behavioral" in category.lower() or "hr" in category.lower()
    return {
        "ai_mode_used": "mock",
        "keywords": ["Architecture", "Trade-offs", "Edge cases", "Latency / Throughput", "Testing"],
        "structure_tips": [
            "Start with a 1-sentence direct summary.",
            "Break your explanation into 2–3 clear steps.",
            "Conclude with measurable impact or validation.",
        ],
        "concept_hints": ["Clarify constraints before diving into details.", "Mention failure handling and observability."],
        "star_reminder": "Situation -> Task -> Action (your specific contribution) -> Result (metrics)" if is_behav else "",
    }
