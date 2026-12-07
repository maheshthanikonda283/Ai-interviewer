"use client";

import React, { useState } from "react";
import Link from "next/link";
import { apiFetch } from "@/services/api";
import { useAuth } from "@/contexts/AuthContext";

export default function ForgotPasswordPage() {
  const { notify } = useAuth();
  const [email, setEmail] = useState("");
  const [token, setToken] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [step, setStep] = useState<"request" | "reset">("request");

  const handleRequest = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      const res = await apiFetch("/auth/forgot-password", {
        method: "POST",
        body: JSON.stringify({ email }),
      });
      if (res.dev_reset_token) {
        setToken(res.dev_reset_token);
      }
      setStep("reset");
      notify("Reset token generated. Enter your new password.", "success");
    } catch (err: any) {
      notify(err.message, "error");
    }
  };

  const handleReset = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await apiFetch("/auth/reset-password", {
        method: "POST",
        body: JSON.stringify({ token, new_password: newPassword }),
      });
      notify("Password reset! You can now sign in.", "success");
    } catch (err: any) {
      notify(err.message, "error");
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center px-4 bg-slate-950">
      <div className="glass-card w-full max-w-md p-8 space-y-6">
        <h1 className="text-2xl font-bold text-center">Reset Password</h1>
        {step === "request" ? (
          <form onSubmit={handleRequest} className="space-y-4">
            <input
              type="email"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="Account email"
              className="w-full rounded-xl bg-slate-950/80 border border-white/10 px-4 py-2.5 text-sm"
            />
            <button className="w-full rounded-xl bg-indigo-600 hover:bg-indigo-500 py-2.5 text-sm font-semibold">
              Request Reset Token
            </button>
          </form>
        ) : (
          <form onSubmit={handleReset} className="space-y-4">
            <input
              type="text"
              required
              value={token}
              onChange={(e) => setToken(e.target.value)}
              placeholder="Reset token"
              className="w-full rounded-xl bg-slate-950/80 border border-white/10 px-4 py-2.5 text-sm"
            />
            <input
              type="password"
              required
              minLength={6}
              value={newPassword}
              onChange={(e) => setNewPassword(e.target.value)}
              placeholder="New password"
              className="w-full rounded-xl bg-slate-950/80 border border-white/10 px-4 py-2.5 text-sm"
            />
            <button className="w-full rounded-xl bg-indigo-600 hover:bg-indigo-500 py-2.5 text-sm font-semibold">
              Update Password
            </button>
          </form>
        )}
        <div className="text-center">
          <Link href="/login" className="text-xs text-indigo-400 hover:underline">
            Back to Sign In
          </Link>
        </div>
      </div>
    </div>
  );
}
