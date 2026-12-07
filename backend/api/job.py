"""Job Description analysis and Resume-JD matching endpoints."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from core.security import get_current_user
from database.session import get_db
from models.entities import JobDescription, Resume, User
from schemas.schemas import JobAnalyzeRequest, JobMatchRequest
from services.job_service import analyze_job_description, match_job_with_resume

router = APIRouter(tags=["Job Description Analyzer"])


@router.post("/job/analyze")
def analyze_job(
    payload: JobAnalyzeRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    extracted = analyze_job_description(current_user.id, payload.title, payload.company, payload.raw_text)

    latest_resume = (
        db.query(Resume)
        .filter(Resume.user_id == current_user.id)
        .order_by(Resume.created_at.desc())
        .first()
    )
    match_report = match_job_with_resume(
        extracted,
        latest_resume.extracted_data if latest_resume else None,
        payload.title,
        payload.company,
    )

    jd = JobDescription(
        user_id=current_user.id,
        title=payload.title,
        company=payload.company,
        raw_text=payload.raw_text,
        extracted_data=extracted,
        match_report=match_report,
    )
    db.add(jd)
    db.commit()
    db.refresh(jd)

    return {
        "id": jd.id,
        "title": jd.title,
        "company": jd.company,
        "extracted_data": jd.extracted_data,
        "match_report": jd.match_report,
        "created_at": jd.created_at.isoformat(),
    }


@router.get("/job")
def list_jobs(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    jds = (
        db.query(JobDescription)
        .filter(JobDescription.user_id == current_user.id)
        .order_by(JobDescription.created_at.desc())
        .all()
    )
    return [
        {
            "id": j.id,
            "title": j.title,
            "company": j.company,
            "extracted_data": j.extracted_data,
            "match_report": j.match_report,
            "created_at": j.created_at.isoformat(),
        }
        for j in jds
    ]


@router.post("/job/match")
def match_job(
    payload: JobMatchRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    jd = (
        db.query(JobDescription)
        .filter(JobDescription.id == payload.job_description_id, JobDescription.user_id == current_user.id)
        .first()
    )
    if not jd:
        raise HTTPException(status_code=404, detail="Job description not found.")

    resume = None
    if payload.resume_id:
        resume = db.query(Resume).filter(Resume.id == payload.resume_id, Resume.user_id == current_user.id).first()
    else:
        resume = (
            db.query(Resume)
            .filter(Resume.user_id == current_user.id)
            .order_by(Resume.created_at.desc())
            .first()
        )

    match_report = match_job_with_resume(
        jd.extracted_data,
        resume.extracted_data if resume else None,
        jd.title,
        jd.company,
    )
    jd.match_report = match_report
    db.commit()
    return {
        "job_description_id": jd.id,
        "resume_id": resume.id if resume else None,
        "match_report": match_report,
    }
