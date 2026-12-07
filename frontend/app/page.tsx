"use client";

import React from "react";
import Link from "next/link";
import { motion } from "framer-motion";
import { ArrowRight, BarChart3, Code2, FileText, Mic, ShieldCheck, Sparkles } from "lucide-react";

const FEATURES = [
  { icon: Mic, title: "Real-Time Voice & Text", desc: "WebSocket-powered adaptive mock interviews with Whisper STT, OpenAI TTS, and live transcript." },
  { icon: FileText, title: "AI Resume & JD Analyzer", desc: "PDF/DOCX parsing, skill-gap mapping, and tailored technical & project questions." },
  { icon: Code2, title: "Isolated Coding Sandbox", desc: "Solve coding challenges in Python, JS, C++, or Java with sample/hidden tests and complexity review." },
  { icon: Sparkles, title: "STAR Answer Builder", desc: "Structure behavioral stories cleanly without fabricating experiences." },
  { icon: BarChart3, title: "Analytics & PDF Reports", desc: "Track readiness, speaking WPM, filler words, and export downloadable PDF reports." },
  { icon: ShieldCheck, title: "Privacy & User Memory", desc: "Full control over interview memory, audio consent, data export, and account deletion." },
];

export default function LandingPage() {
  return (
    <div className="min-h-screen bg-slate-950 text-slate-100">
      <header className="max-w-7xl mx-auto px-6 py-5 flex items-center justify-between border-b border-white/10">
        <div className="flex items-center gap-2.5">
          <div className="w-9 h-9 rounded-xl bg-gradient-to-br from-indigo-500 to-violet-600 flex items-center justify-center font-bold">
            IG
          </div>
          <span className="font-bold text-lg tracking-tight">InterviewGenius AI</span>
        </div>
        <div className="flex items-center gap-3">
          <Link href="/login" className="px-4 py-2 text-sm text-slate-300 hover:text-white">
            Sign In
          </Link>
          <Link
            href="/register"
            className="px-4 py-2 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-sm font-medium transition"
          >
            Get Started
          </Link>
        </div>
      </header>

      <main className="max-w-7xl mx-auto px-6 py-16 lg:py-24">
        <motion.div
          initial={{ opacity: 0, y: 16 }}
          animate={{ opacity: 1, y: 0 }}
          className="text-center max-w-3xl mx-auto space-y-6"
        >
          <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-indigo-500/10 border border-indigo-500/30 text-indigo-300 text-xs font-medium">
            <Sparkles className="w-3.5 h-3.5" />
            Next-Generation Real-Time AI Interview Prep
          </div>
          <h1 className="text-4xl sm:text-6xl font-extrabold tracking-tight bg-gradient-to-r from-white via-indigo-100 to-indigo-400 bg-clip-text text-transparent">
            Master Every Interview with Real-Time AI Coaching
          </h1>
          <p className="text-slate-400 text-lg">
            Practice adaptive voice & text mock interviews, analyze your resume against target job descriptions,
            run code in an isolated sandbox, and get structured feedback in real time.
          </p>
          <div className="flex flex-wrap items-center justify-center gap-4 pt-2">
            <Link
              href="/register"
              className="inline-flex items-center gap-2 px-6 py-3.5 rounded-xl bg-indigo-600 hover:bg-indigo-500 font-semibold transition shadow-lg shadow-indigo-600/25"
            >
              Start Free Practice <ArrowRight className="w-4 h-4" />
            </Link>
            <Link
              href="/login"
              className="inline-flex items-center gap-2 px-6 py-3.5 rounded-xl border border-white/15 hover:bg-white/5 font-semibold transition"
            >
              Sign In to Dashboard
            </Link>
          </div>
        </motion.div>

        <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-6 mt-20">
          {FEATURES.map((f) => {
            const Icon = f.icon;
            return (
              <div key={f.title} className="glass-card p-6 space-y-3 hover:border-indigo-500/40 transition">
                <div className="w-10 h-10 rounded-xl bg-indigo-500/15 text-indigo-400 flex items-center justify-center">
                  <Icon className="w-5 h-5" />
                </div>
                <h3 className="font-semibold text-lg">{f.title}</h3>
                <p className="text-sm text-slate-400 leading-relaxed">{f.desc}</p>
              </div>
            );
          })}
        </div>
      </main>
    </div>
  );
}
