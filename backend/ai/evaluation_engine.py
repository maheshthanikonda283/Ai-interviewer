"""AI Answer Evaluation Engine & Communication Analytics."""

import json
import re
from typing import Any, Dict, List
from ai.openai_client import ai_client
from schemas.schemas import EvaluationSchema

FILLER_WORDS = {"um", "uh", "like", "actually", "basically", "literally", "you know", "sort of", "kind of"}


def compute_communication_metrics(answer_text: str, duration_seconds: float, existing_metrics: Dict[str, Any] | None = None) -> Dict[str, Any]:
    """Compute speech and text communication metrics without inferring personality or emotion."""
    words = re.findall(r"\b[\w']+\b", answer_text.lower())
    word_count = len(words)
    duration_min = max(duration_seconds / 60.0, 0.1) if duration_seconds > 0 else max(word_count / 130.0, 0.25)
    wpm = round(word_count / duration_min, 1)

    filler_count = sum(1 for w in words if w in FILLER_WORDS)
    for phrase in ["you know", "sort of", "kind of"]:
        filler_count += answer_text.lower().count(phrase)

    # Detect repeated bigrams
    bigrams = [f"{words[i]} {words[i+1]}" for i in range(len(words) - 1)]
    repeated_phrases = sorted({bg for bg in bigrams if bigrams.count(bg) >= 3})[:5]

    completeness = "concise" if word_count < 25 else ("detailed" if word_count >= 60 else "moderate")

    metrics = {
        "word_count": word_count,
        "duration_seconds": round(duration_seconds, 1),
        "words_per_minute": wpm,
        "filler_word_count": filler_count,
        "repeated_phrases": repeated_phrases,
        "response_completeness": completeness,
        "long_pauses": (existing_metrics or {}).get("long_pauses", 0),
        "stt_confidence": (existing_metrics or {}).get("stt_confidence", None),
    }
    return metrics


def evaluate_answer(
    question_text: str,
    answer_text: str,
    job_role: str,
    experience_level: str,
    category: str,
    language: str = "English",
    question_type: str = "technical",
) -> Dict[str, Any]:
    """Evaluate a candidate answer using structured JSON validated by EvaluationSchema."""

    is_behavioral = question_type == "behavioral" or "behavioral" in category.lower() or "hr" in category.lower()

    if ai_client.mode == "openai":
        system_prompt = (
            "You are an expert technical and behavioral interview evaluator. "
            "Evaluate the candidate's answer using role-specific rubrics. "
            "Never claim this LLM score is an objective measurement of candidate ability; treat it as structured practice feedback. "
            f"Provide feedback in {language}. "
            "Return strict JSON matching: "
            "{score (0-100), technical_correctness (0-100), relevance (0-100), completeness (0-100), "
            "communication_clarity (0-100), strengths (list[str]), weaknesses (list[str]), "
            "missing_concepts (list[str]), technical_corrections (list[str]), suggested_improvements (list[str]), "
            "improved_sample_answer (str), star_breakdown ({situation, task, action, result}), "
            "follow_up_question (str), recommended_difficulty (easy|medium|hard)}."
        )
        payload = {
            "job_role": job_role,
            "experience_level": experience_level,
            "category": category,
            "is_behavioral_star_required": is_behavioral,
            "question": question_text,
            "candidate_answer": answer_text,
        }
        try:
            raw = ai_client.chat_json(system_prompt, json.dumps(payload), temperature=0.3)
            validated = EvaluationSchema(**raw)
            data = validated.model_dump()
            data["ai_mode_used"] = "openai"
            return data
        except Exception:
            pass

    return _mock_evaluation(question_text, answer_text, job_role, is_behavioral)


def _mock_evaluation(question_text: str, answer_text: str, job_role: str, is_behavioral: bool) -> Dict[str, Any]:
    word_count = len(answer_text.split())
    base_score = min(88.0, max(42.0, 45.0 + word_count * 0.6))
    tech_score = round(min(92.0, base_score + 2.0), 1)
    comm_score = round(min(90.0, base_score + (4.0 if word_count >= 35 else -5.0)), 1)

    star = {}
    if is_behavioral:
        star = {
            "situation": "Context was partially described." if word_count > 20 else "Missing clear situation context.",
            "task": "Goal/responsibility could be stated more explicitly.",
            "action": "Actions were mentioned; quantify your individual contribution.",
            "result": "Add measurable impact or metrics to strengthen the outcome.",
        }

    validated = EvaluationSchema(
        score=round(base_score, 1),
        technical_correctness=tech_score,
        relevance=round(min(95.0, base_score + 5.0), 1),
        completeness=round(max(35.0, base_score - (12.0 if word_count < 30 else 0.0)), 1),
        communication_clarity=comm_score,
        strengths=[
            "Directly addressed the core prompt.",
            f"Demonstrated relevant familiarity for a {job_role} role.",
        ],
        weaknesses=[
            "Could include concrete metrics, edge cases, or trade-off analysis." if word_count < 50 else "Some points can be structured more concisely.",
        ],
        missing_concepts=["Edge-case handling", "Scalability / trade-off discussion"],
        technical_corrections=[],
        suggested_improvements=[
            "Lead with a 1-sentence thesis, then walk through 2–3 structured points.",
            "Include concrete examples or measurable outcomes.",
        ],
        improved_sample_answer=(
            f"For a {job_role} scenario like this, I would first clarify constraints and requirements, "
            "then outline the core architecture or approach, discuss key trade-offs (latency, reliability, maintainability), "
            "and conclude with how we validate and monitor the solution in production."
        ),
        star_breakdown=star,
        follow_up_question="What key trade-offs or failure modes would you prioritize monitoring in production?",
        recommended_difficulty="hard" if base_score >= 80 else ("easy" if base_score < 50 else "medium"),
    )
    data = validated.model_dump()
    data["ai_mode_used"] = "mock"
    return data
