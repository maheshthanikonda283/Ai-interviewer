"""Adaptive AI Question Generation Engine with RAG context and multilingual support."""

from typing import Any, Dict, List, Optional
from ai.openai_client import ai_client
from ai.vector_store import vector_store


def generate_next_question(
    user_id: int,
    job_role: str,
    experience_level: str,
    category: str,
    difficulty: str,
    language: str,
    target_company: str,
    topics_covered: List[str],
    history: List[Dict[str, Any]],
    resume_summary: str = "",
    jd_summary: str = "",
    weak_topics: Optional[List[str]] = None,
) -> Dict[str, Any]:
    """Generate the next adaptive interview question."""

    rag_query = f"{job_role} {category} {target_company} {' '.join(weak_topics or [])}"
    rag_context = vector_store.query(user_id, rag_query, top_k=3)

    is_first = len(history) == 0
    last_turn = history[-1] if history else None
    last_score = last_turn.get("score") if last_turn else None

    # Adapt difficulty based on previous answer score
    next_difficulty = difficulty
    if last_score is not None:
        if last_score >= 82 and difficulty != "hard":
            next_difficulty = "hard" if difficulty == "medium" else "medium"
        elif last_score < 50 and difficulty != "easy":
            next_difficulty = "easy" if difficulty == "medium" else "medium"

    if ai_client.mode == "openai":
        system_prompt = (
            "You are a senior, empathetic, and rigorous human-like AI interviewer for InterviewGenius AI. "
            "Ask ONE clear, focused interview question at a time. "
            f"Respond in {language}. "
            "If target_company is provided, simulate style/focus areas based on publicly known role expectations "
            "without claiming the question is an actual confidential company question. "
            "Return strict JSON with keys: question_text (string), topic (string), difficulty (easy|medium|hard), "
            "question_type (introductory|technical|behavioral|follow_up|coding|system_design), is_follow_up (boolean)."
        )

        user_prompt = {
            "is_first_question": is_first,
            "job_role": job_role,
            "experience_level": experience_level,
            "category": category,
            "target_difficulty": next_difficulty,
            "language": language,
            "target_company": target_company or "General Industry",
            "topics_already_covered": topics_covered,
            "candidate_weak_topics": weak_topics or [],
            "resume_context": resume_summary[:1500],
            "job_description_context": jd_summary[:1500],
            "rag_memory_snippets": rag_context,
            "recent_turns": history[-3:],
            "instruction": (
                "Start with a warm, role-appropriate introductory question."
                if is_first
                else "Based on the candidate's previous answer and score, either ask a deeper follow-up/clarifying question "
                "if concepts were missed, or transition to a new uncovered relevant topic."
            ),
        }

        try:
            import json
            result = ai_client.chat_json(system_prompt, json.dumps(user_prompt))
            return {
                "question_text": result.get("question_text", "Tell me about a challenging technical problem you solved."),
                "topic": result.get("topic", category),
                "difficulty": result.get("difficulty", next_difficulty),
                "question_type": result.get("question_type", "introductory" if is_first else "technical"),
                "is_follow_up": bool(result.get("is_follow_up", False)),
                "ai_mode_used": "openai",
            }
        except Exception:
            pass

    # Deterministic Dev/Mock Mode fallback (clearly labeled as mock)
    return _mock_question(
        is_first=is_first,
        job_role=job_role,
        category=category,
        difficulty=next_difficulty,
        language=language,
        target_company=target_company,
        topics_covered=topics_covered,
        last_turn=last_turn,
    )


def _mock_question(
    is_first: bool,
    job_role: str,
    category: str,
    difficulty: str,
    language: str,
    target_company: str,
    topics_covered: List[str],
    last_turn: Optional[Dict[str, Any]],
) -> Dict[str, Any]:
    company_note = f" (simulated for {target_company} {job_role} practice)" if target_company else ""
    if is_first:
        q = f"Welcome! To get started for this {job_role} {category}{company_note}, could you briefly walk me through your background and a recent project you are proud of?"
        if language == "Hindi":
            q = f"स्वागत है! {job_role} की इस {category} के लिए, कृपया अपने अनुभव और किसी हालिया प्रोजेक्ट के बारे में संक्षेप में बताएं।"
        elif language == "Telugu":
            q = f"స్వాగతం! ఈ {job_role} {category} కోసం, మీ అనుభవం మరియు మీరు చేసిన ఒక ముఖ్యమైన ప్రాజెక్ట్ గురించి క్లుప్తంగా చెప్పండి."
        return {
            "question_text": q,
            "topic": "Introduction & Background",
            "difficulty": "easy",
            "question_type": "introductory",
            "is_follow_up": False,
            "ai_mode_used": "mock",
        }

    bank = [
        ("API Design & Scalability", f"How would you design a rate-limited, fault-tolerant REST API for a high-traffic {job_role} service{company_note}?", "technical"),
        ("System Architecture & Caching", "When would you choose Redis caching over database indexing, and how do you handle cache invalidation?", "system_design"),
        ("Problem Solving & Debugging", "Describe a time you diagnosed a difficult production bug or performance bottleneck. What steps did you take?", "behavioral"),
        ("Data Structures & Complexity", "How do you decide between a hash map, a balanced tree, and a heap when optimizing latency-critical paths?", "technical"),
        ("Collaboration & Ownership", "Tell me about a situation where you disagreed with a teammate on a technical approach. How did you resolve it?", "behavioral"),
    ]
    for topic, text, qtype in bank:
        if topic not in topics_covered:
            return {
                "question_text": text,
                "topic": topic,
                "difficulty": difficulty,
                "question_type": qtype,
                "is_follow_up": False,
                "ai_mode_used": "mock",
            }

    return {
        "question_text": f"As a follow-up on {last_turn.get('topic', 'your previous answer') if last_turn else 'architecture'}, what trade-offs would you make if traffic grew 10x?",
        "topic": "Scalability Trade-offs",
        "difficulty": difficulty,
        "question_type": "follow_up",
        "is_follow_up": True,
        "ai_mode_used": "mock",
    }
