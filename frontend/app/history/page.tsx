"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { AppShell } from "@/components/AppShell";
import { apiFetch } from "@/services/api";

export default function HistoryPage() {
  const [items, setItems] = useState<any[]>([]);

  useEffect(() => {
    apiFetch<any[]>("/interview/history").then(setItems).catch(() => {});
  }, []);

  return (
    <AppShell>
      <div className="space-y-6">
        <div className="flex items-center justify-between">
          <div>
            <h1 className="text-2xl font-bold">Interview History</h1>
            <p className="text-sm text-slate-400">Review past sessions, scores, and downloadable PDF feedback reports.</p>
          </div>
          <Link href="/interview/setup" className="px-4 py-2 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-sm font-semibold">
            New Interview
          </Link>
        </div>

        <div className="glass-card divide-y divide-white/10">
          {items.length ? (
            items.map((iv) => (
              <div key={iv.id} className="p-4 flex flex-wrap items-center justify-between gap-4">
                <div>
                  <div className="font-semibold text-sm">{iv.job_role} — {iv.category}</div>
                  <div className="text-xs text-slate-400">
                    {iv.mode.toUpperCase()} • {iv.language} • {iv.question_count} questions • {new Date(iv.created_at).toLocaleDateString()}
                  </div>
                </div>
                <div className="flex items-center gap-3">
                  <span className="text-sm font-bold text-indigo-400">
                    {iv.overall_score !== null ? `${iv.overall_score}/100` : iv.status}
                  </span>
                  <Link
                    href={iv.status === "completed" ? `/interview/${iv.id}/feedback` : `/interview/${iv.id}`}
                    className="px-3 py-1.5 rounded-xl bg-white/5 hover:bg-white/10 text-xs font-medium"
                  >
                    {iv.status === "completed" ? "View Report" : "Resume"}
                  </Link>
                </div>
              </div>
            ))
          ) : (
            <div className="p-10 text-center text-sm text-slate-400">No interviews yet.</div>
          )}
        </div>
      </div>
    </AppShell>
  );
}
