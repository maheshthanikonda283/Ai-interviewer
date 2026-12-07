"""Authentication, profile management, preferences, and privacy endpoints."""

import os
import secrets
from datetime import datetime, timedelta, timezone
from pathlib import Path
from fastapi import APIRouter, Depends, File, HTTPException, Request, UploadFile, status
from sqlalchemy.orm import Session

from core.config import get_settings
from core.rate_limit import auth_rate_limiter
from core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    get_current_user,
    hash_password,
    verify_password,
)
from database.session import get_db
from models.entities import (
    Notification,
    PasswordResetToken,
    User,
    UserPreference,
    UserProfile,
)
from schemas.schemas import (
    ForgotPasswordRequest,
    PreferencesUpdateRequest,
    ProfileUpdateRequest,
    ResetPasswordRequest,
    TokenResponse,
    UserLoginRequest,
    UserRegisterRequest,
)
from utils.audit import log_audit_event

router = APIRouter(tags=["Authentication & Profile"])
settings = get_settings()


def _serialize_user(user: User) -> dict:
    profile = user.profile
    prefs = user.preferences
    return {
        "id": user.id,
        "email": user.email,
        "full_name": user.full_name,
        "created_at": user.created_at.isoformat() if user.created_at else None,
        "profile": {
            "education": profile.education if profile else "",
            "experience_level": profile.experience_level if profile else "Fresher",
            "technical_skills": profile.technical_skills if profile else [],
            "preferred_job_role": profile.preferred_job_role if profile else "Software Engineer",
            "target_companies": profile.target_companies if profile else [],
            "preferred_language": profile.preferred_language if profile else "English",
            "avatar_url": profile.avatar_url if profile else "",
            "bio": profile.bio if profile else "",
            "streak_days": profile.streak_days if profile else 0,
        },
        "preferences": {
            "theme": prefs.theme if prefs else "dark",
            "voice_enabled": prefs.voice_enabled if prefs else True,
            "avatar_enabled": prefs.avatar_enabled if prefs else True,
            "copilot_default": prefs.copilot_default if prefs else False,
            "daily_reminder_enabled": prefs.daily_reminder_enabled if prefs else True,
            "weekly_summary_enabled": prefs.weekly_summary_enabled if prefs else True,
            "consent_audio_recording": prefs.consent_audio_recording if prefs else False,
            "memory_personalization_enabled": prefs.memory_personalization_enabled if prefs else True,
            "interview_goals": prefs.interview_goals if prefs else [],
        },
    }


@router.post("/auth/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def register(payload: UserRegisterRequest, request: Request, db: Session = Depends(get_db)):
    auth_rate_limiter.check(request, "register")
    existing = db.query(User).filter(User.email == payload.email.lower()).first()
    if existing:
        raise HTTPException(status_code=400, detail="An account with this email already exists.")

    user = User(
        email=payload.email.lower(),
        full_name=payload.full_name.strip(),
        hashed_password=hash_password(payload.password),
    )
    db.add(user)
    db.flush()

    profile = UserProfile(user_id=user.id)
    prefs = UserPreference(user_id=user.id)
    welcome_notif = Notification(
        user_id=user.id,
        title="Welcome to InterviewGenius AI",
        message="Upload your resume or start your first adaptive AI mock interview to begin tracking your readiness.",
        notification_type="milestone",
    )
    db.add_all([profile, prefs, welcome_notif])
    db.commit()
    db.refresh(user)

    log_audit_event(db, "user_registered", user_id=user.id, ip_address=request.client.host if request.client else "")

    return TokenResponse(
        access_token=create_access_token(str(user.id)),
        refresh_token=create_refresh_token(str(user.id)),
        user=_serialize_user(user),
    )


@router.post("/auth/login", response_model=TokenResponse)
def login(payload: UserLoginRequest, request: Request, db: Session = Depends(get_db)):
    auth_rate_limiter.check(request, "login")
    user = db.query(User).filter(User.email == payload.email.lower()).first()
    if not user or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Invalid email or password.")
    if not user.is_active:
        raise HTTPException(status_code=403, detail="Account is deactivated.")

    log_audit_event(db, "user_logged_in", user_id=user.id, ip_address=request.client.host if request.client else "")

    return TokenResponse(
        access_token=create_access_token(str(user.id)),
        refresh_token=create_refresh_token(str(user.id)),
        user=_serialize_user(user),
    )


@router.post("/auth/refresh")
def refresh_token(refresh_token: str, db: Session = Depends(get_db)):
    payload = decode_token(refresh_token)
    if not payload or payload.get("type") != "refresh":
        raise HTTPException(status_code=401, detail="Invalid refresh token.")
    user_id = payload.get("sub")
    user = db.query(User).filter(User.id == int(user_id), User.is_active == True).first()
    if not user:
        raise HTTPException(status_code=401, detail="User not found.")
    return {
        "access_token": create_access_token(str(user.id)),
        "token_type": "bearer",
    }


@router.post("/auth/logout")
def logout(request: Request, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    log_audit_event(db, "user_logged_out", user_id=current_user.id, ip_address=request.client.host if request.client else "")
    return {"message": "Logged out successfully."}


@router.post("/auth/forgot-password")
def forgot_password(payload: ForgotPasswordRequest, request: Request, db: Session = Depends(get_db)):
    auth_rate_limiter.check(request, "forgot_password")
    user = db.query(User).filter(User.email == payload.email.lower()).first()
    if not user:
        return {"message": "If an account exists for that email, a password reset token has been generated."}

    token = secrets.token_urlsafe(32)
    reset_entry = PasswordResetToken(
        user_id=user.id,
        token=token,
        expires_at=datetime.now(timezone.utc) + timedelta(minutes=30),
    )
    db.add(reset_entry)
    db.commit()
    log_audit_event(db, "password_reset_requested", user_id=user.id)

    # In production, email this token. In development, return it for local testing.
    resp = {"message": "If an account exists for that email, a password reset token has been generated."}
    if settings.ENVIRONMENT == "development":
        resp["dev_reset_token"] = token
    return resp


@router.post("/auth/reset-password")
def reset_password(payload: ResetPasswordRequest, db: Session = Depends(get_db)):
    entry = (
        db.query(PasswordResetToken)
        .filter(PasswordResetToken.token == payload.token, PasswordResetToken.used == False)
        .first()
    )
    if not entry:
        raise HTTPException(status_code=400, detail="Invalid or already used reset token.")
    expires_at = entry.expires_at
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    if expires_at < datetime.now(timezone.utc):
        raise HTTPException(status_code=400, detail="Reset token has expired.")

    user = db.query(User).filter(User.id == entry.user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found.")

    user.hashed_password = hash_password(payload.new_password)
    entry.used = True
    db.commit()
    log_audit_event(db, "password_reset_completed", user_id=user.id)
    return {"message": "Password reset successfully."}


@router.get("/profile")
def get_profile(current_user: User = Depends(get_current_user)):
    return _serialize_user(current_user)


@router.put("/profile")
def update_profile(
    payload: ProfileUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if payload.full_name is not None:
        current_user.full_name = payload.full_name.strip()

    profile = current_user.profile
    if not profile:
        profile = UserProfile(user_id=current_user.id)
        db.add(profile)

    for field in [
        "education",
        "experience_level",
        "technical_skills",
        "preferred_job_role",
        "target_companies",
        "preferred_language",
        "bio",
    ]:
        val = getattr(payload, field)
        if val is not None:
            setattr(profile, field, val)

    db.commit()
    db.refresh(current_user)
    return _serialize_user(current_user)


@router.post("/profile/avatar")
async def upload_avatar(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    allowed_exts = {".png", ".jpg", ".jpeg", ".webp"}
    ext = Path(file.filename or "").suffix.lower()
    if ext not in allowed_exts:
        raise HTTPException(status_code=400, detail="Only PNG, JPG, JPEG, or WEBP images are allowed.")

    contents = await file.read()
    if len(contents) > 5 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="Avatar image must be under 5MB.")

    avatar_dir = Path(settings.UPLOAD_DIR) / "avatars"
    avatar_dir.mkdir(parents=True, exist_ok=True)
    filename = f"user_{current_user.id}_{secrets.token_hex(6)}{ext}"
    file_path = avatar_dir / filename
    with open(file_path, "wb") as f:
        f.write(contents)

    profile = current_user.profile
    if not profile:
        profile = UserProfile(user_id=current_user.id)
        db.add(profile)
    profile.avatar_url = f"/uploads/avatars/{filename}"
    db.commit()
    return {"avatar_url": profile.avatar_url}


@router.put("/preferences")
def update_preferences(
    payload: PreferencesUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    prefs = current_user.preferences
    if not prefs:
        prefs = UserPreference(user_id=current_user.id)
        db.add(prefs)

    for field in [
        "theme",
        "voice_enabled",
        "avatar_enabled",
        "copilot_default",
        "daily_reminder_enabled",
        "weekly_summary_enabled",
        "consent_audio_recording",
        "memory_personalization_enabled",
        "interview_goals",
    ]:
        val = getattr(payload, field)
        if val is not None:
            setattr(prefs, field, val)

    db.commit()
    db.refresh(current_user)
    return _serialize_user(current_user)


@router.get("/privacy/export")
def export_user_data(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    data = _serialize_user(current_user)
    data["resumes_count"] = len(current_user.resumes)
    data["interviews"] = [
        {
            "id": iv.id,
            "job_role": iv.job_role,
            "category": iv.category,
            "status": iv.status,
            "overall_score": iv.overall_score,
            "created_at": iv.created_at.isoformat() if iv.created_at else None,
        }
        for iv in current_user.interviews
    ]
    data["saved_answers"] = [
        {
            "id": sa.id,
            "question_prompt": sa.question_prompt,
            "improved_answer": sa.improved_answer,
            "created_at": sa.created_at.isoformat() if sa.created_at else None,
        }
        for sa in current_user.saved_answers
    ]
    log_audit_event(db, "user_data_exported", user_id=current_user.id)
    return data


@router.delete("/privacy/account")
def delete_account(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    user_id = current_user.id
    db.delete(current_user)
    db.commit()
    log_audit_event(db, "user_account_deleted", user_id=user_id)
    return {"message": "Your account and all associated data have been permanently deleted."}
