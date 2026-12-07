"use client";

import React, { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { AppShell } from "@/components/AppShell";
import { useAuth } from "@/contexts/AuthContext";
import { apiFetch } from "@/services/api";

export default function SettingsPage() {
  const { user, refreshUser, logout, notify } = useAuth();
  const router = useRouter();
  const [memory, setMemory] = useState<any>(null);
  const [prefs, setPrefs] = useState({
    voice_enabled: user?.preferences?.voice_enabled ?? true,
    avatar_enabled: user?.preferences?.avatar_enabled ?? true,
    daily_reminder_enabled: user?.preferences?.daily_reminder_enabled ?? true,
    consent_audio_recording: user?.preferences?.consent_audio_recording ?? false,
    memory_personalization_enabled: user?.preferences?.memory_personalization_enabled ?? true,
  });

  useEffect(() => {
    apiFetch("/memory").then(setMemory).catch(() => {});
  }, []);

  const handleSavePrefs = async () => {
    try {
      await apiFetch("/preferences", { method: "PUT", body: JSON.stringify(prefs) });
      await refreshUser();
      notify("Preferences saved!", "success");
    } catch (err: any) {
      notify(err.message, "error");
    }
  };

  const handleClearMemory = async () => {
    await apiFetch("/memory", { method: "DELETE" });
    setMemory(await apiFetch("/memory"));
    notify("Interview memory cleared.", "info");
  };

  const handleExport = async () => {
    const data = await apiFetch("/privacy/export");
    const blob = new Blob([JSON.stringify(data, null, 2)], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "interviewgenius_data_export.json";
    a.click();
    URL.revokeObjectURL(url);
  };

  const handleDeleteAccount = async () => {
    if (!confirm("Permanently delete your account and all interview data?")) return;
    await apiFetch("/privacy/account", { method: "DELETE" });
    logout();
    router.push("/");
  };

  return (
    <AppShell>
      <div className="max-w-2xl mx-auto space-y-6">
        <h1 className="text-2xl font-bold">Settings, Memory & Privacy</h1>

        <div className="glass-card p-6 space-y-4">
          <h2 className="font-semibold text-base">Interview & Notification Preferences</h2>
          {[
            ["voice_enabled", "Enable Voice & TTS by default"],
            ["avatar_enabled", "Show Animated AI Interviewer Avatar"],
            ["daily_reminder_enabled", "Daily practice reminders & streak alerts"],
            ["consent_audio_recording", "Consent to audio transcription processing"],
            ["memory_personalization_enabled", "Use interview memory to personalize future questions"],
          ].map(([key, label]) => (
            <label key={key} className="flex items-center justify-between text-sm">
              <span>{label}</span>
              <input
                type="checkbox"
                checked={(prefs as any)[key]}
                onChange={(e) => setPrefs((p) => ({ ...p, [key]: e.target.checked }))}
              />
            </label>
          ))}
          <button onClick={handleSavePrefs} className="px-4 py-2 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-xs font-semibold">
            Save Preferences
          </button>
        </div>

        <div className="glass-card p-6 space-y-3">
          <h2 className="font-semibold text-base">User-Controlled AI Interview Memory</h2>
          <p className="text-xs text-slate-400">
            Remembered interviews: {memory?.total_interviews_remembered ?? 0} • Saved STAR answers: {memory?.saved_answers_count ?? 0}
          </p>
          <button onClick={handleClearMemory} className="px-4 py-2 rounded-xl bg-amber-600/20 border border-amber-500/40 text-amber-300 text-xs font-semibold">
            Clear Personalization Memory
          </button>
        </div>

        <div className="glass-card p-6 space-y-3 border-rose-500/20">
          <h2 className="font-semibold text-base">Data Export & Account Deletion</h2>
          <div className="flex flex-wrap gap-3">
            <button onClick={handleExport} className="px-4 py-2 rounded-xl bg-white/10 hover:bg-white/15 text-xs font-semibold">
              Export My Data (JSON)
            </button>
            <button onClick={handleDeleteAccount} className="px-4 py-2 rounded-xl bg-rose-600/80 hover:bg-rose-600 text-xs font-semibold">
              Delete Account Permanently
            </button>
          </div>
        </div>
      </div>
    </AppShell>
  );
}
