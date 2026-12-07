"use client";

import React, { useEffect, useState } from "react";
import { CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { AppShell } from "@/components/AppShell";
import { apiFetch } from "@/services/api";

export default function AnalyticsPage() {
  const [progress, setProgress] = useState<any>(null);
  const [gaps, setGaps] = useState<any>(null);

  useEffect(() => {
    apiFetch("/analytics/progress").then(setProgress).catch(() => {});
    apiFetch("/analytics/skill-gaps").then(setGaps).catch(() => {});
  }, []);

  return (
    <AppShell>
      <div className="space-y-6">
        <div>
          <h1 className="text-2xl font-bold">Performance & Skill Gap Analytics</h1>
          <p className="text-sm text-slate-400">Analyze historical trends, strong & weak topics, and missing skills across resume, JD, and interviews.</p>
        </div>

        <div className="glass-card p-6">
          <h2 className="font-semibold text-base mb-4">Historical Score Progression</h2>
          {progress?.sessions?.length ? (
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={progress.sessions}>
                  <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.08)" />
                  <XAxis dataKey="job_role" stroke="#94a3b8" fontSize={11} />
                  <YAxis domain={[0, 100]} stroke="#94a3b8" fontSize={12} />
                  <Tooltip contentStyle={{ backgroundColor: "#0f172a", borderColor: "#334155" }} />
                  <Line type="monotone" dataKey="overall_score" stroke="#6366f1" strokeWidth={2} />
                  <Line type="monotone" dataKey="technical_score" stroke="#10b981" strokeWidth={2} />
                  <Line type="monotone" dataKey="communication_score" stroke="#06b6d4" strokeWidth={2} />
                </LineChart>
              </ResponsiveContainer>
            </div>
          ) : (
            <p className="text-sm text-slate-400 py-12 text-center">Complete interviews to view progression charts.</p>
          )}
        </div>

        <div className="grid sm:grid-cols-3 gap-6">
          <div className="glass-card p-5 space-y-2">
            <h3 className="text-sm font-semibold text-emerald-400">Strong Topics</h3>
            <div className="flex flex-wrap gap-2">
              {(gaps?.strong_topics || []).map((t: string) => (
                <span key={t} className="px-2.5 py-1 rounded-lg bg-emerald-500/15 text-emerald-300 text-xs">{t}</span>
              ))}
              {!gaps?.strong_topics?.length && <span className="text-xs text-slate-400">None recorded yet</span>}
            </div>
          </div>

          <div className="glass-card p-5 space-y-2">
            <h3 className="text-sm font-semibold text-amber-400">Weak Topics</h3>
            <div className="flex flex-wrap gap-2">
              {(gaps?.weak_topics || []).map((t: string) => (
                <span key={t} className="px-2.5 py-1 rounded-lg bg-amber-500/15 text-amber-300 text-xs">{t}</span>
              ))}
              {!gaps?.weak_topics?.length && <span className="text-xs text-slate-400">None recorded yet</span>}
            </div>
          </div>

          <div className="glass-card p-5 space-y-2">
            <h3 className="text-sm font-semibold text-rose-400">Missing JD Skills</h3>
            <div className="flex flex-wrap gap-2">
              {(gaps?.missing_technical_skills || []).map((t: string) => (
                <span key={t} className="px-2.5 py-1 rounded-lg bg-rose-500/15 text-rose-300 text-xs">{t}</span>
              ))}
              {!gaps?.missing_technical_skills?.length && <span className="text-xs text-slate-400">No gaps detected</span>}
            </div>
          </div>
        </div>
      </div>
    </AppShell>
  );
}
