"use client";

import React, { useEffect, useState } from "react";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { Briefcase } from "lucide-react";
import { AppShell } from "@/components/AppShell";
import { apiFetch } from "@/services/api";
import { useAuth } from "@/contexts/AuthContext";

export default function JobAnalyzerPage() {
  const { notify } = useAuth();
  const [title, setTitle] = useState("Software Engineer");
  const [company, setCompany] = useState("");
  const [rawText, setRawText] = useState("");
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<any>(null);

  useEffect(() => {
    apiFetch<any[]>("/job")
      .then((list) => {
        if (list.length) setResult(list[0]);
      })
      .catch(() => {});
  }, []);

  const handleAnalyze = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    try {
      const res = await apiFetch("/job/analyze", {
        method: "POST",
        body: JSON.stringify({ title, company, raw_text: rawText }),
      });
      setResult(res);
      notify("Job description analyzed & matched with your resume!", "success");
    } catch (err: any) {
      notify(err.message || "Failed to analyze job description", "error");
    } finally {
      setLoading(false);
    }
  };

  const match = result?.match_report;
  const chartData = match
    ? [
        { name: "Matched Skills", count: (match.matched_skills || []).length },
        { name: "Missing Skills", count: (match.missing_skills || []).length },
      ]
    : [];

  return (
    <AppShell>
      <div className="space-y-6">
        <div>
          <h1 className="text-2xl font-bold">Job Description Analyzer</h1>
          <p className="text-sm text-slate-400">Paste a target job description to compare requirements against your resume and build a roadmap.</p>
        </div>

        <form onSubmit={handleAnalyze} className="glass-card p-6 space-y-4">
          <div className="grid sm:grid-cols-2 gap-4">
            <input
              type="text"
              required
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              placeholder="Job Title (e.g., Backend Engineer)"
              className="rounded-xl bg-slate-950/80 border border-white/10 px-4 py-2.5 text-sm"
            />
            <input
              type="text"
              value={company}
              onChange={(e) => setCompany(e.target.value)}
              placeholder="Company (optional)"
              className="rounded-xl bg-slate-950/80 border border-white/10 px-4 py-2.5 text-sm"
            />
          </div>
          <textarea
            rows={5}
            required
            minLength={20}
            value={rawText}
            onChange={(e) => setRawText(e.target.value)}
            placeholder="Paste full job description here..."
            className="w-full rounded-xl bg-slate-950/80 border border-white/10 p-4 text-sm"
          />
          <button
            type="submit"
            disabled={loading}
            className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-sm font-semibold disabled:opacity-50"
          >
            <Briefcase className="w-4 h-4" />
            {loading ? "Analyzing..." : "Analyze & Match Resume"}
          </button>
        </form>

        {result && match && (
          <div className="grid lg:grid-cols-2 gap-6">
            <div className="glass-card p-6 space-y-4">
              <div className="flex items-center justify-between">
                <h2 className="font-semibold text-base">Skill Compatibility ({match.match_percentage}%)</h2>
              </div>
              <p className="text-sm text-slate-300">{match.compatibility_summary}</p>
              <div className="h-48">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={chartData}>
                    <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.08)" />
                    <XAxis dataKey="name" stroke="#94a3b8" fontSize={12} />
                    <YAxis stroke="#94a3b8" fontSize={12} />
                    <Tooltip contentStyle={{ backgroundColor: "#0f172a", borderColor: "#334155" }} />
                    <Bar dataKey="count" fill="#6366f1" radius={[6, 6, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
              <div>
                <h3 className="text-xs font-semibold uppercase text-slate-400 mb-2">Missing Skills</h3>
                <div className="flex flex-wrap gap-2">
                  {(match.missing_skills || []).map((s: string) => (
                    <span key={s} className="px-2.5 py-1 rounded-lg text-xs bg-rose-500/15 text-rose-300 border border-rose-500/30">
                      {s}
                    </span>
                  ))}
                </div>
              </div>
            </div>

            <div className="glass-card p-6 space-y-4">
              <h2 className="font-semibold text-base">Personalized Learning Roadmap</h2>
              <div className="space-y-3">
                {(match.personalized_learning_roadmap || []).map((item: any, idx: number) => (
                  <div key={idx} className="p-3.5 rounded-xl bg-white/5 space-y-1">
                    <div className="text-xs font-semibold text-indigo-400">{item.week}</div>
                    <div className="text-sm font-medium">{item.focus}</div>
                    <ul className="list-disc list-inside text-xs text-slate-400">
                      {(item.tasks || []).map((t: string, ti: number) => (
                        <li key={ti}>{t}</li>
                      ))}
                    </ul>
                  </div>
                ))}
              </div>
            </div>
          </div>
        )}
      </div>
    </AppShell>
  );
}
