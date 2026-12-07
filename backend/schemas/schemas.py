"""Pydantic v2 request, response, and structured AI output schemas."""

from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, EmailStr, Field


# --- Auth & Profile ---

class UserRegisterRequest(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=120)
    email: EmailStr
    password: str = Field(..., min_length=6, max_length=128)


class UserLoginRequest(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    user: Dict[str, Any]


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ResetPasswordRequest(BaseModel):
    token: str
    new_password: str = Field(..., min_length=6, max_length=128)


class ProfileUpdateRequest(BaseModel):
    full_name: Optional[str] = None
    education: Optional[str] = None
    experience_level: Optional[str] = None
    technical_skills: Optional[List[str]] = None
    preferred_job_role: Optional[str] = None
    target_companies: Optional[List[str]] = None
    preferred_language: Optional[str] = None
    bio: Optional[str] = None


class PreferencesUpdateRequest(BaseModel):
    theme: Optional[str] = None
    voice_enabled: Optional[bool] = None
    avatar_enabled: Optional[bool] = None
    copilot_default: Optional[bool] = None
    daily_reminder_enabled: Optional[bool] = None
    weekly_summary_enabled: Optional[bool] = None
    consent_audio_recording: Optional[bool] = None
    memory_personalization_enabled: Optional[bool] = None
    interview_goals: Optional[List[str]] = None


# --- Resume & Job Description ---

class ResumeAnalyzeRequest(BaseModel):
    resume_id: int
    job_description_id: Optional[int] = None


class JobAnalyzeRequest(BaseModel):
    title: str = "Target Role"
    company: str = ""
    raw_text: str = Field(..., min_length=20)


class JobMatchRequest(BaseModel):
    job_description_id: int
    resume_id: Optional[int] = None


# --- Interview ---

class InterviewCreateRequest(BaseModel):
    job_role: str = Field(..., min_length=2)
    experience_level: str = "Fresher"
    category: str = "Technical interview"
    difficulty: str = "medium"
    duration_minutes: int = Field(default=20, ge=5, le=90)
    mode: str = Field(default="text")  # "voice" or "text"
    language: str = "English"
    target_company: str = ""
    copilot_enabled: bool = False
    resume_id: Optional[int] = None
    job_description_id: Optional[int] = None


class InterviewStartRequest(BaseModel):
    interview_id: int


class InterviewAnswerRequest(BaseModel):
    interview_id: int
    question_id: int
    answer_text: str = Field(..., min_length=1)
    duration_seconds: float = 0.0
    voice_metrics: Optional[Dict[str, Any]] = None


class InterviewEvaluateRequest(BaseModel):
    interview_id: int
    question_id: int


class InterviewNextQuestionRequest(BaseModel):
    interview_id: int


class InterviewEndRequest(BaseModel):
    interview_id: int


class CopilotHintRequest(BaseModel):
    question_text: str
    partial_answer: str = ""
    category: str = "Technical interview"
    language: str = "English"


# --- Structured AI Evaluation Schema ---

class EvaluationSchema(BaseModel):
    score: float = Field(..., ge=0, le=100)
    technical_correctness: float = Field(default=70, ge=0, le=100)
    relevance: float = Field(default=75, ge=0, le=100)
    completeness: float = Field(default=70, ge=0, le=100)
    communication_clarity: float = Field(default=75, ge=0, le=100)
    strengths: List[str] = Field(default_factory=list)
    weaknesses: List[str] = Field(default_factory=list)
    missing_concepts: List[str] = Field(default_factory=list)
    technical_corrections: List[str] = Field(default_factory=list)
    suggested_improvements: List[str] = Field(default_factory=list)
    improved_sample_answer: str = ""
    star_breakdown: Dict[str, str] = Field(default_factory=dict)
    follow_up_question: str = ""
    recommended_difficulty: str = "medium"


# --- Coding ---

class CodingGenerateRequest(BaseModel):
    difficulty: str = "medium"
    topic: str = "Arrays & Hashing"
    language: str = "python"
    target_company: str = ""


class CodingTestCase(BaseModel):
    input: str
    expected_output: str
    is_hidden: bool = False


class CodingExecuteRequest(BaseModel):
    language: str
    source_code: str
    test_cases: List[CodingTestCase] = Field(default_factory=list)


class CodingEvaluateRequest(BaseModel):
    problem_title: str
    problem_description: str
    language: str
    source_code: str
    passed_tests: int = 0
    total_tests: int = 0
    execution_time_ms: float = 0.0


# --- STAR Builder ---

class StarBuilderRequest(BaseModel):
    question_prompt: str
    incomplete_answer: str = Field(..., min_length=10)
    language: str = "English"
    save_answer: bool = False
    tags: List[str] = Field(default_factory=list)


# --- Learning Coach ---

class LearningRoadmapRequest(BaseModel):
    target_role: str = "Software Engineer"
    focus_topics: List[str] = Field(default_factory=list)
