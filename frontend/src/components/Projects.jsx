import React, { useState } from "react";
import {
  Code2,
  Layers,
  Sparkles,
  Copy,
  Check,
  ExternalLink,
  Rocket,
  Terminal,
  Flame,
  Cpu,
} from "lucide-react";

export default function Projects({ projects = [], theme }) {
  const [selectedDifficulty, setSelectedDifficulty] = useState("All");
  const [copiedIndex, setCopiedIndex] = useState(null);

  const isDark = theme === "dark";

  if (!projects || projects.length === 0) {
    return null;
  }

  const filteredProjects =
    selectedDifficulty === "All"
      ? projects
      : projects.filter(
          (p) =>
            (p.difficulty || "Intermediate").toLowerCase() ===
            selectedDifficulty.toLowerCase()
        );

  const getDifficultyStyle = (difficulty = "Intermediate") => {
    const level = difficulty.toLowerCase();
    if (level === "beginner") {
      return {
        badge: "bg-emerald-500/15 text-emerald-400 border-emerald-500/35",
        topBorder: "border-t-emerald-400/70",
        glow: "group-hover:shadow-[0_15px_40px_-10px_rgba(16,185,129,0.25)]",
      };
    }
    if (level === "advanced") {
      return {
        badge: "bg-rose-500/15 text-rose-400 border-rose-500/35",
        topBorder: "border-t-rose-400/70",
        glow: "group-hover:shadow-[0_15px_40px_-10px_rgba(244,63,94,0.28)]",
      };
    }
    return {
      badge: "bg-cyan-500/15 text-cyan-400 border-cyan-500/35",
      topBorder: "border-t-cyan-400/70",
      glow: "group-hover:shadow-[0_15px_40px_-10px_rgba(6,182,212,0.28)]",
    };
  };

  const handleCopyBlueprint = (project, idx) => {
    const blueprint =
      `PROJECT TITLE: ${project.title} (${project.difficulty})\n` +
      `TECH STACK: ${(project.tech_stack || []).join(", ")}\n` +
      `OVERVIEW: ${project.description}\n\n` +
      `RESUME BULLET TEMPLATE:\n` +
      `• Engineered "${project.title}" using ${(project.tech_stack || []).slice(0, 4).join(", ")}, ${project.description.charAt(0).toLowerCase() + project.description.slice(1)}`;

    navigator.clipboard.writeText(blueprint);
    setCopiedIndex(idx);
    setTimeout(() => setCopiedIndex(null), 2000);
  };

  const getGithubSearchUrl = (project) => {
    const query = `${project.title} ${(project.tech_stack || []).slice(0, 2).join(" ")}`;
    return `https://github.com/search?q=${encodeURIComponent(query)}&type=repositories`;
  };

  return (
    <div className="glass-bridge-card cyber-top-bridge rounded-3xl p-6 sm:p-8 animate-fade-in-up">
      {/* Header + Difficulty Filter */}
      <div className="flex flex-col lg:flex-row lg:items-center lg:justify-between gap-4 pb-6 mb-7 border-b border-cyan-500/20">
        <div className="flex items-start gap-3.5">
          <div className="p-3 rounded-2xl bg-gradient-to-br from-purple-500/20 to-cyan-500/20 border border-purple-400/40 text-purple-400 shrink-0">
            <Rocket className="w-6 h-6" />
          </div>
          <div>
            <div className="inline-flex items-center gap-1.5 text-xs font-bold uppercase tracking-widest text-purple-400 mb-1">
              <Sparkles className="w-3.5 h-3.5" />
              Proof-of-Work Builder
            </div>
            <h2 className="text-xl sm:text-2xl font-extrabold tracking-tight">
              Recommended Portfolio Projects to Bridge Your Gap
            </h2>
            <p className="text-xs sm:text-sm opacity-70 mt-0.5">
              Build and deploy any of these high-impact projects to prove your missing skills to hiring managers.
            </p>
          </div>
        </div>

        {/* Difficulty Filter Pills */}
        <div
          className={`inline-flex rounded-2xl p-1 border self-start lg:self-auto ${
            isDark
              ? "bg-slate-900/90 border-slate-700/80"
              : "bg-slate-200/80 border-slate-300"
          }`}
        >
          {["All", "Beginner", "Intermediate", "Advanced"].map((level) => (
            <button
              key={level}
              type="button"
              onClick={() => setSelectedDifficulty(level)}
              className={`px-3 py-1.5 rounded-xl text-xs font-bold transition-all cursor-pointer ${
                selectedDifficulty === level
                  ? "bg-gradient-to-r from-cyan-500 to-purple-600 text-white shadow-md"
                  : "opacity-70 hover:opacity-100"
              }`}
            >
              {level}
            </button>
          ))}
        </div>
      </div>

      {/* Projects Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
        {filteredProjects.map((project, index) => {
          const style = getDifficultyStyle(project.difficulty);
          const isCopied = copiedIndex === index;

          return (
            <div
              key={index}
              className={`group rounded-2xl p-6 border border-t-4 ${style.topBorder} ${style.glow} flex flex-col justify-between transition-all duration-300 hover:-translate-y-1.5 ${
                isDark
                  ? "bg-slate-900/65 border-slate-800 hover:border-cyan-400/50 hover:bg-slate-900/90"
                  : "bg-white/85 border-slate-200 hover:border-indigo-400 hover:bg-white shadow-sm"
              }`}
            >
              <div>
                {/* Top Row: Project Icon + Difficulty Badge */}
                <div className="flex items-center justify-between gap-2 mb-4">
                  <div className="inline-flex items-center gap-1.5 text-xs font-bold text-cyan-400">
                    <Terminal className="w-4 h-4" />
                    <span>Project #{index + 1}</span>
                  </div>
                  <span
                    className={`px-3 py-1 rounded-full text-[11px] font-black uppercase tracking-wider border ${style.badge}`}
                  >
                    {project.difficulty || "Intermediate"}
                  </span>
                </div>

                {/* Project Title */}
                <h3 className="text-lg font-extrabold leading-snug mb-2.5 group-hover:text-cyan-400 transition-colors">
                  {project.title}
                </h3>

                {/* Project Description */}
                <p className="text-xs sm:text-sm opacity-80 leading-relaxed mb-5">
                  {project.description}
                </p>
              </div>

              <div className="space-y-4 pt-4 border-t border-slate-700/25">
                {/* Tech Stack Chips */}
                <div>
                  <div className="text-[11px] font-bold uppercase tracking-wider opacity-60 mb-2 flex items-center gap-1">
                    <Cpu className="w-3.5 h-3.5 text-indigo-400" />
                    Target Tech Stack:
                  </div>
                  <div className="flex flex-wrap gap-1.5">
                    {(project.tech_stack || []).map((tech, tIdx) => (
                      <span
                        key={tIdx}
                        className={`px-2.5 py-1 rounded-lg text-xs font-semibold border ${
                          isDark
                            ? "bg-indigo-500/10 border-indigo-500/30 text-indigo-300"
                            : "bg-indigo-50 border-indigo-200 text-indigo-700"
                        }`}
                      >
                        {tech}
                      </span>
                    ))}
                  </div>
                </div>

                {/* Action Buttons: Copy Resume Blueprint + Explore References */}
                <div className="flex items-center gap-2 pt-1">
                  <button
                    type="button"
                    onClick={() => handleCopyBlueprint(project, index)}
                    className="flex-1 py-2 px-3 rounded-xl text-xs font-bold bg-cyan-500/15 hover:bg-cyan-500/25 text-cyan-300 border border-cyan-500/35 flex items-center justify-center gap-1.5 transition-all cursor-pointer"
                  >
                    {isCopied ? (
                      <>
                        <Check className="w-3.5 h-3.5 text-emerald-400" />
                        Blueprint Copied!
                      </>
                    ) : (
                      <>
                        <Copy className="w-3.5 h-3.5" />
                        Copy Resume Bullet
                      </>
                    )}
                  </button>

                  <a
                    href={getGithubSearchUrl(project)}
                    target="_blank"
                    rel="noopener noreferrer"
                    title="Explore reference repositories on GitHub"
                    className={`p-2 rounded-xl border transition-all ${
                      isDark
                        ? "bg-slate-800/80 border-slate-700 text-slate-300 hover:text-cyan-300 hover:border-cyan-400"
                        : "bg-slate-100 border-slate-300 text-slate-700 hover:text-indigo-600"
                    }`}
                  >
                    <ExternalLink className="w-4 h-4" />
                  </a>
                </div>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}