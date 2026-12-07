"use client";

import React, { useEffect, useState } from "react";
import { FileUp, Sparkles } from "lucide-react";
import { AppShell } from "@/components/AppShell";
import { apiFetch } from "@/services/api";
import { useAuth } from "@/contexts/AuthContext";

export default function ResumeAnalyzerPage() {
  const { notify } = useAuth();
  const [resumes, setResumes] = useState<any[]>([]);
  const [selected, setSelected] = useState<any>(null);
  const [uploading, setUploading] = useState(false);

  const loadResumes = () => {
    apiFetch<any[]>("/resume")
      .then((list) => {
        setResumes(list);
        if (list.length && !selected) setSelected(list[0]);
      })
      .catch(() => {});
  };

  useEffect(() => {
    loadResumes();
  }, []);

  const handleUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setUploading(true);
    try {
      const form = new FormData();
      form.append("file", file);
      const res = await apiFetch("/resume/upload", { method: "POST", body: form });
      notify("Resume analyzed successfully!", "success");
      setSelected(res);
      loadResumes();
    } catch (err: any) {
      notify(err.message || "Upload failed", "error");
    } finally {
      setUploading(false);
    }
  };

  const report = selected?.analysis_report;
  const extracted = selected?.extracted_data;

  return (
    <AppShell>
      <div className="space-y-6">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div>
            <h1 className="text-2xl font-bold">AI Resume Analyzer</h1>
            <p className="text-sm text-slate-400">Upload PDF or DOCX to extract skills, check ATS formatting, and generate tailored questions.</p>
          </div>
          <label className="cursor-pointer inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-sm font-semibold">
            <FileUp className="w-4 h-4" />
            {uploading ? "Analyzing..." : "Upload Resume (PDF/DOCX)"}
            <input type="file" accept=".pdf,.docx,.txt" className="hidden" onChange={handleUpload} disabled={uploading} />
          </label>
        </div>

        {resumes.length > 0 && (
          <div className="flex gap-2 overflow-x-auto pb-1">
            {resumes.map((r) => (
              <button
                key={r.id}
                onClick={() => setSelected(r)}
                className={`px-3 py-1.5 rounded-xl text-xs font-medium border transition ${
                  selected?.id === r.id
                    ? "bg-indigo-600/20 border-indigo-500 text-indigo-300"
                    : "border-white/10 text-slate-400 hover:bg-white/5"
                }`}
              >
                {r.filename}
              </button>
            ))}
          </div>
        )}

        {selected && report ? (
          <div className="grid lg:grid-cols-2 gap-6">
            <div className="glass-card p-6 space-y-4">
              <h2 className="font-semibold text-base flex items-center gap-2">
                <Sparkles className="w-4 h-4 text-indigo-400" /> Extracted Profile & Skills
              </h2>
              <div className="flex flex-wrap gap-2">
                {(extracted?.technical_skills || []).map((s: string) => (
                  <span key={s} className="px-2.5 py-1 rounded-lg text-xs bg-emerald-500/15 text-emerald-300 border border-emerald-500/30">
                    {s}
                  </span>
                ))}
              </div>
              <div>
                <h3 className="text-xs font-semibold uppercase text-slate-400 mb-1">Structure Review</h3>
                <p className="text-sm text-slate-300">{report.structure_review}</p>
              </div>
              <div>
                <h3 className="text-xs font-semibold uppercase text-slate-400 mb-1">ATS Formatting Observations</h3>
                <ul className="list-disc list-inside text-sm text-slate-300 space-y-1">
                  {(report.ats_formatting_issues || []).map((item: string, i: number) => (
                    <li key={i}>{item}</li>
                  ))}
                </ul>
              </div>
              <div>
                <h3 className="text-xs font-semibold uppercase text-slate-400 mb-1">Missing / Recommended Skills</h3>
                <div className="flex flex-wrap gap-2">
                  {(report.missing_skills || []).map((s: string) => (
                    <span key={s} className="px-2.5 py-1 rounded-lg text-xs bg-amber-500/15 text-amber-300 border border-amber-500/30">
                      {s}
                    </span>
                  ))}
                </div>
              </div>
              {report.disclaimer && (
                <p className="text-xs text-slate-400 italic border-t border-white/10 pt-3">{report.disclaimer}</p>
              )}
            </div>

            <div className="glass-card p-6 space-y-4">
              <h2 className="font-semibold text-base">AI-Generated Resume & Project Questions</h2>
              <div className="space-y-3">
                {(report.resume_specific_questions || []).map((q: string, i: number) => (
                  <div key={i} className="p-3 rounded-xl bg-white/5 text-sm text-slate-200">{q}</div>
                ))}
                {(report.project_technical_questions || []).map((q: string, i: number) => (
                  <div key={i} className="p-3 rounded-xl bg-indigo-500/10 border border-indigo-500/20 text-sm text-indigo-100">{q}</div>
                ))}
              </div>
              <div>
                <h3 className="text-xs font-semibold uppercase text-slate-400 mb-1">Improvement Suggestions</h3>
                <ul className="list-disc list-inside text-sm text-slate-300 space-y-1">
                  {(report.improvement_suggestions || []).map((s: string, i: number) => (
                    <li key={i}>{s}</li>
                  ))}
                </ul>
              </div>
            </div>
          </div>
        ) : (
          <div className="glass-card p-12 text-center text-slate-400 text-sm">
            Upload a resume above to inspect extracted skills, formatting feedback, and practice questions.
          </div>
        )}
      </div>
    </AppShell>
  );
}
