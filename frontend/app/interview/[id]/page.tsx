"use client";

import React, { useEffect, useRef, useState } from "react";
import { useParams, useRouter } from "next/navigation";
import { Mic, MicOff, Pause, Play, Send, Sparkles, Square, Volume2 } from "lucide-react";
import { AppShell } from "@/components/AppShell";
import { InterviewerAvatar } from "@/components/InterviewerAvatar";
import { apiFetch, getWebSocketUrl } from "@/services/api";
import { useAuth } from "@/contexts/AuthContext";
import type { EvaluationData, InterviewQuestion, VoiceMetrics } from "@/types";

export default function LiveInterviewPage() {
  const params = useParams();
  const router = useRouter();
  const { notify } = useAuth();
  const interviewId = Number(params.id);

  const [interview, setInterview] = useState<any>(null);
  const [question, setQuestion] = useState<InterviewQuestion | null>(null);
  const [answerText, setAnswerText] = useState("");
  const [evaluation, setEvaluation] = useState<EvaluationData | null>(null);
  const [voiceMetrics, setVoiceMetrics] = useState<VoiceMetrics | null>(null);
  const [copilotHints, setCopilotHints] = useState<any>(null);
  const [avatarState, setAvatarState] = useState<"idle" | "speaking" | "listening" | "evaluating">("idle");
  const [isRecording, setIsRecording] = useState(false);
  const [isPaused, setIsPaused] = useState(false);
  const [elapsedSec, setElapsedSec] = useState(0);
  const [questionStartTime, setQuestionStartTime] = useState<number>(Date.now());
  const [audioLevel, setAudioLevel] = useState(0);
  const [wsStatus, setWsStatus] = useState<"connecting" | "connected" | "disconnected">("connecting");

  const wsRef = useRef<WebSocket | null>(null);
  const recognitionRef = useRef<any>(null);
  const audioCtxRef = useRef<AudioContext | null>(null);
  const analyserRef = useRef<AnalyserNode | null>(null);
  const animFrameRef = useRef<number | null>(null);
  const mediaStreamRef = useRef<MediaStream | null>(null);

  // Speak question using OpenAI TTS or browser speechSynthesis fallback
  const speakQuestion = async (text: string, lang: string) => {
    setAvatarState("speaking");
    try {
      const form = new FormData();
      form.append("text", text);
      const blob = await apiFetch<Blob>("/voice/tts", { method: "POST", body: form });
      const url = URL.createObjectURL(blob);
      const audio = new Audio(url);
      audio.onended = () => setAvatarState("idle");
      await audio.play();
      return;
    } catch {
      // Fallback to browser Web Speech Synthesis
      if (typeof window !== "undefined" && "speechSynthesis" in window) {
        window.speechSynthesis.cancel();
        const utter = new SpeechSynthesisUtterance(text);
        const langMap: Record<string, string> = {
          English: "en-US",
          Hindi: "hi-IN",
          Telugu: "te-IN",
          Spanish: "es-ES",
        };
        utter.lang = langMap[lang] || "en-US";
        utter.onend = () => setAvatarState("idle");
        window.speechSynthesis.speak(utter);
      } else {
        setAvatarState("idle");
      }
    }
  };

  useEffect(() => {
    apiFetch(`/interview/${interviewId}`)
      .then((iv) => {
        setInterview(iv);
        if (iv.status === "completed") {
          router.push(`/interview/${interviewId}/feedback`);
        }
      })
      .catch((err) => notify(err.message, "error"));
  }, [interviewId]);

  // Timer
  useEffect(() => {
    const timer = setInterval(() => {
      if (!isPaused) setElapsedSec((s) => s + 1);
    }, 1000);
    return () => clearInterval(timer);
  }, [isPaused]);

  // WebSocket connection
  useEffect(() => {
    const ws = new WebSocket(getWebSocketUrl(interviewId));
    wsRef.current = ws;

    ws.onopen = () => {
      setWsStatus("connected");
      ws.send(JSON.stringify({ type: "start" }));
    };

    ws.onmessage = (event) => {
      const msg = JSON.parse(event.data);
      if (msg.type === "question") {
        setQuestion(msg.question);
        setEvaluation(null);
        setVoiceMetrics(null);
        setCopilotHints(null);
        setAnswerText("");
        setQuestionStartTime(Date.now());
        if (interview?.mode === "voice" || msg.question?.question_text) {
          speakQuestion(msg.question.question_text, interview?.language || "English");
        }
      } else if (msg.type === "status") {
        if (msg.state === "evaluating") setAvatarState("evaluating");
      } else if (msg.type === "evaluation") {
        setEvaluation(msg.evaluation);
        setVoiceMetrics(msg.voice_metrics);
        setAvatarState("idle");
      } else if (msg.type === "copilot_hints") {
        setCopilotHints(msg.hints);
      } else if (msg.type === "completed") {
        router.push(`/interview/${interviewId}/feedback`);
      } else if (msg.type === "error") {
        notify(msg.message, "error");
        setAvatarState("idle");
      }
    };

    ws.onclose = () => setWsStatus("disconnected");

    return () => {
      ws.close();
      stopMicrophone();
    };
  }, [interviewId]);

  const startMicrophone = async () => {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      mediaStreamRef.current = stream;

      // Real Web Audio API AnalyserNode for waveform
      const audioCtx = new AudioContext();
      audioCtxRef.current = audioCtx;
      const source = audioCtx.createMediaStreamSource(stream);
      const analyser = audioCtx.createAnalyser();
      analyser.fftSize = 64;
      source.connect(analyser);
      analyserRef.current = analyser;

      const dataArray = new Uint8Array(analyser.frequencyBinCount);
      const updateLevel = () => {
        if (!analyserRef.current) return;
        analyserRef.current.getByteFrequencyData(dataArray);
        const avg = dataArray.reduce((a, b) => a + b, 0) / dataArray.length;
        setAudioLevel(Math.min(1, avg / 128));
        animFrameRef.current = requestAnimationFrame(updateLevel);
      };
      updateLevel();

      // Web Speech API live transcription
      const SpeechRecognition = (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition;
      if (SpeechRecognition) {
        const rec = new SpeechRecognition();
        rec.continuous = true;
        rec.interimResults = true;
        const langMap: Record<string, string> = {
          English: "en-US",
          Hindi: "hi-IN",
          Telugu: "te-IN",
          Spanish: "es-ES",
        };
        rec.lang = langMap[interview?.language || "English"] || "en-US";
        rec.onresult = (ev: any) => {
          let finalTranscript = "";
          for (let i = 0; i < ev.results.length; i++) {
            finalTranscript += ev.results[i][0].transcript + " ";
          }
          setAnswerText(finalTranscript.trim());
          if (wsRef.current?.readyState === WebSocket.OPEN && question) {
            wsRef.current.send(
              JSON.stringify({
                type: "transcript_partial",
                question_id: question.id,
                text: finalTranscript.trim(),
              })
            );
          }
        };
        rec.onerror = () => {
          notify("Speech recognition encountered an issue; you can type or retry.", "info");
        };
        rec.start();
        recognitionRef.current = rec;
      } else {
        notify("Browser SpeechRecognition unavailable; type your answer or use Chrome/Edge.", "info");
      }

      setIsRecording(true);
      setAvatarState("listening");
    } catch {
      notify("Microphone permission denied or unavailable.", "error");
    }
  };

  const stopMicrophone = () => {
    if (recognitionRef.current) {
      try {
        recognitionRef.current.stop();
      } catch {}
      recognitionRef.current = null;
    }
    if (animFrameRef.current) cancelAnimationFrame(animFrameRef.current);
    if (audioCtxRef.current) {
      audioCtxRef.current.close().catch(() => {});
      audioCtxRef.current = null;
    }
    if (mediaStreamRef.current) {
      mediaStreamRef.current.getTracks().forEach((t) => t.stop());
      mediaStreamRef.current = null;
    }
    setIsRecording(false);
    setAudioLevel(0);
    if (avatarState === "listening") setAvatarState("idle");
  };

  const handleSubmitAnswer = () => {
    if (!question || !answerText.trim()) return;
    stopMicrophone();
    const durationSec = Math.max(1, (Date.now() - questionStartTime) / 1000);
    if (wsRef.current?.readyState === WebSocket.OPEN) {
      wsRef.current.send(
        JSON.stringify({
          type: "submit_answer",
          question_id: question.id,
          answer_text: answerText.trim(),
          duration_seconds: durationSec,
          auto_next: false,
        })
      );
    }
  };

  const handleNextQuestion = () => {
    if (wsRef.current?.readyState === WebSocket.OPEN) {
      wsRef.current.send(JSON.stringify({ type: "next_question" }));
    }
  };

  const handleTogglePause = () => {
    const next = !isPaused;
    setIsPaused(next);
    if (wsRef.current?.readyState === WebSocket.OPEN) {
      wsRef.current.send(JSON.stringify({ type: next ? "pause" : "resume" }));
    }
  };

  const handleEndInterview = () => {
    stopMicrophone();
    if (wsRef.current?.readyState === WebSocket.OPEN) {
      wsRef.current.send(JSON.stringify({ type: "end" }));
    } else {
      apiFetch("/interview/end", { method: "POST", body: JSON.stringify({ interview_id: interviewId }) })
        .then(() => router.push(`/interview/${interviewId}/feedback`))
        .catch(() => {});
    }
  };

  const mins = String(Math.floor(elapsedSec / 60)).padStart(2, "0");
  const secs = String(elapsedSec % 60).padStart(2, "0");

  return (
    <AppShell>
      <div className="space-y-6">
        {/* Top Bar */}
        <div className="glass-card px-5 py-3.5 flex flex-wrap items-center justify-between gap-4">
          <div>
            <div className="text-sm font-bold">{interview?.job_role || "Live Interview"}</div>
            <div className="text-xs text-slate-400">
              {interview?.category} • {interview?.language} • WS:{" "}
              <span className={wsStatus === "connected" ? "text-emerald-400" : "text-amber-400"}>{wsStatus}</span>
            </div>
          </div>

          <div className="flex items-center gap-3">
            <div className="px-3 py-1.5 rounded-xl bg-white/5 text-sm font-mono font-semibold">
              {mins}:{secs}
            </div>
            <button
              onClick={handleTogglePause}
              className="px-3 py-1.5 rounded-xl border border-white/10 hover:bg-white/5 text-xs font-medium flex items-center gap-1.5"
            >
              {isPaused ? <Play className="w-3.5 h-3.5" /> : <Pause className="w-3.5 h-3.5" />}
              {isPaused ? "Resume" : "Pause"}
            </button>
            <button
              onClick={handleEndInterview}
              className="px-3 py-1.5 rounded-xl bg-rose-600/80 hover:bg-rose-600 text-xs font-semibold flex items-center gap-1.5"
            >
              <Square className="w-3.5 h-3.5" /> End Interview
            </button>
          </div>
        </div>

        <div className="grid lg:grid-cols-3 gap-6">
          {/* Left: Avatar + Controls */}
          <div className="space-y-4">
            <InterviewerAvatar state={avatarState} audioLevel={audioLevel} />

            {interview?.copilot_enabled && (
              <div className="glass-card p-4 space-y-2 border-amber-500/30">
                <div className="text-xs font-semibold text-amber-300 flex items-center gap-1.5">
                  <Sparkles className="w-3.5 h-3.5" /> Live Answer Copilot
                </div>
                {copilotHints ? (
                  <div className="space-y-2 text-xs text-slate-300">
                    <div className="flex flex-wrap gap-1.5">
                      {(copilotHints.keywords || []).map((k: string) => (
                        <span key={k} className="px-2 py-0.5 rounded bg-amber-500/15 text-amber-200">{k}</span>
                      ))}
                    </div>
                    {copilotHints.star_reminder && <p className="text-amber-200">{copilotHints.star_reminder}</p>}
                  </div>
                ) : (
                  <p className="text-xs text-slate-400">Start speaking or typing to receive live structure & keyword cues.</p>
                )}
              </div>
            )}
          </div>

          {/* Right: Question, Transcript, & Evaluation */}
          <div className="lg:col-span-2 space-y-4">
            <div className="glass-card p-6 space-y-3">
              <div className="flex items-center justify-between">
                <span className="text-xs font-semibold uppercase tracking-wider text-indigo-400">
                  Question {question?.order_index || 1} • {question?.topic || "Loading..."} ({question?.difficulty})
                </span>
                {question && (
                  <button
                    onClick={() => speakQuestion(question.question_text, interview?.language || "English")}
                    className="text-xs text-slate-400 hover:text-white flex items-center gap-1"
                  >
                    <Volume2 className="w-3.5 h-3.5" /> Replay Audio
                  </button>
                )}
              </div>
              <p className="text-lg font-medium leading-relaxed">
                {question?.question_text || "Connecting to AI Interviewer..."}
              </p>
            </div>

            <div className="glass-card p-6 space-y-4">
              <div className="flex items-center justify-between">
                <span className="text-xs font-semibold uppercase text-slate-400">Your Response (Live Transcript)</span>
                <button
                  type="button"
                  onClick={isRecording ? stopMicrophone : startMicrophone}
                  className={`inline-flex items-center gap-2 px-3.5 py-1.5 rounded-xl text-xs font-semibold transition ${
                    isRecording
                      ? "bg-rose-600 hover:bg-rose-500 text-white animate-pulse"
                      : "bg-emerald-600 hover:bg-emerald-500 text-white"
                  }`}
                >
                  {isRecording ? <MicOff className="w-3.5 h-3.5" /> : <Mic className="w-3.5 h-3.5" />}
                  {isRecording ? "Stop Mic" : "Start Mic"}
                </button>
              </div>

              <textarea
                rows={5}
                value={answerText}
                onChange={(e) => setAnswerText(e.target.value)}
                placeholder="Speak into your microphone or type your answer here..."
                className="w-full rounded-xl bg-slate-950/80 border border-white/10 p-4 text-sm focus:outline-none focus:border-indigo-500"
              />

              <div className="flex justify-end gap-3">
                <button
                  type="button"
                  onClick={handleSubmitAnswer}
                  disabled={!answerText.trim() || avatarState === "evaluating"}
                  className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-sm font-semibold disabled:opacity-50"
                >
                  <Send className="w-4 h-4" />
                  {avatarState === "evaluating" ? "Evaluating..." : "Submit Answer"}
                </button>
                {evaluation && (
                  <button
                    type="button"
                    onClick={handleNextQuestion}
                    className="px-5 py-2.5 rounded-xl bg-emerald-600 hover:bg-emerald-500 text-sm font-semibold"
                  >
                    Next Question
                  </button>
                )}
              </div>
            </div>

            {evaluation && (
              <div className="glass-card p-6 space-y-4 border-indigo-500/30">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <h3 className="font-bold text-base">AI Answer Evaluation</h3>
                  <span className="px-3 py-1 rounded-full bg-indigo-500/20 text-indigo-300 text-sm font-bold">
                    Score: {evaluation.score}/100
                  </span>
                </div>

                {voiceMetrics && (
                  <div className="grid grid-cols-3 gap-3 text-center">
                    <div className="p-2.5 rounded-xl bg-white/5">
                      <div className="text-xs text-slate-400">Speaking Pace</div>
                      <div className="font-semibold text-sm">{voiceMetrics.words_per_minute} WPM</div>
                    </div>
                    <div className="p-2.5 rounded-xl bg-white/5">
                      <div className="text-xs text-slate-400">Filler Words</div>
                      <div className="font-semibold text-sm">{voiceMetrics.filler_word_count}</div>
                    </div>
                    <div className="p-2.5 rounded-xl bg-white/5">
                      <div className="text-xs text-slate-400">Completeness</div>
                      <div className="font-semibold text-sm capitalize">{voiceMetrics.response_completeness}</div>
                    </div>
                  </div>
                )}

                <div className="grid sm:grid-cols-2 gap-4 text-sm">
                  <div>
                    <div className="text-xs font-semibold text-emerald-400 mb-1">Strengths</div>
                    <ul className="list-disc list-inside text-slate-300 space-y-1">
                      {evaluation.strengths.map((s, i) => <li key={i}>{s}</li>)}
                    </ul>
                  </div>
                  <div>
                    <div className="text-xs font-semibold text-amber-400 mb-1">Areas to Improve</div>
                    <ul className="list-disc list-inside text-slate-300 space-y-1">
                      {evaluation.weaknesses.map((w, i) => <li key={i}>{w}</li>)}
                    </ul>
                  </div>
                </div>

                <div>
                  <div className="text-xs font-semibold text-indigo-300 mb-1">Improved Sample Answer</div>
                  <p className="text-sm text-slate-300 bg-white/5 p-3 rounded-xl">{evaluation.improved_sample_answer}</p>
                </div>
                <p className="text-[11px] text-slate-400 italic">
                  Note: AI evaluation scores are structured practice feedback, not an objective measurement of candidate ability.
                </p>
              </div>
            )}
          </div>
        </div>
      </div>
    </AppShell>
  );
}
