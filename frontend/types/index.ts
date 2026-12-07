export interface UserProfile {
  education: string;
  experience_level: string;
  technical_skills: string[];
  preferred_job_role: string;
  target_companies: string[];
  preferred_language: string;
  avatar_url: string;
  bio: string;
  streak_days: number;
}

export interface UserPreferences {
  theme: string;
  voice_enabled: boolean;
  avatar_enabled: boolean;
  copilot_default: boolean;
  daily_reminder_enabled: boolean;
  weekly_summary_enabled: boolean;
  consent_audio_recording: boolean;
  memory_personalization_enabled: boolean;
  interview_goals: string[];
}

export interface User {
  id: number;
  email: string;
  full_name: string;
  created_at?: string;
  profile: UserProfile;
  preferences: UserPreferences;
}

export interface InterviewQuestion {
  id: number;
  order_index: number;
  question_text: string;
  topic: string;
  difficulty: string;
  question_type: string;
  is_follow_up: boolean;
  ai_mode_used?: string;
}

export interface EvaluationData {
  score: number;
  technical_correctness: number;
  relevance: number;
  completeness: number;
  communication_clarity: number;
  strengths: string[];
  weaknesses: string[];
  missing_concepts: string[];
  technical_corrections: string[];
  suggested_improvements: string[];
  improved_sample_answer: string;
  star_breakdown: Record<string, string>;
  follow_up_question: string;
  ai_mode_used?: string;
}

export interface VoiceMetrics {
  word_count: number;
  duration_seconds: number;
  words_per_minute: number;
  filler_word_count: number;
  repeated_phrases: string[];
  response_completeness: string;
}
