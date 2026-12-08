import React, { useState } from "react";
import {
  Map,
  Calendar,
  BookOpen,
  CheckCircle2,
  Circle,
  ExternalLink,
  Sparkles,
  Copy,
  Check,
  Compass,
  ArrowUpRight,
} from "lucide-react";

export default function Roadmap({ roadmap = [], theme }) {
  const [completedSteps, setCompletedSteps] = useState({});
  const [copiedPlan, setCopiedPlan] = useState(false);

  const isDark = theme === "dark";

  if (!roadmap || roadmap.length === 0) {
    return null;
  }

  const toggleStep = (stepNumber) => {
    setCompletedSteps((prev) => ({
      ...prev,
      [stepNumber]: !prev[stepNumber],
    }));
  };

  const completedCount = Object.values(completedSteps).filter(Boolean).length;
  const progressPercent = Math.round((completedCount / roadmap.length) * 100);

  // Copy full study roadmap to clipboard
  const handleCopyRoadmap = () => {
    const markdown = roadmap
      .map(
        (step) =>
          `### Step ${step.step_number}: ${step.topic} (${step.duration})\n` +
          `${step.description}\n` +
          (step.resources?.length
            ? `Resources:\n${step.resources.map((r) => `- ${r}`).join("\n")}\n`
            : "")
      )
      .join("\n");

    navigator.clipboard.writeText(markdown);
    setCopiedPlan(true);
    setTimeout(() => setCopiedPlan(false), 2200);
  };

  // Builds a smart search URL if resource isn't already an http link
  const getResourceUrl = (resourceText, topic) => {
    if (
      resourceText.startsWith("http://") ||
      resourceText.startsWith("https://")
    ) {
      return resourceText;
    }
    return `https://www.google.com/search?q=${encodeURIComponent(
      `${resourceText} ${topic} tutorial documentation`
    )}`;
  };

  return (
    <div className="glass-bridge-card cyber-top-bridge rounded-3xl p-6 sm:p-8 animate-fade-in-up">
      {/* Header + Interactive Mastery Tracker */}
      <div className="flex flex-col lg:flex-row lg:items-center lg:justify-between gap-4 pb-6 mb-8 border-b border-cyan-500/20">
        <div className="flex items-start gap-3.5">
          <div className="p-3 rounded-2xl bg-gradient-to-br from-cyan-500/20 to-indigo-500/20 border border-cyan-400/40 text-cyan-400 shrink-0">
            <Compass className="w-6 h-6 animate-pulse" />
          </div>
          <div>
            <div className="inline-flex items-center gap-1.5 text-xs font-bold uppercase tracking-widest text-cyan-400 mb-1">
              <Sparkles className="w-3.5 h-3.5" />
              Phase-by-Phase Skill Bridge
            </div>
            <h2 className="text-xl sm:text-2xl font-extrabold tracking-tight">
              Personalized Job-Ready Learning Roadmap
            </h2>
            <p className="text-xs sm:text-sm opacity-70 mt-0.5">
              Click any milestone as you complete it to track your journey toward 100% readiness.
            </p>
          </div>
        </div>

        {/* Right Controls: Progress Bar + Copy Markdown */}
        <div className="flex flex-wrap items-center gap-3">
          <div
            className={`px-4 py-2 rounded-2xl border flex items-center gap-3 ${
              isDark
                ? "bg-slate-900/80 border-slate-700/80"
                : "bg-white/80 border-slate-300"
            }`}
          >
            <div className="text-xs">
              <span className="font-bold text-cyan-400">{completedCount}</span>
              <span className="opacity-65"> / {roadmap.length} Steps Done</span>
            </div>
            <div className="w-20 h-2 rounded-full bg-slate-700/50 overflow-hidden">
              <div
                className="h-full bg-gradient-to-r from-cyan-400 to-emerald-400 transition-all duration-500"
                style={{ width: `${progressPercent}%` }}
              />
            </div>
          </div>

          <button
            type="button"
            onClick={handleCopyRoadmap}
            className="px-3.5 py-2 rounded-2xl text-xs font-semibold bg-cyan-500/15 hover:bg-cyan-500/25 text-cyan-300 border border-cyan-500/35 flex items-center gap-1.5 transition-all cursor-pointer"
          >
            {copiedPlan ? (
              <>
                <Check className="w-4 h-4 text-emerald-400" />
                Copied Study Plan!
              </>
            ) : (
              <>
                <Copy className="w-4 h-4" />
                Copy Roadmap
              </>
            )}
          </button>
        </div>
      </div>

      {/* Vertical Cyber-Bridge Timeline */}
      <div className="relative pl-4 sm:pl-8 space-y-6">
        {/* Glowing Vertical Bridge Line */}
        <div className="absolute top-3 bottom-3 left-[23px] sm:left-[39px] w-0.5 bg-gradient-to-b from-cyan-400 via-indigo-500 to-purple-500 opacity-50" />

        {roadmap.map((step, index) => {
          const stepNum = step.step_number || index + 1;
          const isDone = !!completedSteps[stepNum];

          return (
            <div
              key={stepNum}
              className="relative pl-8 sm:pl-10 group transition-all duration-300"
            >
              {/* Glowing Timeline Node Button */}
              <button
                type="button"
                onClick={() => toggleStep(stepNum)}
                title={isDone ? "Mark as incomplete" : "Mark step as completed"}
                className={`absolute -left-2 sm:-left-2 top-5 w-9 h-9 rounded-xl flex items-center justify-center font-black text-xs border transition-all duration-300 cursor-pointer z-10 ${
                  isDone
                    ? "bg-emerald-500 text-slate-950 border-emerald-300 shadow-[0_0_15px_rgba(16,185,129,0.7)] scale-105"
                    : isDark
                    ? "bg-slate-900 text-cyan-400 border-cyan-400/50 group-hover:border-cyan-300 group-hover:scale-110 shadow-[0_0_12px_rgba(6,182,212,0.3)]"
                    : "bg-white text-indigo-600 border-indigo-400 group-hover:scale-110 shadow-md"
                }`}
              >
                {isDone ? <Check className="w-5 h-5 stroke-[3]" /> : stepNum}
              </button>

              {/* Step Glass Card */}
              <div
                onClick={() => toggleStep(stepNum)}
                className={`rounded-2xl p-5 sm:p-6 border transition-all duration-300 cursor-pointer ${
                  isDone
                    ? isDark
                      ? "bg-emerald-950/20 border-emerald-500/40 opacity-85"
                      : "bg-emerald-50/70 border-emerald-300"
                    : isDark
                    ? "bg-slate-900/60 border-slate-800 hover:border-cyan-400/60 hover:bg-slate-900/85 hover:-translate-y-0.5"
                    : "bg-white/80 border-slate-200/90 hover:border-indigo-400 hover:bg-white hover:-translate-y-0.5 shadow-sm"
                }`}
              >
                {/* Top Row: Step Title + Duration Pill */}
                <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 mb-3">
                  <div className="flex items-center gap-2.5">
                    <span className="text-xs font-black uppercase tracking-wider px-2.5 py-0.5 rounded-md bg-indigo-500/15 text-indigo-400 border border-indigo-500/30">
                      Phase {stepNum}
                    </span>
                    <h3
                      className={`text-base sm:text-lg font-extrabold transition-all ${
                        isDone ? "line-through opacity-70" : ""
                      }`}
                    >
                      {step.topic}
                    </h3>
                  </div>

                  <div className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-bold bg-cyan-500/10 text-cyan-400 border border-cyan-500/30 self-start sm:self-auto">
                    <Calendar className="w-3.5 h-3.5" />
                    {step.duration}
                  </div>
                </div>

                {/* Step Description */}
                <p className="text-xs sm:text-sm leading-relaxed opacity-85 mb-4">
                  {step.description}
                </p>

                {/* Learning Resources */}
                {step.resources && step.resources.length > 0 && (
                  <div
                    onClick={(e) => e.stopPropagation()}
                    className="pt-3 border-t border-slate-700/30 flex flex-wrap items-center gap-2"
                  >
                    <span className="text-xs font-bold uppercase tracking-wider opacity-60 flex items-center gap-1 mr-1">
                      <BookOpen className="w-3.5 h-3.5 text-purple-400" />
                      Study Resources:
                    </span>
                    {step.resources.map((res, rIdx) => (
                      <a
                        key={rIdx}
                        href={getResourceUrl(res, step.topic)}
                        target="_blank"
                        rel="noopener noreferrer"
                        className={`inline-flex items-center gap-1.5 px-3 py-1 rounded-xl text-xs font-semibold border transition-all duration-200 hover:scale-105 ${
                          isDark
                            ? "bg-purple-500/10 border-purple-500/30 text-purple-300 hover:bg-purple-500/20 hover:border-purple-400"
                            : "bg-purple-50 border-purple-200 text-purple-700 hover:bg-purple-100"
                        }`}
                      >
                        <span>{res}</span>
                        <ArrowUpRight className="w-3 h-3 opacity-75" />
                      </a>
                    ))}
                  </div>
                )}
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}