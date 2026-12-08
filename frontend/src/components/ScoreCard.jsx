import React, { useState, useEffect } from "react";
import {
  CheckCircle2,
  XCircle,
  Sparkles,
  TrendingUp,
  AlertOctagon,
  ShieldCheck,
  Copy,
  Check,
  Clock,
  FileCheck2,
  Award,
  Lightbulb,
} from "lucide-react";

export default function ScoreCard({ data, theme }) {
  const [animatedScore, setAnimatedScore] = useState(0);
  const [copiedMissing, setCopiedMissing] = useState(false);
  const [copiedTips, setCopiedTips] = useState(false);

  const isDark = theme === "dark";
  const score = Number(data?.match_score ?? 0);
  const readinessLevel = data?.readiness_level || "Moderate";
  const matchedSkills = data?.matched_skills || [];
  const missingSkills = data?.missing_skills || [];
  const resumeTips = data?.resume_tips || [];
  const totalSkills = matchedSkills.length + missingSkills.length;
  const skillCoveragePercent =
    totalSkills > 0 ? Math.round((matchedSkills.length / totalSkills) * 100) : score;

  // Smoothly animate score counter and SVG ring on mount/update
  useEffect(() => {
    setAnimatedScore(0);
    const timeout = setTimeout(() => {
      setAnimatedScore(score);
    }, 120);
    return () => clearTimeout(timeout);
  }, [score]);

  // Dynamic color palette based on score/readiness
  const getThemeConfig = () => {
    if (score >= 75 || readinessLevel === "High") {
      return {
        label: "HIGH JOB READINESS",
        badgeBg: "bg-emerald-500/15 border-emerald-400/40 text-emerald-400",
        ringStroke: "#10b981",
        ringGlow: "drop-shadow(0 0 12px rgba(16, 185, 129, 0.65))",
        gradientText: "from-emerald-400 via-teal-300 to-cyan-400",
        icon: ShieldCheck,
        verdict:
          "Strong alignment! Your profile meets the core technical bar. Polish your resume bullets with the tips below and apply with confidence.",
      };
    }
    if (score >= 45 || readinessLevel === "Moderate") {
      return {
        label: "MODERATE JOB READINESS",
        badgeBg: "bg-amber-500/15 border-amber-400/40 text-amber-400",
        ringStroke: "#06b6d4",
        ringGlow: "drop-shadow(0 0 12px rgba(6, 182, 212, 0.65))",
        gradientText: "from-cyan-400 via-indigo-400 to-purple-400",
        icon: TrendingUp,
        verdict:
          "Solid foundation, but key skill gaps exist. Follow the custom learning roadmap and build 1-2 suggested projects to boost your interview odds.",
      };
    }
    return {
      label: "LOW JOB READINESS — UPSKILL NEEDED",
      badgeBg: "bg-rose-500/15 border-rose-400/40 text-rose-400",
      ringStroke: "#f43f5e",
      ringGlow: "drop-shadow(0 0 12px rgba(244, 63, 94, 0.65))",
      gradientText: "from-rose-400 via-pink-400 to-orange-400",
      icon: AlertOctagon,
      verdict:
        "Significant gap between your current resume and this role's requirements. Complete the structured roadmap below before applying.",
    };
  };

  const config = getThemeConfig();
  const StatusIcon = config.icon;

  // SVG Circle Math
  const size = 210;
  const strokeWidth = 14;
  const center = size / 2;
  const radius = center - strokeWidth;
  const circumference = 2 * Math.PI * radius;
  const strokeDashoffset =
    circumference - (Math.min(100, Math.max(0, animatedScore)) / 100) * circumference;

  const handleCopyMissingSkills = () => {
    if (!missingSkills.length) return;
    navigator.clipboard.writeText(missingSkills.join(", "));
    setCopiedMissing(true);
    setTimeout(() => setCopiedMissing(false), 2000);
  };

  const handleCopyTips = () => {
    if (!resumeTips.length) return;
    navigator.clipboard.writeText(resumeTips.map((t, i) => `${i + 1}. ${t}`).join("\n"));
    setCopiedTips(true);
    setTimeout(() => setCopiedTips(false), 2000);
  };

  return (
    <div className="space-y-6 animate-fade-in-up">
      {/* =================================================================
          TOP GLASS BRIDGE: NEON SCORE GAUGE + EXECUTIVE SUMMARY
          ================================================================= */}
      <div className="glass-bridge-card cyber-top-bridge rounded-3xl p-6 sm:p-8">
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-8 items-center">
          {/* LEFT 4 COLS: ANIMATED SVG NEON GAUGE */}
          <div className="lg:col-span-4 flex flex-col items-center justify-center text-center border-b lg:border-b-0 lg:border-r border-cyan-500/20 pb-6 lg:pb-0 lg:pr-6">
            <div className="relative flex items-center justify-center">
              <svg width={size} height={size} className="-rotate-90 transform">
                {/* Background Track Ring */}
                <circle
                  cx={center}
                  cy={center}
                  r={radius}
                  fill="transparent"
                  stroke={isDark ? "rgba(51, 65, 85, 0.45)" : "rgba(203, 213, 225, 0.7)"}
                  strokeWidth={strokeWidth}
                />
                {/* Animated Neon Progress Ring */}
                <circle
                  cx={center}
                  cy={center}
                  r={radius}
                  fill="transparent"
                  stroke={config.ringStroke}
                  strokeWidth={strokeWidth}
                  strokeDasharray={circumference}
                  strokeDashoffset={strokeDashoffset}
                  strokeLinecap="round"
                  style={{
                    transition: "stroke-dashoffset 1.4s cubic-bezier(0.16, 1, 0.3, 1)",
                    filter: config.ringGlow,
                  }}
                />
              </svg>

              {/* Center Score Readout */}
              <div className="absolute inset-0 flex flex-col items-center justify-center">
                <span className="text-xs font-bold uppercase tracking-widest opacity-60">
                  Match Score
                </span>
                <div
                  className={`text-5xl font-black bg-gradient-to-r ${config.gradientText} bg-clip-text text-transparent my-0.5`}
                >
                  {animatedScore}%
                </div>
                <span className="text-[11px] font-semibold px-2.5 py-0.5 rounded-full bg-cyan-500/10 text-cyan-400 border border-cyan-500/25">
                  {readinessLevel} Tier
                </span>
              </div>
            </div>

            {/* Readiness Pill */}
            <div
              className={`mt-4 inline-flex items-center gap-2 px-4 py-1.5 rounded-full text-xs font-bold tracking-wider uppercase border ${config.badgeBg}`}
            >
              <StatusIcon className="w-4 h-4" />
              {config.label}
            </div>
          </div>

          {/* RIGHT 8 COLS: AI EXECUTIVE SUMMARY & SKILL COVERAGE TELEMETRY */}
          <div className="lg:col-span-8 space-y-5">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="inline-flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-cyan-400">
                <Sparkles className="w-4 h-4" />
                Executive AI Readiness Audit
              </div>

              {data?._meta?.processingTimeSeconds && (
                <div className="inline-flex items-center gap-1.5 text-xs px-3 py-1 rounded-full bg-indigo-500/10 border border-indigo-500/30 text-indigo-300">
                  <Clock className="w-3.5 h-3.5 text-cyan-400" />
                  Groq Neural Inference: {data._meta.processingTimeSeconds}s
                </div>
              )}
            </div>

            {/* Summary Paragraph */}
            <p className="text-base sm:text-lg font-medium leading-relaxed">
              {data?.summary}
            </p>

            {/* Strategic Verdict Callout */}
            <div
              className={`p-4 rounded-2xl border text-xs sm:text-sm flex items-start gap-3 ${
                isDark
                  ? "bg-slate-900/70 border-slate-700/80 text-slate-300"
                  : "bg-indigo-50/70 border-indigo-200 text-slate-700"
              }`}
            >
              <Award className="w-5 h-5 text-cyan-400 shrink-0 mt-0.5" />
              <div>
                <span className="font-bold text-cyan-400">Strategic Verdict: </span>
                {config.verdict}
              </div>
            </div>

            {/* Skill Coverage Progress Bar */}
            <div className="space-y-2 pt-1">
              <div className="flex items-center justify-between text-xs font-bold">
                <span className="uppercase tracking-wider opacity-75">
                  Technical Stack Overlap ({matchedSkills.length} of {totalSkills || 1} JD Skills Matched)
                </span>
                <span className="text-cyan-400">{skillCoveragePercent}% Coverage</span>
              </div>
              <div
                className={`w-full h-3 rounded-full overflow-hidden p-0.5 ${
                  isDark ? "bg-slate-900 border border-slate-800" : "bg-slate-200"
                }`}
              >
                <div
                  className="h-full rounded-full bg-gradient-to-r from-cyan-400 via-indigo-500 to-emerald-400 transition-all duration-1000"
                  style={{ width: `${skillCoveragePercent}%` }}
                />
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* =================================================================
          MIDDLE GLASS BRIDGES: MATCHED SKILLS vs MISSING SKILLS
          ================================================================= */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        {/* MATCHED SKILLS CARD */}
        <div className="glass-bridge-card glass-bridge-interactive rounded-3xl p-6 border-t-2 border-t-emerald-400/60">
          <div className="flex items-center justify-between mb-4 pb-3 border-b border-emerald-500/20">
            <div className="flex items-center gap-2.5">
              <div className="p-2 rounded-xl bg-emerald-500/15 text-emerald-400 border border-emerald-500/30">
                <CheckCircle2 className="w-5 h-5" />
              </div>
              <div>
                <h3 className="text-base sm:text-lg font-extrabold">
                  Matched Skills
                </h3>
                <p className="text-xs opacity-65">
                  Verified in both your Resume & Job Description
                </p>
              </div>
            </div>
            <span className="px-3 py-1 rounded-full text-xs font-black bg-emerald-500/20 text-emerald-300 border border-emerald-500/40">
              {matchedSkills.length}
            </span>
          </div>

          {matchedSkills.length > 0 ? (
            <div className="flex flex-wrap gap-2">
              {matchedSkills.map((skill, index) => (
                <span
                  key={index}
                  className={`px-3.5 py-1.5 rounded-xl text-xs sm:text-sm font-semibold flex items-center gap-1.5 border transition-all duration-200 hover:scale-105 ${
                    isDark
                      ? "bg-emerald-500/10 border-emerald-500/35 text-emerald-300 hover:bg-emerald-500/20"
                      : "bg-emerald-50 border-emerald-300 text-emerald-800 hover:bg-emerald-100"
                  }`}
                >
                  <CheckCircle2 className="w-3.5 h-3.5 text-emerald-400 shrink-0" />
                  {skill}
                </span>
              ))}
            </div>
          ) : (
            <p className="text-sm opacity-60 italic py-4">
              No direct technical skill overlaps detected yet. Check the missing skills panel to see what keywords to add!
            </p>
          )}
        </div>

        {/* MISSING SKILLS CARD */}
        <div className="glass-bridge-card glass-bridge-interactive rounded-3xl p-6 border-t-2 border-t-rose-400/60">
          <div className="flex items-center justify-between mb-4 pb-3 border-b border-rose-500/20">
            <div className="flex items-center gap-2.5">
              <div className="p-2 rounded-xl bg-rose-500/15 text-rose-400 border border-rose-500/30">
                <XCircle className="w-5 h-5" />
              </div>
              <div>
                <h3 className="text-base sm:text-lg font-extrabold">
                  Missing Skills (Gap to Bridge)
                </h3>
                <p className="text-xs opacity-65">
                  Required by JD but missing from your Resume
                </p>
              </div>
            </div>

            <div className="flex items-center gap-2">
              {missingSkills.length > 0 && (
                <button
                  type="button"
                  onClick={handleCopyMissingSkills}
                  className="px-2.5 py-1 rounded-lg text-xs font-semibold bg-rose-500/15 hover:bg-rose-500/25 text-rose-300 border border-rose-500/30 flex items-center gap-1 transition-all cursor-pointer"
                  title="Copy missing keywords"
                >
                  {copiedMissing ? (
                    <>
                      <Check className="w-3.5 h-3.5 text-emerald-400" />
                      Copied
                    </>
                  ) : (
                    <>
                      <Copy className="w-3.5 h-3.5" />
                      Copy Gaps
                    </>
                  )}
                </button>
              )}
              <span className="px-3 py-1 rounded-full text-xs font-black bg-rose-500/20 text-rose-300 border border-rose-500/40">
                {missingSkills.length}
              </span>
            </div>
          </div>

          {missingSkills.length > 0 ? (
            <div className="flex flex-wrap gap-2">
              {missingSkills.map((skill, index) => (
                <span
                  key={index}
                  className={`px-3.5 py-1.5 rounded-xl text-xs sm:text-sm font-semibold flex items-center gap-1.5 border transition-all duration-200 hover:scale-105 ${
                    isDark
                      ? "bg-rose-500/10 border-rose-500/35 text-rose-300 hover:bg-rose-500/20"
                      : "bg-rose-50 border-rose-300 text-rose-800 hover:bg-rose-100"
                  }`}
                >
                  <XCircle className="w-3.5 h-3.5 text-rose-400 shrink-0" />
                  {skill}
                </span>
              ))}
            </div>
          ) : (
            <div className="py-4 text-sm text-emerald-400 font-semibold flex items-center gap-2">
              <CheckCircle2 className="w-5 h-5" />
              Zero missing skills! Your resume covers 100% of the core technologies in this job description.
            </div>
          )}
        </div>
      </div>

      {/* =================================================================
          BOTTOM GLASS BRIDGE: ATS & RESUME TAILORING TIPS
          ================================================================= */}
      {resumeTips.length > 0 && (
        <div className="glass-bridge-card rounded-3xl p-6 sm:p-7">
          <div className="flex flex-wrap items-center justify-between gap-3 mb-4 pb-3 border-b border-indigo-500/20">
            <div className="flex items-center gap-2.5">
              <div className="p-2 rounded-xl bg-amber-500/15 text-amber-400 border border-amber-500/30">
                <Lightbulb className="w-5 h-5" />
              </div>
              <div>
                <h3 className="text-base sm:text-lg font-extrabold">
                  ATS Optimization & Resume Tailoring Tips
                </h3>
                <p className="text-xs opacity-65">
                  Actionable changes to boost your resume score before submitting your application
                </p>
              </div>
            </div>

            <button
              type="button"
              onClick={handleCopyTips}
              className="px-3 py-1.5 rounded-xl text-xs font-semibold bg-indigo-500/15 hover:bg-indigo-500/25 text-indigo-300 border border-indigo-500/30 flex items-center gap-1.5 transition-all cursor-pointer"
            >
              {copiedTips ? (
                <>
                  <Check className="w-3.5 h-3.5 text-emerald-400" />
                  Copied All Tips!
                </>
              ) : (
                <>
                  <FileCheck2 className="w-3.5 h-3.5" />
                  Copy Resume Checklist
                </>
              )}
            </button>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-3.5">
            {resumeTips.map((tip, idx) => (
              <div
                key={idx}
                className={`p-4 rounded-2xl border flex items-start gap-3 transition-all duration-200 hover:translate-x-1 ${
                  isDark
                    ? "bg-slate-900/55 border-slate-800 hover:border-amber-400/50"
                    : "bg-white/75 border-slate-200 hover:border-indigo-400"
                }`}
              >
                <span className="w-6 h-6 rounded-lg bg-amber-500/20 border border-amber-500/40 text-amber-400 text-xs font-black flex items-center justify-center shrink-0 mt-0.5">
                  {idx + 1}
                </span>
                <p className="text-xs sm:text-sm leading-relaxed">{tip}</p>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}