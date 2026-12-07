"""Resume upload, retrieval, and AI analysis endpoints."""

import secrets
from pathlib import Path
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy.orm import Session

from core.config import get_settings
from core.security import get_current_user
from database.session import get_db
from models.entities import JobDescription, Resume, Skill, SkillAssessment, User
from schemas.schemas import ResumeAnalyzeRequest
from services.resume_service import analyze_resume_with_ai, extract_text_from_file

router = APIRouter(tags=["Resume Analyzer"])
settings = get_settings()


@router.post("/resume/upload")
async def upload_resume(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    allowed_exts = {".pdf", ".docx", ".txt"}
    ext = Path(file.filename or "").suffix.lower()
    if ext not in allowed_exts:
        raise HTTPException(status_code=400, detail="Only PDF, DOCX, or TXT files are supported.")

    contents = await file.read()
    max_bytes = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024
    if len(contents) > max_bytes:
        raise HTTPException(status_code=400, detail=f"File exceeds {settings.MAX_UPLOAD_SIZE_MB}MB limit.")

    resume_dir = Path(settings.UPLOAD_DIR) / "resumes"
    resume_dir.mkdir(parents=True, exist_ok=True)
    safe_name = f"user_{current_user.id}_{secrets.token_hex(6)}{ext}"
    file_path = resume_dir / safe_name
    with open(file_path, "wb") as f:
        f.write(contents)

    try:
        raw_text = extract_text_from_file(str(file_path))
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Failed to extract text from file: {exc}")

    if not raw_text:
        raise HTTPException(status_code=400, detail="No readable text found in the uploaded file.")

    analysis = analyze_resume_with_ai(current_user.id, raw_text)
    resume = Resume(
        user_id=current_user.id,
        filename=file.filename or safe_name,
        file_path=str(file_path),
        raw_text=raw_text,
        extracted_data=analysis.get("extracted_data", {}),
        analysis_report=analysis.get("analysis_report", {}),
    )
    db.add(resume)

    # Sync extracted skills into Skill & SkillAssessment
    for skill_name in analysis.get("extracted_data", {}).get("technical_skills", [])[:20]:
        skill = db.query(Skill).filter(Skill.name == skill_name).first()
        if not skill:
            skill = Skill(name=skill_name, category="Technical")
            db.add(skill)
            db.flush()
        existing_assess = (
            db.query(SkillAssessment)
            .filter(SkillAssessment.user_id == current_user.id, SkillAssessment.skill_id == skill.id)
            .first()
        )
        if not existing_assess:
            db.add(SkillAssessment(user_id=current_user.id, skill_id=skill.id, proficiency_score=65.0, source="resume", status="developing"))

    db.commit()
    db.refresh(resume)
    return {
        "id": resume.id,
        "filename": resume.filename,
        "extracted_data": resume.extracted_data,
        "analysis_report": resume.analysis_report,
        "ai_mode_used": analysis.get("ai_mode_used", "mock"),
        "created_at": resume.created_at.isoformat(),
    }


@router.get("/resume")
def list_resumes(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    resumes = (
        db.query(Resume)
        .filter(Resume.user_id == current_user.id)
        .order_by(Resume.created_at.desc())
        .all()
    )
    return [
        {
            "id": r.id,
            "filename": r.filename,
            "extracted_data": r.extracted_data,
            "analysis_report": r.analysis_report,
            "created_at": r.created_at.isoformat(),
        }
        for r in resumes
    ]


@router.post("/resume/analyze")
def analyze_resume(
    payload: ResumeAnalyzeRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    resume = db.query(Resume).filter(Resume.id == payload.resume_id, Resume.user_id == current_user.id).first()
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found.")

    jd_text = None
    if payload.job_description_id:
        jd = (
            db.query(JobDescription)
            .filter(JobDescription.id == payload.job_description_id, JobDescription.user_id == current_user.id)
            .first()
        )
        if jd:
            jd_text = jd.raw_text

    result = analyze_resume_with_ai(current_user.id, resume.raw_text, jd_text=jd_text)
    resume.extracted_data = result.get("extracted_data", resume.extracted_data)
    resume.analysis_report = result.get("analysis_report", resume.analysis_report)
    db.commit()

    return {
        "id": resume.id,
        "filename": resume.filename,
        "extracted_data": resume.extracted_data,
        "analysis_report": resume.analysis_report,
        "ai_mode_used": result.get("ai_mode_used", "mock"),
    }
