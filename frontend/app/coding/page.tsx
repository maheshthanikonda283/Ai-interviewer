"use client";

import React, { useState } from "react";
import { Code2, Play, Sparkles } from "lucide-react";
import { AppShell } from "@/components/AppShell";
import { apiFetch } from "@/services/api";
import { useAuth } from "@/contexts/AuthContext";

export default function CodingInterviewPage() {
  const { notify } = useAuth();
  const [language, setLanguage] = useState("python");
  const [difficulty, setDifficulty] = useState("medium");
  const [topic, setTopic] = useState("Arrays & Hashing");
  const [problem, setProblem] = useState<any>(null);
  const [code, setCode] = useState("");
  const [execResult, setExecResult] = useState<any>(null);
  const [review, setReview] = useState<any>(null);
  const [busy, setBusy] = useState(false);

  const handleGenerate = async () => {
    setBusy(true);
    setExecResult(null);
    setReview(null);
    try {
      const res = await apiFetch("/coding/generate", {
        method: "POST",
        body: JSON.stringify({ difficulty, topic, language }),
      });
      setProblem(res);
      setCode(res.starter_code || "");
    } catch (err: any) {
      notify(err.message, "error");
    } finally {
      setBusy(false);
    }
  };

  const handleRun = async () => {
    if (!problem) return;
    setBusy(true);
    try {
      const allTests = [
        ...(problem.sample_test_cases || []).map((t: any) => ({ ...t, is_hidden: false })),
        ...(problem.hidden_test_cases || []).map((t: any) => ({ ...t, is_hidden: true })),
      ];
      const res = await apiFetch("/coding/execute", {
        method: "POST",
        body: JSON.stringify({ language, source_code: code, test_cases: allTests }),
      });
      setExecResult(res);
    } catch (err: any) {
      notify(err.message, "error");
    } finally {
      setBusy(false);
    }
  };

  const handleReview = async () => {
    if (!problem) return;
    setBusy(true);
    try {
      const res = await apiFetch("/coding/evaluate", {
        method: "POST",
        body: JSON.stringify({
          problem_title: problem.title,
          problem_description: problem.description,
          language,
          source_code: code,
          passed_tests: execResult?.passed_tests || 0,
          total_tests: execResult?.total_tests || 0,
          execution_time_ms: execResult?.execution_time_ms || 0,
        }),
      });
      setReview(res);
      notify("AI Code Review complete!", "success");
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
            <h1 className="text-2xl font-bold">AI Coding Interview Sandbox</h1>
            <p className="text-sm text-slate-400">Practice algorithmic problems in an isolated sandbox with AI complexity & quality review.</p>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <select value={language} onChange={(e) => setLanguage(e.target.value)} className="rounded-xl bg-slate-900 border border-white/10 px-3 py-2 text-xs">
              <option value="python">Python</option>
              <option value="javascript">JavaScript</option>
              <option value="cpp">C++</option>
              <option value="java">Java</option>
            </select>
            <select value={difficulty} onChange={(e) => setDifficulty(e.target.value)} className="rounded-xl bg-slate-900 border border-white/10 px-3 py-2 text-xs">
              <option value="easy">Easy</option>
              <option value="medium">Medium</option>
              <option value="hard">Hard</option>
            </select>
            <input value={topic} onChange={(e) => setTopic(e.target.value)} className="rounded-xl bg-slate-900 border border-white/10 px-3 py-2 text-xs w-40" />
            <button onClick={handleGenerate} disabled={busy} className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-xs font-semibold">
              <Code2 className="w-3.5 h-3.5" /> Generate Problem
            </button>
          </div>
        </div>

        {problem ? (
          <div className="grid lg:grid-cols-2 gap-6">
            <div className="glass-card p-6 space-y-4">
              <div className="flex items-center justify-between">
                <h2 className="font-bold text-lg">{problem.title}</h2>
                <span className="px-2.5 py-0.5 rounded-full text-xs bg-indigo-500/20 text-indigo-300 capitalize">{problem.difficulty}</span>
              </div>
              <p className="text-sm text-slate-300 leading-relaxed">{problem.description}</p>
              <div>
                <h3 className="text-xs font-semibold uppercase text-slate-400 mb-1">Sample Test Cases</h3>
                <div className="space-y-2">
                  {(problem.sample_test_cases || []).map((tc: any, i: number) => (
                    <div key={i} className="p-3 rounded-xl bg-white/5 text-xs font-mono">
                      <div>Input: {JSON.stringify(tc.input)}</div>
                      <div>Expected: {JSON.stringify(tc.expected_output)}</div>
                    </div>
                  ))}
                </div>
              </div>
              {review && (
                <div className="p-4 rounded-xl bg-indigo-500/10 border border-indigo-500/30 space-y-2 text-xs">
                  <div className="font-bold text-sm text-indigo-300">AI Code Review (Score: {review.score}/100)</div>
                  <div>Time: {review.time_complexity} | Space: {review.space_complexity}</div>
                  <p className="text-slate-300">{review.optimized_suggestion}</p>
                </div>
              )}
            </div>

            <div className="glass-card p-6 space-y-4">
              <textarea
                rows={14}
                value={code}
                onChange={(e) => setCode(e.target.value)}
                spellCheck={false}
                className="w-full rounded-xl bg-slate-950 border border-white/10 p-4 font-mono text-xs text-emerald-300 focus:outline-none focus:border-indigo-500"
              />
              <div className="flex justify-end gap-3">
                <button onClick={handleRun} disabled={busy} className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl bg-emerald-600 hover:bg-emerald-500 text-xs font-semibold">
                  <Play className="w-3.5 h-3.5" /> Run Tests
                </button>
                <button onClick={handleReview} disabled={busy} className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-xs font-semibold">
                  <Sparkles className="w-3.5 h-3.5" /> AI Code Review
                </button>
              </div>
              {execResult && (
                <div className="p-4 rounded-xl bg-white/5 space-y-2 text-xs">
                  <div className="font-semibold">
                    Status: {execResult.status} • Passed {execResult.passed_tests}/{execResult.total_tests} ({execResult.execution_time_ms} ms)
                  </div>
                  {execResult.error && <div className="text-rose-400 font-mono">{execResult.error}</div>}
                  {(execResult.results || []).map((r: any) => (
                    <div key={r.test_case} className={`p-2 rounded-lg ${r.passed ? "bg-emerald-500/10 text-emerald-300" : "bg-rose-500/10 text-rose-300"}`}>
                      Test #{r.test_case} {r.is_hidden ? "(Hidden)" : ""}: {r.passed ? "PASSED" : `FAILED (${r.stderr || r.actual_output})`}
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        ) : (
          <div className="glass-card p-12 text-center text-slate-400 text-sm">
            Click &ldquo;Generate Problem&rdquo; to start a coding interview challenge.
          </div>
        )}
      </div>
    </AppShell>
  );
}
