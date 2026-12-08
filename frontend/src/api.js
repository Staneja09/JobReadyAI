/**
 * JobReadyAI - Frontend API Client
 * Connects React Cyberpunk UI to Python FastAPI + Groq Backend
 */

const PROD_RENDER_URL = "https://jobreadyai-backend-4zrm.onrender.com";

const API_BASE_URLS = import.meta.env.DEV
  ? [
      import.meta.env.VITE_API_URL,
      import.meta.env.VITE_API_BASE_URL,
      "http://127.0.0.1:8000",
      "http://localhost:8000",
      PROD_RENDER_URL,
    ].filter(Boolean)
  : [
      import.meta.env.VITE_API_URL,
      import.meta.env.VITE_API_BASE_URL,
      PROD_RENDER_URL,
      "http://127.0.0.1:8000",
      "http://localhost:8000",
    ].filter(Boolean);

/**
 * Helper that tries primary backend URL and falls back between endpoints
 */
async function fetchWithFallback(endpoint, options = {}) {
  let lastError = null;

  for (const baseUrl of API_BASE_URLS) {
    try {
      const cleanBase = baseUrl.replace(/\/+$/, "");
      const response = await fetch(`${cleanBase}${endpoint}`, options);
      if (response) return response;
    } catch (err) {
      lastError = err;
    }
  }

  throw new Error(
    lastError?.message ||
      "Cannot connect to JobReadyAI Backend. Please ensure the backend service is running."
  );
}

/**
 * Primary API Call: Uploads Resume (PDF file or text fallback) + Job Description
 * Returns structured AnalysisResponse JSON + latency metrics
 */
export async function analyzeResumeAndJob({
  resumeFile = null,
  resumeTextFallback = "",
  jobDescription = "",
}) {
  if (!jobDescription || jobDescription.trim().length < 15) {
    throw new Error("Please enter a valid Job Description (at least 15 characters).");
  }

  if (!resumeFile && (!resumeTextFallback || resumeTextFallback.trim().length < 25)) {
    throw new Error("Please upload your Resume PDF or paste your resume text.");
  }

  const formData = new FormData();
  if (resumeFile) {
    formData.append("resume_file", resumeFile);
  }
  if (resumeTextFallback && resumeTextFallback.trim()) {
    formData.append("resume_text_fallback", resumeTextFallback.trim());
  }
  formData.append("job_description", jobDescription.trim());

  const startTime = performance.now();

  const response = await fetchWithFallback("/api/analyze", {
    method: "POST",
    body: formData,
  });

  const elapsedSeconds = ((performance.now() - startTime) / 1000).toFixed(2);

  let data;
  try {
    data = await response.json();
  } catch {
    throw new Error(`Server returned an invalid response (HTTP ${response.status}).`);
  }

  if (!response.ok) {
    const errorDetail =
      data?.detail ||
      data?.message ||
      `Analysis failed with status code ${response.status}`;
    throw new Error(typeof errorDetail === "string" ? errorDetail : JSON.stringify(errorDetail));
  }

  return {
    ...data,
    _meta: {
      processingTimeSeconds:
        response.headers.get("X-Process-Time-Seconds") || elapsedSeconds,
      timestamp: new Date().toLocaleTimeString(),
    },
  };
}

/**
 * Utility Call: Previews extracted text, word count, page count, and embedded links from a PDF
 */
export async function previewResumePdf(resumeFile) {
  if (!resumeFile) {
    throw new Error("No PDF file provided for preview.");
  }

  const formData = new FormData();
  formData.append("resume_file", resumeFile);

  const response = await fetchWithFallback("/api/parse-resume-pdf", {
    method: "POST",
    body: formData,
  });

  const data = await response.json();
  if (!response.ok) {
    throw new Error(data?.detail || "Could not preview PDF text.");
  }

  return data;
}

/**
 * Health Probe: Checks if Python FastAPI + Groq AI Engine are online
 */
export async function checkServerHealth() {
  try {
    const response = await fetchWithFallback("/api/health", {
      method: "GET",
    });
    if (!response.ok) {
      return { online: false, status: "offline", models: [] };
    }
    const data = await response.json();
    return {
      online: data.status === "healthy" || data.status === "ok",
      status: data.status,
      models: data.available_models || (data.configured_model ? [data.configured_model] : []),
    };
  } catch {
    return { online: false, status: "offline", models: [] };
  }
}