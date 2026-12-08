import React, { useState, useRef, useEffect } from "react";
import {
  UploadCloud,
  FileText,
  Briefcase,
  Sparkles,
  Trash2,
  Eye,
  CheckCircle2,
  AlertTriangle,
  Cpu,
  Zap,
  Layers,
  Code2,
  ChevronDown,
  ChevronUp,
  Link as LinkIcon,
} from "lucide-react";
import { previewResumePdf } from "../api";

// 1-Click Demo Presets for fast testing & portfolio demonstrations
const DEMO_PRESETS = [
  {
    id: "fullstack-ai",
    label: "Full-Stack AI Engineer",
    resumeText: `SAMARTH TANEJA
Full-Stack & AI Developer | Portfolio: https://samarth-taneja.netlify.app/
Skills: Python, JavaScript, TypeScript, React.js, Next.js, FastAPI, Node.js, Tailwind CSS, PostgreSQL, MongoDB, Git, REST APIs, LLMs / GenAI.

EXPERIENCE & PROJECTS
- JobReadyAI — AI Career Readiness Platform: Built a full-stack AI platform using React.js, FastAPI, Pydantic, and Groq LLMs with a spatial XY-Cut PDF parser to evaluate candidate resumes against job descriptions.
- Full-Stack Web Applications: Designed responsive UI architectures with React, Tailwind CSS, and RESTful backend APIs in Python and Node.js.
- Database & API Optimization: Engineered scalable schemas in PostgreSQL and MongoDB with clean authentication and modular routing.`,
    jobDescription: `Senior Full-Stack AI Engineer
We are looking for a Full-Stack AI Engineer to build production LLM applications.
Required Skills & Qualifications:
- Strong proficiency in Python, FastAPI, and asynchronous REST APIs
- Modern frontend development with React.js, TypeScript, and Tailwind CSS
- Experience with LLMs / GenAI, LangChain / RAG, and Vector Databases (Pinecone, Qdrant, or pgvector)
- Relational & caching databases: PostgreSQL and Redis
- Cloud & DevOps deployment using Docker, Kubernetes, AWS, and CI/CD (GitHub Actions)
- Automated Unit & Integration Testing (Pytest, Jest, or Playwright)`,
  },
  {
    id: "frontend-react",
    label: "Senior React Architect",
    resumeText: `FRONTEND DEVELOPER
Skills: HTML5, CSS3, JavaScript, React.js, Tailwind CSS, Bootstrap, Git, REST APIs, Firebase/Firestore.
Projects:
- E-Commerce Storefront: Built a responsive shopping platform with React.js, Context API, and Stripe checkout integration.
- Portfolio Dashboard: Created interactive glassmorphism UI components with smooth CSS animations and dark/light theme switching.`,
    jobDescription: `Senior Frontend Engineer (React / Next.js)
Requirements:
- 3+ years experience with React.js, Next.js, TypeScript, and modern JavaScript (ES6+)
- State management with Redux Toolkit or Zustand
- Styling with Tailwind CSS and modern component libraries
- API integration using GraphQL (Apollo) and REST APIs
- Frontend testing using Jest, Cypress, or Playwright
- CI/CD pipelines and Docker containerization basics`,
  },
  {
    id: "backend-cloud",
    label: "Cloud & DevOps Engineer",
    resumeText: `BACKEND ENGINEER
Skills: Python, Flask, Django, SQL, PostgreSQL, Linux, Git, Bash/Shell, REST APIs.
Experience:
- Built backend microservices handling 50k daily requests in Python and PostgreSQL.
- Automated server maintenance scripts using Bash and Linux cron jobs.`,
    jobDescription: `Cloud & DevOps Infrastructure Engineer
Responsibilities & Requirements:
- Strong experience with Linux, Bash/Shell, and Python automation
- Containerization and orchestration with Docker and Kubernetes (EKS/Helm)
- Infrastructure as Code (IaC) using Terraform and Ansible
- Cloud architecture on AWS (EC2, S3, RDS, Lambda, IAM)
- CI/CD pipelines with GitHub Actions or Jenkins
- Observability and monitoring using Prometheus/Grafana and Kafka message queues`,
  },
];

const SCAN_STAGES = [
  "Executing XY-Cut Spatial PDF Layout Extraction...",
  "Running Deterministic 180+ Skill Taxonomy Audit...",
  "Querying Groq Neural Engine for Gap & Score Calibration...",
  "Synthesizing Custom Learning Roadmap & Portfolio Projects...",
];

export default function UploadForm({ onAnalyze, isLoading, theme }) {
  const [inputMode, setInputMode] = useState("pdf"); // 'pdf' | 'text'
  const [resumeFile, setResumeFile] = useState(null);
  const [resumeTextFallback, setResumeTextFallback] = useState("");
  const [jobDescription, setJobDescription] = useState("");
  const [isDragging, setIsDragging] = useState(false);
  const [localError, setLocalError] = useState("");

  // PDF Parser Live Preview states
  const [pdfPreview, setPdfPreview] = useState(null);
  const [isPreviewLoading, setIsPreviewLoading] = useState(false);
  const [showPreviewModal, setShowPreviewModal] = useState(false);

  // Loading stage ticker
  const [scanStageIdx, setScanStageIdx] = useState(0);

  const fileInputRef = useRef(null);
  const isDark = theme === "dark";

  useEffect(() => {
    if (!isLoading) {
      setScanStageIdx(0);
      return;
    }
    const interval = setInterval(() => {
      setScanStageIdx((prev) => (prev < SCAN_STAGES.length - 1 ? prev + 1 : prev));
    }, 1100);
    return () => clearInterval(interval);
  }, [isLoading]);

  // Handle PDF Selection
  const handleFileSelect = (file) => {
    setLocalError("");
    setPdfPreview(null);
    if (!file) return;

    if (!file.name.toLowerCase().endsWith(".pdf")) {
      setLocalError("Please upload a valid .pdf file (or switch to Paste Text mode).");
      return;
    }
    if (file.size > 25 * 1024 * 1024) {
      setLocalError("PDF file size must be under 25MB.");
      return;
    }
    setResumeFile(file);
    setInputMode("pdf");
  };

  const handleDragOver = (e) => {
    e.preventDefault();
    e.stopPropagation();
    setIsDragging(true);
  };

  const handleDragLeave = (e) => {
    e.preventDefault();
    e.stopPropagation();
    setIsDragging(false);
  };

  const handleDrop = (e) => {
    e.preventDefault();
    e.stopPropagation();
    setIsDragging(false);
    const droppedFile = e.dataTransfer.files?.[0];
    if (droppedFile) {
      handleFileSelect(droppedFile);
    }
  };

  // Inspect extracted PDF text directly from backend pdf_parser.py
  const handleInspectPdf = async () => {
    if (!resumeFile) return;
    setIsPreviewLoading(true);
    setLocalError("");
    try {
      const data = await previewResumePdf(resumeFile);
      setPdfPreview(data);
      setShowPreviewModal(true);
    } catch (err) {
      setLocalError(err.message || "Failed to inspect PDF.");
    } finally {
      setIsPreviewLoading(false);
    }
  };

  // Load 1-Click Preset
  const handleApplyPreset = (preset) => {
    setLocalError("");
    setResumeFile(null);
    setPdfPreview(null);
    setInputMode("text");
    setResumeTextFallback(preset.resumeText);
    setJobDescription(preset.jobDescription);
  };

  // Submit Form
  const handleSubmit = (e) => {
    e.preventDefault();
    setLocalError("");

    if (inputMode === "pdf" && !resumeFile) {
      setLocalError("Please upload your Resume PDF or switch to 'Paste Resume Text' tab.");
      return;
    }
    if (inputMode === "text" && resumeTextFallback.trim().length < 25) {
      setLocalError("Please enter at least 25 characters of resume text.");
      return;
    }
    if (jobDescription.trim().length < 15) {
      setLocalError("Please paste the target Job Description (at least 15 characters).");
      return;
    }

    onAnalyze({
      resumeFile: inputMode === "pdf" ? resumeFile : null,
      resumeTextFallback: inputMode === "text" ? resumeTextFallback : "",
      jobDescription,
    });
  };

  const jdWordCount = jobDescription.trim()
    ? jobDescription.trim().split(/\s+/).length
    : 0;

  return (
    <div className="glass-bridge-card cyber-top-bridge rounded-3xl p-5 sm:p-8 transition-all duration-300">
      {/* Top Bar: Header + 1-Click Demo Presets */}
      <div className="flex flex-col lg:flex-row lg:items-center lg:justify-between gap-4 pb-6 mb-6 border-b border-cyan-500/20">
        <div>
          <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full text-xs font-semibold tracking-wider uppercase bg-cyan-500/10 text-cyan-400 border border-cyan-500/30 mb-2">
            <Cpu className="w-3.5 h-3.5 animate-spin" style={{ animationDuration: "6s" }} />
            Neural Input Bridge
          </div>
          <h2 className="text-xl sm:text-2xl font-extrabold tracking-tight">
            Upload Resume & Target Job Application
          </h2>
          <p className="text-xs sm:text-sm opacity-75 mt-0.5">
            Our XY-Cut Spatial Parser + Groq AI Engine audits your exact readiness score in seconds.
          </p>
        </div>

        {/* Demo Presets */}
        <div className="flex flex-wrap items-center gap-2">
          <span className="text-xs font-semibold uppercase tracking-wider opacity-60 mr-1">
            Quick Demo:
          </span>
          {DEMO_PRESETS.map((preset) => (
            <button
              key={preset.id}
              type="button"
              onClick={() => handleApplyPreset(preset)}
              disabled={isLoading}
              className={`px-3 py-1.5 rounded-xl text-xs font-medium border transition-all duration-200 flex items-center gap-1.5 cursor-pointer ${
                isDark
                  ? "bg-slate-900/80 border-indigo-500/30 text-indigo-300 hover:border-cyan-400 hover:bg-cyan-500/15 hover:text-cyan-200"
                  : "bg-white/80 border-indigo-300 text-indigo-700 hover:border-cyan-500 hover:bg-cyan-50"
              }`}
            >
              <Zap className="w-3.5 h-3.5 text-cyan-400" />
              {preset.label}
            </button>
          ))}
        </div>
      </div>

      {/* Main Two-Column Input Bridge */}
      <form onSubmit={handleSubmit} className="space-y-6">
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          {/* LEFT BRIDGE: RESUME INPUT (PDF OR TEXT) */}
          <div className="flex flex-col h-full">
            <div className="flex items-center justify-between mb-3">
              <label className="flex items-center gap-2 text-sm font-bold tracking-wide uppercase">
                <FileText className="w-4 h-4 text-cyan-400" />
                1. Candidate Resume
              </label>

              {/* Mode Switcher Pill */}
              <div
                className={`inline-flex rounded-xl p-1 border ${
                  isDark
                    ? "bg-slate-900/90 border-slate-700/80"
                    : "bg-slate-200/80 border-slate-300"
                }`}
              >
                <button
                  type="button"
                  onClick={() => setInputMode("pdf")}
                  className={`px-3 py-1 rounded-lg text-xs font-semibold transition-all cursor-pointer ${
                    inputMode === "pdf"
                      ? "bg-gradient-to-r from-cyan-500 to-indigo-600 text-white shadow-md"
                      : "opacity-70 hover:opacity-100"
                  }`}
                >
                  PDF File
                </button>
                <button
                  type="button"
                  onClick={() => setInputMode("text")}
                  className={`px-3 py-1 rounded-lg text-xs font-semibold transition-all cursor-pointer ${
                    inputMode === "text"
                      ? "bg-gradient-to-r from-cyan-500 to-indigo-600 text-white shadow-md"
                      : "opacity-70 hover:opacity-100"
                  }`}
                >
                  Paste Text
                </button>
              </div>
            </div>

            {inputMode === "pdf" ? (
              <div
                onDragOver={handleDragOver}
                onDragLeave={handleDragLeave}
                onDrop={handleDrop}
                onClick={() => !resumeFile && fileInputRef.current?.click()}
                className={`flex-1 min-h-[260px] rounded-2xl border-2 border-dashed p-6 flex flex-col items-center justify-center text-center transition-all duration-300 relative overflow-hidden ${
                  isDragging
                    ? "border-cyan-400 bg-cyan-500/15 scale-[1.01]"
                    : resumeFile
                    ? "border-emerald-500/60 bg-emerald-500/5"
                    : isDark
                    ? "border-slate-700 hover:border-cyan-400/70 bg-slate-900/40 hover:bg-slate-900/70 cursor-pointer"
                    : "border-slate-300 hover:border-indigo-500 bg-white/50 hover:bg-white/80 cursor-pointer"
                }`}
              >
                <input
                  ref={fileInputRef}
                  type="file"
                  accept=".pdf,application/pdf"
                  onChange={(e) => handleFileSelect(e.target.files?.[0])}
                  className="hidden"
                />

                {!resumeFile ? (
                  <>
                    <div className="w-16 h-16 rounded-2xl bg-gradient-to-br from-cyan-500/20 to-indigo-500/20 border border-cyan-400/40 flex items-center justify-center mb-4 animate-float">
                      <UploadCloud className="w-8 h-8 text-cyan-400" />
                    </div>
                    <p className="text-base font-bold mb-1">
                      Drop your Resume PDF here or{" "}
                      <span className="text-cyan-400 underline">Browse</span>
                    </p>
                    <p className="text-xs opacity-65 max-w-xs">
                      Supports single & multi-column PDFs, LaTeX, Canva, Word, and embedded portfolio links (Max 25MB)
                    </p>
                    <div className="mt-4 flex flex-wrap justify-center gap-2">
                      <span className="text-[11px] px-2.5 py-1 rounded-full bg-cyan-500/10 border border-cyan-500/25 text-cyan-400">
                        XY-Cut Multi-Column Ready
                      </span>
                      <span className="text-[11px] px-2.5 py-1 rounded-full bg-purple-500/10 border border-purple-500/25 text-purple-400">
                        Hyperlink Extractor
                      </span>
                    </div>
                  </>
                ) : (
                  <div className="w-full space-y-4">
                    <div className="inline-flex items-center justify-center w-14 h-14 rounded-2xl bg-emerald-500/20 border border-emerald-400/40 text-emerald-400">
                      <CheckCircle2 className="w-8 h-8" />
                    </div>
                    <div>
                      <p className="font-bold text-base truncate max-w-xs mx-auto">
                        {resumeFile.name}
                      </p>
                      <p className="text-xs opacity-70 mt-0.5">
                        {(resumeFile.size / 1024).toFixed(1)} KB • Ready for Spatial Extraction
                      </p>
                    </div>

                    {/* Action Buttons for Uploaded PDF */}
                    <div className="flex flex-wrap items-center justify-center gap-2.5 pt-2">
                      <button
                        type="button"
                        onClick={(e) => {
                          e.stopPropagation();
                          handleInspectPdf();
                        }}
                        disabled={isPreviewLoading}
                        className="px-3.5 py-2 rounded-xl text-xs font-semibold bg-cyan-500/15 hover:bg-cyan-500/25 text-cyan-300 border border-cyan-500/40 flex items-center gap-1.5 transition-all cursor-pointer"
                      >
                        <Eye className="w-3.5 h-3.5" />
                        {isPreviewLoading ? "Inspecting PDF..." : "Verify Extracted Text"}
                      </button>

                      <button
                        type="button"
                        onClick={(e) => {
                          e.stopPropagation();
                          fileInputRef.current?.click();
                        }}
                        className="px-3.5 py-2 rounded-xl text-xs font-semibold bg-indigo-500/15 hover:bg-indigo-500/25 text-indigo-300 border border-indigo-500/40 transition-all cursor-pointer"
                      >
                        Change File
                      </button>

                      <button
                        type="button"
                        onClick={(e) => {
                          e.stopPropagation();
                          setResumeFile(null);
                          setPdfPreview(null);
                        }}
                        className="p-2 rounded-xl text-rose-400 hover:bg-rose-500/20 border border-rose-500/30 transition-all cursor-pointer"
                        title="Remove PDF"
                      >
                        <Trash2 className="w-4 h-4" />
                      </button>
                    </div>
                  </div>
                )}
              </div>
            ) : (
              <div className="flex-1 flex flex-col">
                <textarea
                  rows={9}
                  value={resumeTextFallback}
                  onChange={(e) => setResumeTextFallback(e.target.value)}
                  placeholder="Paste your full resume text here (Skills, Experience, Projects, Education)..."
                  className={`w-full flex-1 min-h-[260px] rounded-2xl p-4 text-sm border focus:outline-none transition-all resize-none ${
                    isDark
                      ? "bg-slate-900/60 border-slate-700/80 text-slate-100 placeholder-slate-500 focus:border-cyan-400"
                      : "bg-white/80 border-slate-300 text-slate-900 placeholder-slate-400 focus:border-indigo-600"
                  }`}
                />
                <div className="flex justify-between items-center mt-2 text-xs opacity-65">
                  <span>Plain Text Resume Mode</span>
                  <span>
                    {resumeTextFallback.trim()
                      ? `${resumeTextFallback.trim().split(/\s+/).length} words`
                      : "0 words"}
                  </span>
                </div>
              </div>
            )}
          </div>

          {/* RIGHT BRIDGE: JOB DESCRIPTION INPUT */}
          <div className="flex flex-col h-full">
            <div className="flex items-center justify-between mb-3">
              <label className="flex items-center gap-2 text-sm font-bold tracking-wide uppercase">
                <Briefcase className="w-4 h-4 text-purple-400" />
                2. Target Job Description
              </label>

              {jobDescription && (
                <button
                  type="button"
                  onClick={() => setJobDescription("")}
                  className="text-xs text-rose-400 hover:underline flex items-center gap-1 cursor-pointer"
                >
                  <Trash2 className="w-3 h-3" />
                  Clear JD
                </button>
              )}
            </div>

            <textarea
              rows={9}
              value={jobDescription}
              onChange={(e) => setJobDescription(e.target.value)}
              placeholder="Paste the Job Description here (Role responsibilities, Required technical skills, Qualifications, Tech Stack)..."
              className={`w-full flex-1 min-h-[260px] rounded-2xl p-4 text-sm border focus:outline-none transition-all resize-none ${
                isDark
                  ? "bg-slate-900/60 border-slate-700/80 text-slate-100 placeholder-slate-500 focus:border-purple-400"
                  : "bg-white/80 border-slate-300 text-slate-900 placeholder-slate-400 focus:border-indigo-600"
              }`}
            />

            <div className="flex justify-between items-center mt-2 text-xs opacity-65">
              <span>Include required tech stack & qualifications for best accuracy</span>
              <span>{jdWordCount} words</span>
            </div>
          </div>
        </div>

        {/* PDF Parser Live Verification Drawer (If user clicked Verify Extracted Text) */}
        {pdfPreview && showPreviewModal && (
          <div
            className={`rounded-2xl p-4 sm:p-5 border transition-all animate-fade-in-up ${
              isDark
                ? "bg-slate-900/90 border-cyan-500/40"
                : "bg-indigo-50/80 border-indigo-300"
            }`}
          >
            <div className="flex items-center justify-between pb-3 mb-3 border-b border-cyan-500/20">
              <div className="flex items-center gap-2">
                <Layers className="w-4 h-4 text-cyan-400" />
                <span className="text-xs sm:text-sm font-bold">
                  PDF Parser Extraction Verified ({pdfPreview.page_count} Page
                  {pdfPreview.page_count > 1 ? "s" : ""} • {pdfPreview.word_count} Words)
                </span>
              </div>
              <button
                type="button"
                onClick={() => setShowPreviewModal(false)}
                className="text-xs font-semibold text-cyan-400 hover:underline flex items-center gap-1 cursor-pointer"
              >
                Hide Preview <ChevronUp className="w-3.5 h-3.5" />
              </button>
            </div>

            {pdfPreview.metadata?.links?.length > 0 && (
              <div className="mb-3 flex flex-wrap items-center gap-2">
                <span className="text-xs font-semibold text-emerald-400 flex items-center gap-1">
                  <LinkIcon className="w-3 h-3" /> Embedded Links Detected:
                </span>
                {pdfPreview.metadata.links.map((lnk, idx) => (
                  <span
                    key={idx}
                    className="text-[11px] px-2 py-0.5 rounded-md bg-emerald-500/10 border border-emerald-500/30 text-emerald-300 truncate max-w-xs"
                  >
                    {lnk}
                  </span>
                ))}
              </div>
            )}

            <pre
              className={`text-xs font-mono p-3 rounded-xl max-h-48 overflow-y-auto whitespace-pre-wrap ${
                isDark ? "bg-slate-950/90 text-slate-300" : "bg-white text-slate-800"
              }`}
            >
              {pdfPreview.text}
            </pre>
          </div>
        )}

        {/* Validation Error Alert */}
        {localError && (
          <div className="rounded-2xl p-4 bg-rose-500/15 border border-rose-500/40 text-rose-300 flex items-center gap-3 text-sm animate-fade-in-up">
            <AlertTriangle className="w-5 h-5 text-rose-400 shrink-0" />
            <span>{localError}</span>
          </div>
        )}

        {/* Submit / Neural Scan Button */}
        <div className="pt-2">
          <button
            type="submit"
            disabled={isLoading}
            className="w-full relative group overflow-hidden rounded-2xl p-[1.5px] font-bold text-white shadow-xl transition-all duration-300 hover:scale-[1.01] active:scale-[0.99] disabled:opacity-70 disabled:cursor-not-allowed cursor-pointer"
          >
            {/* Animated Neon Border Gradient */}
            <span className="absolute inset-0 bg-gradient-to-r from-cyan-400 via-indigo-500 to-purple-600 rounded-2xl" />

            <div className="relative rounded-2xl bg-gradient-to-r from-cyan-600/90 via-indigo-600/95 to-purple-700/90 group-hover:from-cyan-500 group-hover:via-indigo-500 group-hover:to-purple-600 px-6 py-4 flex flex-col sm:flex-row items-center justify-center gap-3 transition-all">
              {isLoading ? (
                <div className="flex flex-col items-center gap-2 w-full">
                  <div className="flex items-center gap-3">
                    <div className="w-5 h-5 border-2 border-white border-t-transparent rounded-full animate-spin" />
                    <span className="text-base tracking-wide">
                      {SCAN_STAGES[scanStageIdx]}
                    </span>
                  </div>
                  {/* Progress Bar */}
                  <div className="w-full max-w-md h-1.5 bg-slate-950/50 rounded-full overflow-hidden">
                    <div
                      className="h-full bg-gradient-to-r from-cyan-300 to-purple-300 transition-all duration-500 rounded-full"
                      style={{
                        width: `${((scanStageIdx + 1) / SCAN_STAGES.length) * 100}%`,
                      }}
                    />
                  </div>
                </div>
              ) : (
                <>
                  <Sparkles className="w-5 h-5 text-cyan-200 animate-pulse" />
                  <span className="text-base sm:text-lg tracking-wide">
                    Initialize Job Readiness Neural Scan
                  </span>
                </>
              )}
            </div>
          </button>
        </div>
      </form>
    </div>
  );
}