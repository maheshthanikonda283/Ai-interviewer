"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { ArrowRight, Award, Flame, Mic, Sparkles, Target, TrendingUp } from "lucide-react";
import { AppShell } from "@/components/AppShell";
import { apiFetch } from "@/services/api";

export default function DashboardPage() {
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    apiFetch("/analytics/dashboard")
      .then(setData)
      .catch(() => {})
      .finally(() => setLoading(false));
  }, []);

  return (
    <AppShell>
      <div className="space-y-6">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div>
            <h1 className="text-2xl sm:text-3xl font-bold">
              Welcome back, {data?.candidate_name || "Candidate"}
            </h1>
            <p className="text-sm text-slate-400 mt-1">
              Track your real-time interview readiness, skill growth, and upcoming practice goals.
            </p>
          </div>
          <Link
            href="/interview/setup"
            className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-sm font-semibold transition shadow-lg shadow-indigo-600/20"
          >
            <Mic className="w-4 h-4" /> Start Mock Interview
          </Link>
        </div>

        {loading ? (
          <div className="grid sm:grid-cols-2 lg:grid-cols-5 gap-4">
            {Array.from({ length: 5 }).map((_, i) => (
              <div key={i} className="glass-card h-28 animate-pulse" />
            ))}
          </div>
        ) : (
          <>
            <div className="grid sm:grid-cols-2 lg:grid-cols-5 gap-4">
              <StatCard icon={Target} label="Readiness Score" value={`${data?.readiness_score ?? 0}%`} accent="text-indigo-400" />
              <StatCard icon={Award} label="Interviews Done" value={`${data?.total_interviews ?? 0}`} accent="text-emerald-400" />
              <StatCard icon={TrendingUp} label="Avg Score" value={`${data?.average_score ?? 0}/100`} accent="text-cyan-400" />
              <StatCard icon={Sparkles} label="Technical / Comm" value={`${data?.technical_score ?? 0} / ${data?.communication_score ?? 0}`} accent="text-violet-400" />
              <StatCard icon={Flame} label="Practice Streak" value={`${data?.streak_days ?? 0} days`} accent="text-amber-400" />
            </div>

            <div className="grid lg:grid-cols-2 gap-6">
              <div className="glass-card p-6">
                <h2 className="font-semibold text-base mb-4">Weekly Progress Trend</h2>
                {data?.progress_chart?.length ? (
                  <div className="h-64">
                    <ResponsiveContainer width="100%" height="100%">
                      <AreaChart data={data.progress_chart}>
                        <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.08)" />
                        <XAxis dataKey="date" stroke="#94a3b8" fontSize={12} />
                        <YAxis domain={[0, 100]} stroke="#94a3b8" fontSize={12} />
                        <Tooltip contentStyle={{ backgroundColor: "#0f172a", borderColor: "#334155" }} />
                        <Area type="monotone" dataKey="overall" stroke="#6366f1" fill="#6366f1" fillOpacity={0.25} />
                        <Area type="monotone" dataKey="technical" stroke="#10b981" fill="#10b981" fillOpacity={0.12} />
                      </AreaChart>
                    </ResponsiveContainer>
                  </div>
                ) : (
                  <p className="text-sm text-slate-400 py-16 text-center">
                    Complete your first mock interview to see progress trends.
                  </p>
                )}
              </div>

              <div className="glass-card p-6">
                <h2 className="font-semibold text-base mb-4">Skill Proficiency Graph</h2>
                {data?.skill_graph?.length ? (
                  <div className="h-64">
                    <ResponsiveContainer width="100%" height="100%">
                      <BarChart data={data.skill_graph}>
                        <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.08)" />
                        <XAxis dataKey="skill" stroke="#94a3b8" fontSize={11} />
                        <YAxis domain={[0, 100]} stroke="#94a3b8" fontSize={12} />
                        <Tooltip contentStyle={{ backgroundColor: "#0f172a", borderColor: "#334155" }} />
                        <Bar dataKey="score" fill="#818cf8" radius={[6, 6, 0, 0]} />
                      </BarChart>
                    </ResponsiveContainer>
                  </div>
                ) : (
                  <p className="text-sm text-slate-400 py-16 text-center">
                    Upload a resume or complete an interview to populate your skill graph.
                  </p>
                )}
              </div>
            </div>

            <div className="grid lg:grid-cols-3 gap-6">
              <div className="glass-card p-6 lg:col-span-2 space-y-4">
                <div className="flex items-center justify-between">
                  <h2 className="font-semibold text-base">Recent Interview Activity</h2>
                  <Link href="/history" className="text-xs text-indigo-400 hover:underline flex items-center gap-1">
                    View all <ArrowRight className="w-3 h-3" />
                  </Link>
                </div>
                {data?.recent_activity?.length ? (
                  <div className="space-y-3">
                    {data.recent_activity.map((item: any) => (
                      <Link
                        key={item.id}
                        href={item.status === "completed" ? `/interview/${item.id}/feedback` : `/interview/${item.id}`}
                        className="flex items-center justify-between p-3.5 rounded-xl bg-white/5 hover:bg-white/10 transition"
                      >
                        <div>
                          <div className="font-medium text-sm">{item.job_role}</div>
                          <div className="text-xs text-slate-400">{item.category} • {item.status}</div>
                        </div>
                        <div className="text-sm font-semibold text-indigo-400">
                          {item.overall_score !== null ? `${item.overall_score}/100` : "Resume"}
                        </div>
                      </Link>
                    ))}
                  </div>
                ) : (
                  <p className="text-sm text-slate-400">No interview sessions yet.</p>
                )}
              </div>

              <div className="glass-card p-6 space-y-5">
                <div>
                  <h2 className="font-semibold text-base mb-2">Recommended Topics</h2>
                  <div className="flex flex-wrap gap-2">
                    {(data?.recommended_topics || []).map((t: string) => (
                      <span key={t} className="px-3 py-1 rounded-full text-xs bg-indigo-500/15 text-indigo-300 border border-indigo-500/30">
                        {t}
                      </span>
                    ))}
                  </div>
                </div>
                <div>
                  <h2 className="font-semibold text-base mb-2">Upcoming Practice Goals</h2>
                  <ul className="space-y-2 text-xs text-slate-300">
                    {(data?.upcoming_goals || []).map((g: string, i: number) => (
                      <li key={i} className="flex items-start gap-2">
                        <span className="w-1.5 h-1.5 rounded-full bg-emerald-400 mt-1.5 shrink-0" />
                        <span>{g}</span>
                      </li>
                    ))}
                  </ul>
                </div>
              </div>
            </div>
          </>
        )}
      </div>
    </AppShell>
  );
}

function StatCard({ icon: Icon, label, value, accent }: any) {
  return (
    <div className="glass-card p-5 flex flex-col justify-between">
      <div className="flex items-center justify-between text-slate-400 text-xs font-medium">
        <span>{label}</span>
        <Icon className={`w-4 h-4 ${accent}`} />
      </div>
      <div className="text-2xl font-bold mt-2">{value}</div>
    </div>
  );
}
