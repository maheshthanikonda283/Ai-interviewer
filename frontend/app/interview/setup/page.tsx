"use client";

import React, { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { Building2, Mic, MessageSquare, Sparkles } from "lucide-react";
import { AppShell } from "@/components/AppShell";
import { apiFetch } from "@/services/api";
import { useAuth } from "@/contexts/AuthContext";

const CATEGORIES = [
  "Technical interview",
  "HR interview",
  "Behavioral interview",
  "Coding interview",
  "System design interview",
  "Managerial interview",
  "Company-specific practice",
];

const LANGUAGES = ["English", "Hindi", "Telugu", "Spanish", "French", "German"];

export default function InterviewSetupPage() {
  const { user, notify } = useAuth();
  const router = useRouter();
  const [jobRole, setJobRole] = useState(user?.profile?.preferred_job_role || "Software Engineer");
  const [experienceLevel, setExperienceLevel] = useState(user?.profile?.experience_level || "Fresher");
  const [category, setCategory] = useState(CATEGORIES[0]);
  const [difficulty, setDifficulty] = useState("medium");
  const [duration, setDuration] = useState(20);
  const [mode, setMode] = useState<"voice" | "text">("voice");
  const [language, setLanguage] = useState(user?.profile?.preferred_language || "English");
  const [targetCompany, setTargetCompany] = useState("");
  const [copilotEnabled, setCopilotEnabled] = useState(false);
  const [companyPreview, setCompanyPreview] = useState<any>(null);
  const [creating, setCreating] = useState(false);

  useEffect(() => {
    if (targetCompany.trim().length >= 2) {
      const t = setTimeout(() => {
        apiFetch(`/company-simulator?company=${encodeURIComponent(targetCompany)}&role=${encodeURIComponent(jobRole)}&level=${encodeURIComponent(experienceLevel)}`)
          .then(setCompanyPreview)
          .catch(() => {});
      }, 400);
      return () => clearTimeout(t);
    } else {
      setCompanyPreview(null);
    }
  }, [targetCompany, jobRole, experienceLevel]);

  const handleStart = async (e: React.FormEvent) => {
    e.preventDefault();
    setCreating(true);
    try {
      const iv = await apiFetch("/interview/create", {
        method: "POST",
        body: JSON.stringify({
          job_role: jobRole,
          experience_level: experienceLevel,
          category,
          difficulty,
          duration_minutes: duration,
          mode,
          language,
          target_company: targetCompany,
          copilot_enabled: copilotEnabled,
        }),
      });
      router.push(`/interview/${iv.id}`);
    } catch (err: any) {
      notify(err.message || "Failed to create interview", "error");
      setCreating(false);
    }
  };

  return (
    <AppShell>
      <div className="max-w-3xl mx-auto space-y-6">
        <div>
          <h1 className="text-2xl font-bold">Configure AI Mock Interview</h1>
          <p className="text-sm text-slate-400">Customize role, category, difficulty, language, and real-time voice or text mode.</p>
        </div>

        <form onSubmit={handleStart} className="glass-card p-6 space-y-5">
          <div className="grid sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1.5">Job Role</label>
              <input
                type="text"
                required
                value={jobRole}
                onChange={(e) => setJobRole(e.target.value)}
                className="w-full rounded-xl bg-slate-950/80 border border-white/10 px-4 py-2.5 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1.5">Experience Level</label>
              <select
                value={experienceLevel}
                onChange={(e) => setExperienceLevel(e.target.value)}
                className="w-full rounded-xl bg-slate-950/80 border border-white/10 px-4 py-2.5 text-sm"
              >
                <option>College Student</option>
                <option>Fresher</option>
                <option>Mid-Level (2-5 yrs)</option>
                <option>Senior (5+ yrs)</option>
              </select>
            </div>
          </div>

          <div className="grid sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1.5">Interview Category</label>
              <select
                value={category}
                onChange={(e) => setCategory(e.target.value)}
                className="w-full rounded-xl bg-slate-950/80 border border-white/10 px-4 py-2.5 text-sm"
              >
                {CATEGORIES.map((c) => (
                  <option key={c}>{c}</option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1.5">Language</label>
              <select
                value={language}
                onChange={(e) => setLanguage(e.target.value)}
                className="w-full rounded-xl bg-slate-950/80 border border-white/10 px-4 py-2.5 text-sm"
              >
                {LANGUAGES.map((l) => (
                  <option key={l}>{l}</option>
                ))}
              </select>
            </div>
          </div>

          <div className="grid sm:grid-cols-3 gap-4">
            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1.5">Difficulty</label>
              <select
                value={difficulty}
                onChange={(e) => setDifficulty(e.target.value)}
                className="w-full rounded-xl bg-slate-950/80 border border-white/10 px-4 py-2.5 text-sm"
              >
                <option value="easy">Easy</option>
                <option value="medium">Medium</option>
                <option value="hard">Hard</option>
              </select>
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1.5">Duration (minutes)</label>
              <input
                type="number"
                min={5}
                max={90}
                value={duration}
                onChange={(e) => setDuration(Number(e.target.value))}
                className="w-full rounded-xl bg-slate-950/80 border border-white/10 px-4 py-2.5 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1.5">Target Company (Optional)</label>
              <input
                type="text"
                value={targetCompany}
                onChange={(e) => setTargetCompany(e.target.value)}
                placeholder="e.g., Google, Amazon"
                className="w-full rounded-xl bg-slate-950/80 border border-white/10 px-4 py-2.5 text-sm"
              />
            </div>
          </div>

          <div className="grid sm:grid-cols-2 gap-4">
            <button
              type="button"
              onClick={() => setMode("voice")}
              className={`p-4 rounded-xl border text-left flex items-center gap-3 transition ${
                mode === "voice"
                  ? "bg-indigo-600/20 border-indigo-500 text-indigo-200"
                  : "border-white/10 text-slate-400 hover:bg-white/5"
              }`}
            >
              <Mic className="w-5 h-5 shrink-0" />
              <div>
                <div className="font-semibold text-sm">Real-Time Voice Mode</div>
                <div className="text-xs opacity-75">Live mic transcription, waveform, and spoken AI interviewer</div>
              </div>
            </button>
            <button
              type="button"
              onClick={() => setMode("text")}
              className={`p-4 rounded-xl border text-left flex items-center gap-3 transition ${
                mode === "text"
                  ? "bg-indigo-600/20 border-indigo-500 text-indigo-200"
                  : "border-white/10 text-slate-400 hover:bg-white/5"
              }`}
            >
              <MessageSquare className="w-5 h-5 shrink-0" />
              <div>
                <div className="font-semibold text-sm">Interactive Text Mode</div>
                <div className="text-xs opacity-75">Type answers with real-time WebSocket evaluation</div>
              </div>
            </button>
          </div>

          <label className="flex items-start gap-3 p-4 rounded-xl bg-white/5 cursor-pointer">
            <input
              type="checkbox"
              checked={copilotEnabled}
              onChange={(e) => setCopilotEnabled(e.target.checked)}
              className="mt-1 rounded"
            />
            <div>
              <div className="text-sm font-medium flex items-center gap-1.5">
                <Sparkles className="w-4 h-4 text-amber-400" /> Enable Live Answer Copilot (Practice Mode Only)
              </div>
              <div className="text-xs text-slate-400">
                Provides real-time keyword & STAR structure hints while practicing. Keep disabled for genuine scored mock assessments.
              </div>
            </div>
          </label>

          {companyPreview && (
            <div className="p-4 rounded-xl bg-indigo-500/10 border border-indigo-500/30 space-y-1.5">
              <div className="text-xs font-semibold text-indigo-300 flex items-center gap-1.5">
                <Building2 className="w-3.5 h-3.5" /> Company Practice Simulator: {companyPreview.company}
              </div>
              <p className="text-xs text-slate-300">{companyPreview.disclaimer}</p>
            </div>
          )}

          <button
            type="submit"
            disabled={creating}
            className="w-full py-3 rounded-xl bg-indigo-600 hover:bg-indigo-500 font-semibold text-sm transition disabled:opacity-50"
          >
            {creating ? "Launching Interview Room..." : "Launch Live AI Interview"}
          </button>
        </form>
      </div>
    </AppShell>
  );
}
