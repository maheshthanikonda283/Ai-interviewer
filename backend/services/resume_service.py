"""Resume parsing (PDF & DOCX) and AI Resume Analysis service."""

import json
import re
from pathlib import Path
from typing import Any, Dict, List, Optional
from pypdf import PdfReader
from docx import Document

from ai.openai_client import ai_client
from ai.vector_store import vector_store


COMMON_SKILLS = [
    "Python", "Java", "C++", "JavaScript", "TypeScript", "React", "Next.js", "Node.js",
    "FastAPI", "Django", "Flask", "SQL", "PostgreSQL", "MySQL", "MongoDB", "Redis",
    "Docker", "Kubernetes", "AWS", "GCP", "Azure", "Git", "REST API", "GraphQL",
    "Machine Learning", "Deep Learning", "NLP", "LLM", "RAG", "TensorFlow", "PyTorch",
    "System Design", "Data Structures", "Algorithms", "CI/CD", "Linux", "Microservices",
]


def extract_text_from_file(file_path: str) -> str:
    path = Path(file_path)
    ext = path.suffix.lower()
    if ext == ".pdf":
        reader = PdfReader(str(path))
        return "\n".join(page.extract_text() or "" for page in reader.pages).strip()
    elif ext == ".docx":
        doc = Document(str(path))
        paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
        for table in doc.tables:
            for row in table.rows:
                paragraphs.append(" | ".join(cell.text.strip() for cell in row.cells if cell.text.strip()))
        return "\n".join(paragraphs).strip()
    elif ext == ".txt":
        return path.read_text(encoding="utf-8", errors="ignore").strip()
    raise ValueError(f"Unsupported file format: {ext}")


def _basic_extract(raw_text: str) -> Dict[str, Any]:
    lower = raw_text.lower()
    found_skills = [s for s in COMMON_SKILLS if re.search(rf"\b{re.escape(s.lower())}\b", lower)]
    email_match = re.search(r"[\w\.-]+@[\w\.-]+\.\w+", raw_text)
    phone_match = re.search(r"(\+?\d[\d\-\s]{8,15}\d)", raw_text)

    lines = [l.strip() for l in raw_text.splitlines() if l.strip()]
    return {
        "candidate_info": {
            "name_guess": lines[0][:80] if lines else "Candidate",
            "email": email_match.group(0) if email_match else "",
            "phone": phone_match.group(0) if phone_match else "",
        },
        "education": [l for l in lines if any(k in l.lower() for k in ["b.tech", "b.e", "bachelor", "master", "university", "college", "degree", "gpa"])][:5],
        "technical_skills": found_skills,
        "programming_languages": [s for s in found_skills if s in {"Python", "Java", "C++", "JavaScript", "TypeScript", "SQL"}],
        "projects": [l for l in lines if "project" in l.lower()][:5],
        "internships": [l for l in lines if "intern" in l.lower()][:4],
        "work_experience": [l for l in lines if any(k in l.lower() for k in ["engineer", "developer", "experience", "worked"])][:5],
        "certifications": [l for l in lines if "certif" in l.lower()][:4],
        "achievements": [l for l in lines if any(k in l.lower() for k in ["award", "winner", "rank", "hackathon", "published"])][:4],
    }


def analyze_resume_with_ai(
    user_id: int,
    raw_text: str,
    jd_text: Optional[str] = None,
) -> Dict[str, Any]:
    # Index resume chunks for RAG
    chunks = [raw_text[i:i + 500] for i in range(0, min(len(raw_text), 6000), 450)]
    vector_store.index_chunks(user_id, chunks, source="resume")

    extracted = _basic_extract(raw_text)

    if ai_client.mode == "openai":
        system_prompt = (
            "You are an expert technical recruiter and resume reviewer. "
            "Extract structured resume details and analyze the resume thoroughly. "
            "Do NOT claim guaranteed ATS scores or job-selection predictions; frame ATS checks as formatting & keyword observations. "
            "Return strict JSON with keys: "
            "extracted_data ({candidate_info, education, technical_skills, programming_languages, projects, internships, work_experience, certifications, achievements}), "
            "analysis_report ({structure_review, strengths (list), missing_skills (list), ats_formatting_issues (list), "
            "improvement_suggestions (list), knowledge_gaps (list), resume_specific_questions (list), "
            "project_technical_questions (list), jd_comparison_summary (str), disclaimer (str)})."
        )
        payload = {
            "resume_text": raw_text[:6000],
            "job_description_text": jd_text[:3000] if jd_text else None,
        }
        try:
            res = ai_client.chat_json(system_prompt, json.dumps(payload), temperature=0.3)
            res["ai_mode_used"] = "openai"
            return res
        except Exception:
            pass

    skills = extracted["technical_skills"]
    missing = [s for s in ["System Design", "Docker", "PostgreSQL", "Testing / Pytest", "CI/CD"] if s not in skills]
    ats_issues = []
    if len(raw_text) < 400:
        ats_issues.append("Resume text appears short; ensure key sections are not embedded inside images.")
    if "|" in raw_text:
        ats_issues.append("Multi-column tables detected; single-column layouts parse more reliably in ATS tools.")
    if not extracted["candidate_info"]["email"]:
        ats_issues.append("No clear email address detected in extracted text.")

    return {
        "ai_mode_used": "mock",
        "extracted_data": extracted,
        "analysis_report": {
            "structure_review": "Resume contains identifiable sections; ensure each project bullet includes action, tech stack, and measurable impact.",
            "strengths": [
                f"Detected {len(skills)} technical skills including {', '.join(skills[:5]) or 'core fundamentals'}.",
                "Clear text extractability for automated parsing.",
            ],
            "missing_skills": missing,
            "ats_formatting_issues": ats_issues or ["No major plain-text extraction issues detected."],
            "improvement_suggestions": [
                "Quantify project outcomes (e.g., latency reduced by 30%, test coverage raised to 85%).",
                "Group skills into Languages, Frameworks, Databases, and Cloud/Tools.",
            ],
            "knowledge_gaps": [
                "Production observability, automated testing, and system scalability trade-offs.",
            ],
            "resume_specific_questions": [
                f"Walk me through the architecture of your most complex project using {skills[0] if skills else 'your primary stack'}.",
                "Which technical decision in your past work would you redesign today and why?",
            ],
            "project_technical_questions": [
                "How did you handle error recovery, data validation, and performance bottlenecks in your projects?",
                "What database indexing or caching strategies did you evaluate?",
            ],
            "jd_comparison_summary": (
                "Compared against the provided job description; focus on closing the missing skills listed above."
                if jd_text
                else "Provide a target job description to get a tailored role-fit comparison."
            ),
            "disclaimer": "This analysis provides structured resume observations and practice guidance; it does not guarantee ATS scores or hiring outcomes.",
        },
    }
