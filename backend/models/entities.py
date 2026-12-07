"""SQLAlchemy ORM models for InterviewGenius AI."""

from datetime import datetime, timezone
from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    JSON,
    String,
    Text,
    Index,
)
from sqlalchemy.orm import relationship

from database.session import Base


def utcnow():
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    full_name = Column(String(255), nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    profile = relationship("UserProfile", back_populates="user", uselist=False, cascade="all, delete-orphan")
    preferences = relationship("UserPreference", back_populates="user", uselist=False, cascade="all, delete-orphan")
    resumes = relationship("Resume", back_populates="user", cascade="all, delete-orphan")
    job_descriptions = relationship("JobDescription", back_populates="user", cascade="all, delete-orphan")
    interviews = relationship("Interview", back_populates="user", cascade="all, delete-orphan")
    skill_assessments = relationship("SkillAssessment", back_populates="user", cascade="all, delete-orphan")
    learning_recommendations = relationship("LearningRecommendation", back_populates="user", cascade="all, delete-orphan")
    saved_answers = relationship("SavedAnswer", back_populates="user", cascade="all, delete-orphan")
    notifications = relationship("Notification", back_populates="user", cascade="all, delete-orphan")


class PasswordResetToken(Base):
    __tablename__ = "password_reset_tokens"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    token = Column(String(255), unique=True, nullable=False, index=True)
    expires_at = Column(DateTime(timezone=True), nullable=False)
    used = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class UserProfile(Base):
    __tablename__ = "user_profiles"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    education = Column(String(255), default="")
    experience_level = Column(String(100), default="Fresher")
    technical_skills = Column(JSON, default=list)
    preferred_job_role = Column(String(255), default="Software Engineer")
    target_companies = Column(JSON, default=list)
    preferred_language = Column(String(50), default="English")
    avatar_url = Column(String(500), default="")
    bio = Column(Text, default="")
    streak_days = Column(Integer, default=0)
    last_practice_date = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    user = relationship("User", back_populates="profile")


class UserPreference(Base):
    __tablename__ = "user_preferences"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    theme = Column(String(20), default="dark")
    voice_enabled = Column(Boolean, default=True)
    avatar_enabled = Column(Boolean, default=True)
    copilot_default = Column(Boolean, default=False)
    daily_reminder_enabled = Column(Boolean, default=True)
    weekly_summary_enabled = Column(Boolean, default=True)
    consent_audio_recording = Column(Boolean, default=False)
    memory_personalization_enabled = Column(Boolean, default=True)
    interview_goals = Column(JSON, default=list)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    user = relationship("User", back_populates="preferences")


class Resume(Base):
    __tablename__ = "resumes"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    filename = Column(String(255), nullable=False)
    file_path = Column(String(500), nullable=False)
    raw_text = Column(Text, default="")
    extracted_data = Column(JSON, default=dict)
    analysis_report = Column(JSON, default=dict)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    user = relationship("User", back_populates="resumes")


class JobDescription(Base):
    __tablename__ = "job_descriptions"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String(255), default="Target Role")
    company = Column(String(255), default="")
    raw_text = Column(Text, nullable=False)
    extracted_data = Column(JSON, default=dict)
    match_report = Column(JSON, default=dict)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    user = relationship("User", back_populates="job_descriptions")


class Interview(Base):
    __tablename__ = "interviews"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    job_role = Column(String(255), nullable=False)
    experience_level = Column(String(100), nullable=False)
    category = Column(String(100), nullable=False)
    difficulty = Column(String(50), default="medium")
    duration_minutes = Column(Integer, default=20)
    mode = Column(String(20), default="text")  # "voice" or "text"
    language = Column(String(50), default="English")
    target_company = Column(String(255), default="")
    copilot_enabled = Column(Boolean, default=False)
    resume_id = Column(Integer, ForeignKey("resumes.id", ondelete="SET NULL"), nullable=True)
    job_description_id = Column(Integer, ForeignKey("job_descriptions.id", ondelete="SET NULL"), nullable=True)
    status = Column(String(50), default="created", index=True)  # created, in_progress, paused, completed
    overall_score = Column(Float, nullable=True)
    technical_score = Column(Float, nullable=True)
    communication_score = Column(Float, nullable=True)
    summary_report = Column(JSON, default=dict)
    started_at = Column(DateTime(timezone=True), nullable=True)
    ended_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    user = relationship("User", back_populates="interviews")
    sessions = relationship("InterviewSession", back_populates="interview", cascade="all, delete-orphan")
    questions = relationship("InterviewQuestion", back_populates="interview", cascade="all, delete-orphan")


class InterviewSession(Base):
    __tablename__ = "interview_sessions"

    id = Column(Integer, primary_key=True, index=True)
    interview_id = Column(Integer, ForeignKey("interviews.id", ondelete="CASCADE"), nullable=False, index=True)
    session_token = Column(String(255), unique=True, nullable=False, index=True)
    current_difficulty = Column(String(50), default="medium")
    current_question_index = Column(Integer, default=0)
    topics_covered = Column(JSON, default=list)
    elapsed_seconds = Column(Integer, default=0)
    is_paused = Column(Boolean, default=False)
    state_snapshot = Column(JSON, default=dict)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    interview = relationship("Interview", back_populates="sessions")


class InterviewQuestion(Base):
    __tablename__ = "interview_questions"

    id = Column(Integer, primary_key=True, index=True)
    interview_id = Column(Integer, ForeignKey("interviews.id", ondelete="CASCADE"), nullable=False, index=True)
    order_index = Column(Integer, nullable=False)
    question_text = Column(Text, nullable=False)
    topic = Column(String(150), default="General")
    difficulty = Column(String(50), default="medium")
    question_type = Column(String(50), default="technical")  # introductory, technical, behavioral, follow_up, coding, system_design
    is_follow_up = Column(Boolean, default=False)
    ai_mode_used = Column(String(20), default="openai")
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    interview = relationship("Interview", back_populates="questions")
    answer = relationship("UserAnswer", back_populates="question", uselist=False, cascade="all, delete-orphan")


class UserAnswer(Base):
    __tablename__ = "user_answers"

    id = Column(Integer, primary_key=True, index=True)
    question_id = Column(Integer, ForeignKey("interview_questions.id", ondelete="CASCADE"), unique=True, nullable=False)
    interview_id = Column(Integer, ForeignKey("interviews.id", ondelete="CASCADE"), nullable=False, index=True)
    answer_text = Column(Text, nullable=False)
    duration_seconds = Column(Float, default=0.0)
    voice_metrics = Column(JSON, default=dict)  # wpm, filler_words, pauses, etc.
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    question = relationship("InterviewQuestion", back_populates="answer")
    evaluation = relationship("EvaluationResult", back_populates="answer", uselist=False, cascade="all, delete-orphan")


class EvaluationResult(Base):
    __tablename__ = "evaluation_results"

    id = Column(Integer, primary_key=True, index=True)
    answer_id = Column(Integer, ForeignKey("user_answers.id", ondelete="CASCADE"), unique=True, nullable=False)
    score = Column(Float, nullable=False)
    technical_correctness = Column(Float, default=0.0)
    relevance = Column(Float, default=0.0)
    completeness = Column(Float, default=0.0)
    communication_clarity = Column(Float, default=0.0)
    strengths = Column(JSON, default=list)
    weaknesses = Column(JSON, default=list)
    missing_concepts = Column(JSON, default=list)
    technical_corrections = Column(JSON, default=list)
    suggested_improvements = Column(JSON, default=list)
    improved_sample_answer = Column(Text, default="")
    star_breakdown = Column(JSON, default=dict)
    follow_up_question = Column(Text, default="")
    ai_mode_used = Column(String(20), default="openai")
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    answer = relationship("UserAnswer", back_populates="evaluation")


class Skill(Base):
    __tablename__ = "skills"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(150), unique=True, index=True, nullable=False)
    category = Column(String(100), default="Technical")


class SkillAssessment(Base):
    __tablename__ = "skill_assessments"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    skill_id = Column(Integer, ForeignKey("skills.id", ondelete="CASCADE"), nullable=False, index=True)
    proficiency_score = Column(Float, default=50.0)
    source = Column(String(50), default="interview")  # resume, jd, interview
    status = Column(String(50), default="developing")  # strong, developing, weak, missing
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    user = relationship("User", back_populates="skill_assessments")
    skill = relationship("Skill")


class LearningRecommendation(Base):
    __tablename__ = "learning_recommendations"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    topic = Column(String(255), nullable=False)
    priority = Column(String(50), default="medium")
    recommendation_type = Column(String(50), default="roadmap")  # roadmap, flashcard, quiz, daily_challenge
    content = Column(JSON, default=dict)
    is_completed = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    user = relationship("User", back_populates="learning_recommendations")


class SavedAnswer(Base):
    __tablename__ = "saved_answers"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    question_prompt = Column(Text, nullable=False)
    original_answer = Column(Text, default="")
    improved_answer = Column(Text, nullable=False)
    star_breakdown = Column(JSON, default=dict)
    tags = Column(JSON, default=list)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    user = relationship("User", back_populates="saved_answers")


class Notification(Base):
    __tablename__ = "notifications"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String(255), nullable=False)
    message = Column(Text, nullable=False)
    notification_type = Column(String(50), default="info")
    is_read = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    user = relationship("User", back_populates="notifications")


class CodingSubmission(Base):
    __tablename__ = "coding_submissions"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    problem_title = Column(String(255), nullable=False)
    problem_data = Column(JSON, default=dict)
    language = Column(String(50), nullable=False)
    source_code = Column(Text, nullable=False)
    passed_tests = Column(Integer, default=0)
    total_tests = Column(Integer, default=0)
    execution_time_ms = Column(Float, default=0.0)
    ai_review = Column(JSON, default=dict)
    score = Column(Float, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, nullable=True, index=True)
    action = Column(String(150), nullable=False)
    details = Column(JSON, default=dict)
    ip_address = Column(String(64), default="")
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


Index("ix_interviews_user_created", Interview.user_id, Interview.created_at)
Index("ix_skill_assessments_user_skill", SkillAssessment.user_id, SkillAssessment.skill_id)
