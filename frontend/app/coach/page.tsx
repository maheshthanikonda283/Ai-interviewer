"use client";

import React, { useState } from "react";
import { BookOpen, CheckCircle2 } from "lucide-react";
import { AppShell } from "@/components/AppShell";
import { apiFetch } from "@/services/api";
import { useAuth } from "@/contexts/AuthContext";

export default function LearningCoachPage() {
  const { user, notify } = useAuth();
  const [targetRole, setTargetRole] = useState(user?.profile?.preferred_job_role || "Software Engineer");
  const [plan, setPlan] = useState<any>(null);
  const [flippedIdx, setFlippedIdx] = useState<number | null>(null);
  const [quizAnswers, setQuizAnswers] = useState<Record<number, string>>({});
  const [busy, setBusy] = useState(false);

  const handleGenerate = async () => {
    setBusy(true);
    try {
      const res = await apiFetch("/learning/roadmap", {
        method: "POST",
        body: JSON.stringify({ target_role: targetRole }),
      });
      setPlan(res);
      notify("Personalized learning plan ready!", "success");
    } catch (err: any) {
      notify(err.message, "error");
    } finally {
      setBusy(false);
    }
  };

  return (
    <AppShell>
      <div className="space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <h1 className="text-2xl font-bold">Personalized AI Learning Coach</h1>
            <p className="text-sm text-slate-400">Daily challenges, weekly study plans, flashcards, and quizzes tailored to your weak topics.</p>
          </div>
          <div className="flex gap-2">
            <input
              value={targetRole}
              onChange={(e) => setTargetRole(e.target.value)}
              className="rounded-xl bg-slate-900 border border-white/10 px-3 py-2 text-sm"
            />
            <button onClick={handleGenerate} disabled={busy} className="inline-flex items-center gap-2 px-4 py-2 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-sm font-semibold">
              <BookOpen className="w-4 h-4" /> {busy ? "Generating..." : "Generate Plan"}
            </button>
          </div>
        </div>

        {plan ? (
          <div className="grid lg:grid-cols-2 gap-6">
            <div className="glass-card p-6 space-y-4">
              <h2 className="font-semibold text-base text-amber-300">{plan.daily_challenge?.title}</h2>
              <p className="text-sm text-slate-300">{plan.daily_challenge?.prompt}</p>
              <h3 className="font-semibold text-sm pt-2">Weekly Preparation Plan</h3>
              <div className="space-y-2">
                {(plan.weekly_plan || []).map((w: any, i: number) => (
                  <div key={i} className="p-3 rounded-xl bg-white/5 text-sm">
                    <div className="text-xs font-semibold text-indigo-400">{w.day} • {w.topic}</div>
                    <div className="text-slate-300">{w.activity}</div>
                  </div>
                ))}
              </div>
            </div>

            <div className="space-y-6">
              <div className="glass-card p-6 space-y-3">
                <h2 className="font-semibold text-base">Flashcards (Click to flip)</h2>
                {(plan.flashcards || []).map((fc: any, idx: number) => (
                  <button
                    key={idx}
                    onClick={() => setFlippedIdx(flippedIdx === idx ? null : idx)}
                    className="w-full text-left p-4 rounded-xl bg-white/5 hover:bg-white/10 transition text-sm"
                  >
                    <div className="text-xs text-indigo-400 mb-1">{flippedIdx === idx ? "Answer" : "Prompt"}</div>
                    {flippedIdx === idx ? fc.back : fc.front}
                  </button>
                ))}
              </div>

              <div className="glass-card p-6 space-y-3">
                <h2 className="font-semibold text-base">Quick Practice Quiz</h2>
                {(plan.quiz || []).map((q: any, qi: number) => (
                  <div key={qi} className="space-y-2 text-sm">
                    <div className="font-medium">{q.question}</div>
                    <div className="grid grid-cols-2 gap-2">
                      {(q.options || []).map((opt: string) => {
                        const selected = quizAnswers[qi] === opt;
                        const isCorrect = opt === q.answer;
                        return (
                          <button
                            key={opt}
                            onClick={() => setQuizAnswers((p) => ({ ...p, [qi]: opt }))}
                            className={`p-2 rounded-xl border text-left text-xs flex items-center justify-between ${
                              selected
                                ? isCorrect
                                  ? "border-emerald-500 bg-emerald-500/20"
                                  : "border-rose-500 bg-rose-500/20"
                                : "border-white/10 hover:bg-white/5"
                            }`}
                          >
                            <span>{opt}</span>
                            {selected && isCorrect && <CheckCircle2 className="w-3.5 h-3.5 text-emerald-400" />}
                          </button>
                        );
                      })}
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </div>
        ) : (
          <div className="glass-card p-12 text-center text-slate-400 text-sm">
            Click &ldquo;Generate Plan&rdquo; to create your personalized study roadmap, flashcards, and quiz.
          </div>
        )}
      </div>
    </AppShell>
  );
}
