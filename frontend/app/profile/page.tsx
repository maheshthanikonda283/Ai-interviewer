"use client";

import React, { useState } from "react";
import { AppShell } from "@/components/AppShell";
import { useAuth } from "@/contexts/AuthContext";
import { API_BASE, apiFetch } from "@/services/api";

export default function ProfilePage() {
  const { user, refreshUser, notify } = useAuth();
  const [fullName, setFullName] = useState(user?.full_name || "");
  const [education, setEducation] = useState(user?.profile?.education || "");
  const [experienceLevel, setExperienceLevel] = useState(user?.profile?.experience_level || "Fresher");
  const [preferredRole, setPreferredRole] = useState(user?.profile?.preferred_job_role || "");
  const [preferredLanguage, setPreferredLanguage] = useState(user?.profile?.preferred_language || "English");
  const [skillsText, setSkillsText] = useState((user?.profile?.technical_skills || []).join(", "));
  const [companiesText, setCompaniesText] = useState((user?.profile?.target_companies || []).join(", "));
  const [saving, setSaving] = useState(false);

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    try {
      await apiFetch("/profile", {
        method: "PUT",
        body: JSON.stringify({
          full_name: fullName,
          education,
          experience_level: experienceLevel,
          preferred_job_role: preferredRole,
          preferred_language: preferredLanguage,
          technical_skills: skillsText.split(",").map((s) => s.trim()).filter(Boolean),
          target_companies: companiesText.split(",").map((s) => s.trim()).filter(Boolean),
        }),
      });
      await refreshUser();
      notify("Profile updated!", "success");
    } catch (err: any) {
      notify(err.message, "error");
    } finally {
      setSaving(false);
    }
  };

  const handleAvatar = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    const form = new FormData();
    form.append("file", file);
    try {
      await apiFetch("/profile/avatar", { method: "POST", body: form });
      await refreshUser();
      notify("Profile photo updated!", "success");
    } catch (err: any) {
      notify(err.message, "error");
    }
  };

  return (
    <AppShell>
      <div className="max-w-2xl mx-auto space-y-6">
        <h1 className="text-2xl font-bold">Profile Management</h1>

        <div className="glass-card p-6 flex items-center gap-4">
          {user?.profile?.avatar_url ? (
            <img src={`${API_BASE}${user.profile.avatar_url}`} alt="Avatar" className="w-16 h-16 rounded-full object-cover border border-white/20" />
          ) : (
            <div className="w-16 h-16 rounded-full bg-indigo-600 flex items-center justify-center text-xl font-bold">
              {user?.full_name?.[0] || "U"}
            </div>
          )}
          <div>
            <div className="font-semibold">{user?.full_name}</div>
            <div className="text-xs text-slate-400 mb-2">{user?.email}</div>
            <label className="cursor-pointer text-xs px-3 py-1.5 rounded-lg bg-white/10 hover:bg-white/15">
              Upload Photo
              <input type="file" accept="image/*" className="hidden" onChange={handleAvatar} />
            </label>
          </div>
        </div>

        <form onSubmit={handleSave} className="glass-card p-6 space-y-4">
          <div className="grid sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs text-slate-400 mb-1">Full Name</label>
              <input value={fullName} onChange={(e) => setFullName(e.target.value)} className="w-full rounded-xl bg-slate-950/80 border border-white/10 px-3 py-2 text-sm" />
            </div>
            <div>
              <label className="block text-xs text-slate-400 mb-1">Education</label>
              <input value={education} onChange={(e) => setEducation(e.target.value)} placeholder="B.Tech CS" className="w-full rounded-xl bg-slate-950/80 border border-white/10 px-3 py-2 text-sm" />
            </div>
          </div>

          <div className="grid sm:grid-cols-3 gap-4">
            <div>
              <label className="block text-xs text-slate-400 mb-1">Experience Level</label>
              <input value={experienceLevel} onChange={(e) => setExperienceLevel(e.target.value)} className="w-full rounded-xl bg-slate-950/80 border border-white/10 px-3 py-2 text-sm" />
            </div>
            <div>
              <label className="block text-xs text-slate-400 mb-1">Preferred Job Role</label>
              <input value={preferredRole} onChange={(e) => setPreferredRole(e.target.value)} className="w-full rounded-xl bg-slate-950/80 border border-white/10 px-3 py-2 text-sm" />
            </div>
            <div>
              <label className="block text-xs text-slate-400 mb-1">Language</label>
              <select value={preferredLanguage} onChange={(e) => setPreferredLanguage(e.target.value)} className="w-full rounded-xl bg-slate-950/80 border border-white/10 px-3 py-2 text-sm">
                <option>English</option>
                <option>Hindi</option>
                <option>Telugu</option>
                <option>Spanish</option>
              </select>
            </div>
          </div>

          <div>
            <label className="block text-xs text-slate-400 mb-1">Technical Skills (comma-separated)</label>
            <input value={skillsText} onChange={(e) => setSkillsText(e.target.value)} placeholder="Python, FastAPI, React, PostgreSQL" className="w-full rounded-xl bg-slate-950/80 border border-white/10 px-3 py-2 text-sm" />
          </div>

          <div>
            <label className="block text-xs text-slate-400 mb-1">Target Companies (comma-separated)</label>
            <input value={companiesText} onChange={(e) => setCompaniesText(e.target.value)} placeholder="Google, Microsoft, Stripe" className="w-full rounded-xl bg-slate-950/80 border border-white/10 px-3 py-2 text-sm" />
          </div>

          <button disabled={saving} className="px-5 py-2.5 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-sm font-semibold">
            {saving ? "Saving..." : "Save Profile"}
          </button>
        </form>
      </div>
    </AppShell>
  );
}
