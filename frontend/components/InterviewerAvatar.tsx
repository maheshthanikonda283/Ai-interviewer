"use client";

import React from "react";
import { motion } from "framer-motion";

interface Props {
  state: "idle" | "speaking" | "listening" | "evaluating";
  audioLevel?: number; // 0 to 1 from real mic AnalyserNode
}

export function InterviewerAvatar({ state, audioLevel = 0 }: Props) {
  const bars = 12;
  const ringColor =
    state === "speaking"
      ? "from-indigo-500 to-cyan-400"
      : state === "listening"
      ? "from-emerald-500 to-teal-400"
      : state === "evaluating"
      ? "from-amber-500 to-orange-400"
      : "from-slate-600 to-slate-500";

  return (
    <div className="flex flex-col items-center gap-3 p-4 rounded-2xl border border-white/10 bg-slate-950/60">
      <div className="relative flex items-center justify-center w-24 h-24">
        <motion.div
          animate={{
            scale: state === "speaking" ? [1, 1.08, 1] : state === "listening" ? 1 + audioLevel * 0.2 : 1,
          }}
          transition={{ repeat: state === "speaking" ? Infinity : 0, duration: 1.4 }}
          className={`w-20 h-20 rounded-full bg-gradient-to-br ${ringColor} p-1 shadow-lg`}
        >
          <div className="w-full h-full rounded-full bg-slate-900 flex flex-col items-center justify-center">
            <div className="flex gap-2.5 mb-1.5">
              <span className="w-2 h-2 rounded-full bg-indigo-300" />
              <span className="w-2 h-2 rounded-full bg-indigo-300" />
            </div>
            {/* Animated mouth / lip indicator */}
            <motion.div
              animate={{
                height: state === "speaking" ? [3, 9, 4, 8, 3] : 3,
                width: state === "speaking" ? [14, 18, 12, 16, 14] : 14,
              }}
              transition={{ repeat: state === "speaking" ? Infinity : 0, duration: 0.55 }}
              className="rounded-full bg-indigo-400"
            />
          </div>
        </motion.div>
      </div>

      {/* Real-time Audio Waveform Bars */}
      <div className="flex items-center justify-center gap-1 h-7">
        {Array.from({ length: bars }).map((_, idx) => {
          const factor = Math.sin((idx + 1) * 0.8) * 0.5 + 0.5;
          const h =
            state === "listening"
              ? Math.max(4, Math.min(26, 4 + audioLevel * 28 * (0.5 + factor)))
              : state === "speaking"
              ? 6 + factor * 16
              : 4;
          return (
            <motion.div
              key={idx}
              animate={{ height: h }}
              transition={{ duration: 0.12 }}
              className={`w-1 rounded-full ${
                state === "listening"
                  ? "bg-emerald-400"
                  : state === "speaking"
                  ? "bg-indigo-400"
                  : "bg-slate-600"
              }`}
            />
          );
        })}
      </div>

      <span className="text-xs font-medium uppercase tracking-wider text-slate-400">
        {state === "speaking"
          ? "AI Interviewer Speaking"
          : state === "listening"
          ? "Listening to Microphone"
          : state === "evaluating"
          ? "Evaluating Answer..."
          : "Ready"}
      </span>
    </div>
  );
}
