"""Job Description Analyzer and Resume-JD Skill Matching service."""

import json
import re
from typing import Any, Dict, List, Optional
from ai.openai_client import ai_client
from ai.vector_store import vector_store
from services.resume_service import COMMON_SKILLS


def analyze_job_description(user_id: int, title: str, company: str, raw_text: str) -> Dict[str, Any]:
    chunks = [raw_text[i:i + 500] for i in range(0, min(len(raw_text), 4000), 450)]
    vector_store.index_chunks(user_id, chunks, source="job_description")

    if ai_client.mode == "openai":
        system_prompt = (
            "You are an expert technical talent partner. Extract structured requirements from the job description. "
            "Return strict JSON with keys: required_technical_skills (list[str]), preferred_qualifications (list[str]), "
            "experience_requirements (str), programming_languages (list[str]), frameworks (list[str]), "
            "responsibilities (list[str]), domain_knowledge (list[str])."
        )
        try:
            res = ai_client.chat_json(
                system_prompt,
                json.dumps({"title": title, "company": company, "job_description": raw_text[:5000]}),
                temperature=0.2,
            )
            res["ai_mode_used"] = "openai"
            return res
        except Exception:
            pass

    lower = raw_text.lower()
    found_skills = [s for s in COMMON_SKILLS if re.search(rf"\b{re.escape(s.lower())}\b", lower)]
    langs = [s for s in found_skills if s in {"Python", "Java", "C++", "JavaScript", "TypeScript", "SQL"}]
    frameworks = [s for s in found_skills if s in {"React", "Next.js", "Node.js", "FastAPI", "Django", "Flask", "TensorFlow", "PyTorch"}]

    exp_match = re.search(r"(\d+\+?\s*(?:years?|yrs?))", lower)
    return {
        "ai_mode_used": "mock",
        "required_technical_skills": found_skills or ["Data Structures", "Algorithms", "REST API", "SQL"],
        "preferred_qualifications": ["Cloud deployment experience", "Automated testing & CI/CD"],
        "experience_requirements": exp_match.group(1) if exp_match else "Not explicitly specified",
        "programming_languages": langs or ["Python", "JavaScript"],
        "frameworks": frameworks or ["FastAPI", "React"],
        "responsibilities": [
            "Design, build, and maintain scalable backend and frontend services.",
            "Collaborate on code reviews, testing, and system architecture.",
        ],
        "domain_knowledge": [f"{title} architecture", "Software engineering best practices"],
    }


def match_job_with_resume(
    jd_extracted: Dict[str, Any],
    resume_extracted: Optional[Dict[str, Any]],
    title: str,
    company: str,
) -> Dict[str, Any]:
    req_skills = set(jd_extracted.get("required_technical_skills", []))
    resume_skills = set((resume_extracted or {}).get("technical_skills", []))

    matched = sorted(req_skills.intersection(resume_skills))
    missing = sorted(req_skills - resume_skills)
    match_pct = round((len(matched) / max(len(req_skills), 1)) * 100, 1)

    if ai_client.mode == "openai":
        system_prompt = (
            "You are a career coach. Compare the extracted job description requirements with the candidate's resume skills. "
            "Return strict JSON with keys: compatibility_summary (str), match_percentage (number), "
            "matched_skills (list[str]), missing_skills (list[str]), recommended_preparation_topics (list[str]), "
            "likely_question_categories (list[str]), personalized_learning_roadmap (list[{week, focus, tasks}])."
        )
        try:
            res = ai_client.chat_json(
                system_prompt,
                json.dumps({
                    "title": title,
                    "company": company,
                    "jd_extracted": jd_extracted,
                    "resume_extracted": resume_extracted or {},
                }),
                temperature=0.3,
            )
            res["ai_mode_used"] = "openai"
            return res
        except Exception:
            pass

    return {
        "ai_mode_used": "mock",
        "compatibility_summary": (
            f"You match {len(matched)} of {len(req_skills)} extracted skills ({match_pct}%) for {title}."
            if resume_extracted
            else "Upload a resume to compute exact skill overlap; showing role preparation plan."
        ),
        "match_percentage": match_pct,
        "matched_skills": matched,
        "missing_skills": missing,
        "recommended_preparation_topics": missing[:5] + ["System Design", "Behavioral STAR Stories"],
        "likely_question_categories": [
            "Technical Deep-Dive",
            "Coding & Problem Solving",
            "System Design",
            "Behavioral / Leadership",
        ],
        "personalized_learning_roadmap": [
            {"week": "Week 1", "focus": f"Close core gaps: {', '.join(missing[:2]) or 'Core Algorithms'}", "tasks": ["Review fundamentals", "Complete 2 timed mock sessions"]},
            {"week": "Week 2", "focus": "Applied System Design & APIs", "tasks": ["Practice architecture trade-offs", "Review project scalability"]},
            {"week": "Week 3", "focus": "Behavioral & Role-Specific Mock", "tasks": ["Build 5 STAR stories", "Run full voice mock interview"]},
        ],
    }
