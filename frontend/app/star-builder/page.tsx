"use client";

import React, { useEffect, useState } from "react";
import { Sparkles, Trash2 } from "lucide-react";
import { AppShell } from "@/components/AppShell";
import { apiFetch } from "@/services/api";
import { useAuth } from "@/contexts/AuthContext";

export default function StarBuilderPage() {
  const { notify } = useAuth();
  const [questionPrompt, setQuestionPrompt] = useState("Tell me about a time you solved a difficult technical challenge.");
  const [incompleteAnswer, setIncompleteAnswer] = useState("");
  const [saveAnswer, setSaveAnswer] = useState(true);
  const [result, setResult] = useState<any>(null);
  const [savedList, setSavedList] = useState<any[]>([]);
  const [busy, setBusy] = useState(false);

  const loadSaved = () => {
    apiFetch<any[]>("/saved-answers").then(setSavedList).catch(() => {});
  };

  useEffect(() => {
    loadSaved();
  }, []);

  const handleBuild = async (e: React.FormEvent) => {
    e.preventDefault();
    setBusy(true);
    try {
      const res = await apiFetch("/star-builder", {
        method: "POST",
        body: JSON.stringify({
          question_prompt: questionPrompt,
          incomplete_answer: incompleteAnswer,
          save_answer: saveAnswer,
        }),
      });
      setResult(res);
      if (saveAnswer) loadSaved();
      notify("STAR answer structured!", "success");
    } catch (err: any) {
      notify(err.message, "error");
    } finally {
      setBusy(false);
    }
  };

  const handleDelete = async (id: number) => {
    await apiFetch(`/saved-answers/${id}`, { method: "DELETE" });
    loadSaved();
  };

  return (
    <AppShell>
      <div className="space-y-6">
        <div>
          <h1 className="text-2xl font-bold">AI STAR Answer Builder</h1>
          <p className="text-sm text-slate-400">Structure behavioral responses into Situation, Task, Action, and Result without fabricating experiences.</p>
        </div>

        <form onSubmit={handleBuild} className="glass-card p-6 space-y-4">
          <input
            type="text"
            required
            value={questionPrompt}
            onChange={(e) => setQuestionPrompt(e.target.value)}
            className="w-full rounded-xl bg-slate-950/80 border border-white/10 px-4 py-2.5 text-sm"
          />
          <textarea
            rows={4}
            required
            minLength={10}
            value={incompleteAnswer}
            onChange={(e) => setIncompleteAnswer(e.target.value)}
            placeholder="Write your rough draft or bullet points..."
            className="w-full rounded-xl bg-slate-950/80 border border-white/10 p-4 text-sm"
          />
          <div className="flex items-center justify-between">
            <label className="flex items-center gap-2 text-xs text-slate-300">
              <input type="checkbox" checked={saveAnswer} onChange={(e) => setSaveAnswer(e.target.checked)} />
              Save improved answer to my library
            </label>
            <button disabled={busy} className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-sm font-semibold">
              <Sparkles className="w-4 h-4" /> {busy ? "Structuring..." : "Build STAR Answer"}
            </button>
          </div>
        </form>

        {result && (
          <div className="glass-card p-6 space-y-4">
            <h2 className="font-semibold text-base">STAR Breakdown</h2>
            <div className="grid sm:grid-cols-2 gap-3 text-sm">
              <div className="p-3 rounded-xl bg-white/5"><b>Situation:</b> {result.situation}</div>
              <div className="p-3 rounded-xl bg-white/5"><b>Task:</b> {result.task}</div>
              <div className="p-3 rounded-xl bg-white/5"><b>Action:</b> {result.action}</div>
              <div className="p-3 rounded-xl bg-white/5"><b>Result:</b> {result.result}</div>
            </div>
            <div className="p-4 rounded-xl bg-indigo-500/10 border border-indigo-500/20 text-sm whitespace-pre-line">
              {result.structured_answer}
            </div>
          </div>
        )}

        {savedList.length > 0 && (
          <div className="glass-card p-6 space-y-3">
            <h2 className="font-semibold text-base">Saved STAR Answers</h2>
            {savedList.map((sa) => (
              <div key={sa.id} className="p-4 rounded-xl bg-white/5 flex justify-between gap-4">
                <div className="space-y-1">
                  <div className="text-xs font-semibold text-indigo-400">{sa.question_prompt}</div>
                  <div className="text-sm text-slate-300 whitespace-pre-line">{sa.improved_answer}</div>
                </div>
                <button onClick={() => handleDelete(sa.id)} className="text-rose-400 hover:text-rose-300 self-start">
                  <Trash2 className="w-4 h-4" />
                </button>
              </div>
            ))}
          </div>
        )}
      </div>
    </AppShell>
  );
}
