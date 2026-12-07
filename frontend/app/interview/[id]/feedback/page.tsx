"use client";

import React, { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import { Download } from "lucide-react";
import { AppShell } from "@/components/AppShell";
import { apiFetch } from "@/services/api";
import { useAuth } from "@/contexts/AuthContext";

export default function InterviewFeedbackPage() {
  const params = useParams();
  const { notify } = useAuth();
  const interviewId = Number(params.id);
  const [data, setData] = useState<any>(null);

  useEffect(() => {
    apiFetch(`/interview/${interviewId}`)
      .then(setData)
      .catch((err) => notify(err.message, "error"));
  }, [interviewId]);

  const handleDownloadPdf = async () => {
    try {
      const blob = await apiFetch<Blob>(`/analytics/report?interview_id=${interviewId}&format=pdf`);
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `interview_report_${interviewId}.pdf`;
      a.click();
      URL.revokeObjectURL(url);
    } catch (err: any) {
      notify(err.message || "Failed to download PDF", "error");
    }
  };

  return (
    <AppShell>
      <div className="space-y-6">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div>
            <h1 className="text-2xl font-bold">Interview Feedback Report</h1>
            <p className="text-sm text-slate-400">
              {data?.job_role} • {data?.category} • {data?.language}
            </p>
          </div>
          <button
            onClick={handleDownloadPdf}
            className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-sm font-semibold"
          >
            <Download className="w-4 h-4" /> Download PDF Report
          </button>
        </div>

        {data && (
          <>
            <div className="grid sm:grid-cols-3 gap-4">
              <div className="glass-card p-5">
                <div className="text-xs text-slate-400">Overall Score</div>
                <div className="text-3xl font-bold text-indigo-400 mt-1">{data.overall_score ?? 0}/100</div>
              </div>
              <div className="glass-card p-5">
                <div className="text-xs text-slate-400">Technical Score</div>
                <div className="text-3xl font-bold text-emerald-400 mt-1">{data.technical_score ?? 0}/100</div>
              </div>
              <div className="glass-card p-5">
                <div className="text-xs text-slate-400">Communication Score</div>
                <div className="text-3xl font-bold text-cyan-400 mt-1">{data.communication_score ?? 0}/100</div>
              </div>
            </div>

            <div className="space-y-4">
              {(data.questions || []).map((q: any) => (
                <div key={q.id} className="glass-card p-6 space-y-3">
                  <div className="flex items-center justify-between">
                    <span className="text-xs font-semibold text-indigo-400 uppercase">
                      Q{q.order_index} • {q.topic}
                    </span>
                    {q.evaluation && (
                      <span className="px-2.5 py-0.5 rounded-full bg-indigo-500/20 text-indigo-300 text-xs font-bold">
                        {q.evaluation.score}/100
                      </span>
                    )}
                  </div>
                  <p className="font-medium">{q.question_text}</p>
                  {q.answer && (
                    <div className="p-3 rounded-xl bg-white/5 text-sm text-slate-300">
                      <span className="text-xs font-semibold text-slate-400 block mb-1">Your Answer:</span>
                      {q.answer.answer_text}
                    </div>
                  )}
                  {q.evaluation?.improved_sample_answer && (
                    <div className="p-3 rounded-xl bg-emerald-500/10 border border-emerald-500/20 text-sm text-emerald-100">
                      <span className="text-xs font-semibold text-emerald-400 block mb-1">Suggested Sample Answer:</span>
                      {q.evaluation.improved_sample_answer}
                    </div>
                  )}
                </div>
              ))}
            </div>
          </>
        )}
      </div>
    </AppShell>
  );
}
