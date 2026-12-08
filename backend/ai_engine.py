import os
import re
import json
import time
import logging
from typing import List, Dict, Set, Tuple, Optional, Any
from dotenv import load_dotenv
from groq import Groq
from pydantic import ValidationError

from schemas import AnalysisResponse, RoadmapStep, SuggestedProject

# Load environment variables from .env
load_dotenv()

# Configure logger
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("JobReadyAI.AIEngine")


# =====================================================================
# STAGE 1: CANONICAL SKILL TAXONOMY & DETERMINISTIC PRE-ANALYZER
# =====================================================================

SKILL_TAXONOMY: Dict[str, List[str]] = {
    # Programming Languages
    "Python": ["python", "python3", "py"],
    "JavaScript": ["javascript", "js", "es6", "ecmascript", "vanilla js"],
    "TypeScript": ["typescript", "ts"],
    "Java": ["java", "jdk", "j2ee", "core java", "java 8", "java 11", "java 17", "java 21"],
    "C++": ["c++", "cpp", "c plus plus"],
    "C#": ["c#", "csharp", "c-sharp", ".net c#"],
    "C": ["c language", "ansi c", "embedded c"],
    "Go": ["golang", "go language"],
    "Rust": ["rust", "rustlang"],
    "Ruby": ["ruby"],
    "PHP": ["php", "php7", "php8"],
    "Swift": ["swift", "swiftui"],
    "Kotlin": ["kotlin"],
    "Dart": ["dart"],
    "Scala": ["scala"],
    "R": ["r programming", "r studio", "rstudio"],
    "SQL": ["sql", "t-sql", "pl/sql", "plsql"],
    "Bash/Shell": ["bash", "shell scripting", "zsh", "sh", "linux shell"],

    # Frontend Frameworks & Libraries
    "React.js": ["react", "reactjs", "react.js", "react native"],
    "Next.js": ["nextjs", "next.js", "next js"],
    "Angular": ["angular", "angularjs", "angular.js", "angular 2+"],
    "Vue.js": ["vue", "vuejs", "vue.js", "vue3", "nuxt", "nuxt.js"],
    "Svelte": ["svelte", "sveltekit"],
    "HTML5": ["html", "html5", "semantic html"],
    "CSS3": ["css", "css3", "scss", "sass", "less"],
    "Tailwind CSS": ["tailwind", "tailwindcss", "tailwind css"],
    "Bootstrap": ["bootstrap", "bootstrap5"],
    "Redux": ["redux", "redux toolkit", "rtk", "zustand", "recoil"],
    "Material UI": ["mui", "material-ui", "material ui", "shadcn", "chakra ui"],
    "Three.js": ["three.js", "threejs", "webgl"],
    "Webpack/Vite": ["webpack", "vite", "babel", "esbuild", "rollup"],

    # Backend Frameworks & Runtime
    "Node.js": ["node", "nodejs", "node.js"],
    "Express.js": ["express", "expressjs", "express.js"],
    "NestJS": ["nestjs", "nest.js"],
    "FastAPI": ["fastapi", "fast api"],
    "Django": ["django", "django rest framework", "drf"],
    "Flask": ["flask"],
    "Spring Boot": ["spring", "spring boot", "springboot", "spring mvc", "spring security"],
    "ASP.NET Core": [".net", "asp.net", "asp.net core", ".net core", "dotnet"],
    "Ruby on Rails": ["rails", "ruby on rails", "ror"],
    "Laravel": ["laravel"],
    "GraphQL": ["graphql", "apollo", "apollo server", "apollo client"],
    "REST APIs": ["rest", "restful", "rest api", "rest apis", "restful api", "openapi", "swagger"],
    "gRPC": ["grpc", "protobuf", "protocol buffers"],
    "WebSockets": ["websocket", "websockets", "socket.io", "socketio", "webrtc"],
    "Microservices": ["microservice", "microservices", "service-oriented", "soa"],

    # Databases & Caching
    "PostgreSQL": ["postgres", "postgresql", "pg"],
    "MySQL": ["mysql", "mariadb"],
    "MongoDB": ["mongodb", "mongo", "mongoose", "nosql"],
    "Redis": ["redis", "redis cache"],
    "SQLite": ["sqlite", "sqlite3"],
    "Oracle DB": ["oracle db", "oracle database"],
    "Microsoft SQL Server": ["sql server", "mssql", "ms sql"],
    "DynamoDB": ["dynamodb", "aws dynamodb"],
    "Cassandra": ["cassandra", "apache cassandra"],
    "Elasticsearch": ["elasticsearch", "elastic search", "elk", "opensearch"],
    "Firebase/Firestore": ["firebase", "firestore", "supabase"],
    "Prisma/ORM": ["prisma", "sqlalchemy", "hibernate", "typeorm", "sequelize", "jpa"],

    # Cloud & DevOps
    "AWS": ["aws", "amazon web services", "ec2", "s3", "lambda", "ecs", "eks", "rds", "cloudformation"],
    "Google Cloud (GCP)": ["gcp", "google cloud", "google cloud platform", "bigquery", "cloud run"],
    "Microsoft Azure": ["azure", "microsoft azure", "azure devops", "aks"],
    "Docker": ["docker", "dockerfile", "docker-compose", "docker compose", "containerization"],
    "Kubernetes": ["kubernetes", "k8s", "helm", "kubectl"],
    "Terraform": ["terraform", "iac", "infrastructure as code", "ansible", "pulumi"],
    "CI/CD": ["ci/cd", "cicd", "continuous integration", "continuous deployment", "continuous delivery"],
    "GitHub Actions": ["github actions", "gitlab ci", "circleci", "travis ci"],
    "Jenkins": ["jenkins"],
    "Linux": ["linux", "ubuntu", "debian", "centos", "rhel", "unix"],
    "Nginx": ["nginx", "apache http", "reverse proxy"],
    "Kafka": ["kafka", "apache kafka", "rabbitmq", "message queue", "celery"],
    "Prometheus/Grafana": ["prometheus", "grafana", "datadog", "new relic", "observability"],

    # Data Science, AI & Machine Learning
    "Machine Learning": ["machine learning", "ml", "supervised learning", "unsupervised learning"],
    "Deep Learning": ["deep learning", "neural networks", "cnn", "rnn", "lstm", "transformers"],
    "PyTorch": ["pytorch", "torch"],
    "TensorFlow": ["tensorflow", "keras"],
    "Scikit-Learn": ["scikit-learn", "sklearn", "scikit learn"],
    "Pandas": ["pandas"],
    "NumPy": ["numpy"],
    "LLMs / GenAI": ["llm", "llms", "generative ai", "genai", "gpt", "openai", "claude", "llama", "groq"],
    "LangChain / RAG": ["langchain", "llamaindex", "rag", "retrieval augmented generation", "langgraph"],
    "Vector Databases": ["pinecone", "chromadb", "weaviate", "milvus", "qdrant", "faiss", "pgvector"],
    "NLP": ["nlp", "natural language processing", "spacy", "nltk", "huggingface", "hugging face", "bert"],
    "Computer Vision": ["computer vision", "opencv", "yolo"],
    "Apache Spark": ["spark", "pyspark", "apache spark", "hadoop", "databricks"],
    "Airflow": ["airflow", "apache airflow", "etl", "data pipeline", "dbt"],
    "Snowflake": ["snowflake", "redshift"],
    "Tableau / PowerBI": ["tableau", "power bi", "powerbi", "looker", "data visualization"],

    # Testing, Security & Engineering Practices
    "Git": ["git", "github", "gitlab", "bitbucket", "version control"],
    "Unit & Integration Testing": ["unit testing", "pytest", "jest", "junit", "mocha", "cypress", "playwright", "selenium", "tdd"],
    "Agile / Scrum": ["agile", "scrum", "kanban", "jira", "sdlc"],
    "System Design": ["system design", "distributed systems", "scalability", "high availability", "low latency"],
    "Cybersecurity / Auth": ["oauth", "oauth2", "jwt", "authentication", "rbac", "owasp", "sso", "keycloak"],
}


class DeterministicSkillAnalyzer:
    """
    Phase 2 Python Pre-Analyzer:
    Extracts canonical skills, experience requirements, and baseline overlap
    from Resume and Job Description before invoking the LLM.
    """

    def __init__(self) -> None:
        self._compiled_patterns: Dict[str, List[re.Pattern]] = {}
        for canonical_name, aliases in SKILL_TAXONOMY.items():
            patterns: List[re.Pattern] = []
            for alias in aliases:
                escaped = re.escape(alias)
                pattern_str = rf"(?<![a-zA-Z0-9_]){escaped}(?![a-zA-Z0-9_])"
                patterns.append(re.compile(pattern_str, re.IGNORECASE))
            self._compiled_patterns[canonical_name] = patterns

    def extract_skills(self, text: str) -> List[str]:
        """Returns a sorted list of canonical skills detected in the given text."""
        if not text:
            return []
        found: List[str] = []
        for canonical_name, patterns in self._compiled_patterns.items():
            for pat in patterns:
                if pat.search(text):
                    found.append(canonical_name)
                    break
        return sorted(found)

    def extract_years_of_experience(self, text: str) -> Optional[int]:
        """Extracts mentioned years of experience (e.g., '3+ years of experience')."""
        if not text:
            return None
        matches = re.findall(
            r"\b(\d{1,2})\s*\+?\s*(?:to\s*\d{1,2}\s*)?(?:years|yrs)\b",
            text,
            flags=re.IGNORECASE,
        )
        valid_years = [int(m) for m in matches if 0 < int(m) <= 25]
        return max(valid_years) if valid_years else None

    def run_pre_analysis(self, resume_text: str, jd_text: str) -> Dict[str, Any]:
        """Compares Resume vs Job Description deterministically."""
        resume_skills = self.extract_skills(resume_text)
        jd_skills = self.extract_skills(jd_text)

        resume_set = set(resume_skills)
        jd_set = set(jd_skills)

        matched_skills = [s for s in jd_skills if s in resume_set]
        missing_skills = [s for s in jd_skills if s not in resume_set]
        extra_resume_skills = [s for s in resume_skills if s not in jd_set]

        if jd_skills:
            skill_overlap_ratio = len(matched_skills) / len(jd_skills)
            deterministic_score = int(round(skill_overlap_ratio * 100))
        else:
            deterministic_score = 50

        return {
            "jd_skills": jd_skills,
            "resume_skills": resume_skills,
            "matched_skills": matched_skills,
            "missing_skills": missing_skills,
            "extra_resume_skills": extra_resume_skills,
            "deterministic_skill_score": deterministic_score,
            "jd_years_required": self.extract_years_of_experience(jd_text),
            "resume_years_mentioned": self.extract_years_of_experience(resume_text),
        }


# =====================================================================
# STAGE 2 & 3: GROQ LLM ENGINE WITH DYNAMIC DISCOVERY & HEALING
# =====================================================================

class JobReadyAIEngine:
    """
    Production AI Engine that combines:
    - Deterministic Python Pre-Analysis
    - Dynamic Groq Model Discovery & Execution
    - Self-Healing Post-Processing & Strict Pydantic Schema Validation
    """

    DEFAULT_FALLBACK_MODELS: List[str] = [
        "openai/gpt-oss-120b",
        "openai/gpt-oss-20b",
        "qwen/qwen3.8-27b",
        "llama-3.3-70b-versatile",
        "llama-3.1-8b-instant",
    ]

    def __init__(self) -> None:
        self.api_key = os.getenv("GROQ_API_KEY", "").strip()
        if not self.api_key:
            raise ValueError(
                "GROQ_API_KEY is missing! Please set GROQ_API_KEY in backend/.env"
            )

        self.client = Groq(api_key=self.api_key)
        self.skill_analyzer = DeterministicSkillAnalyzer()
        self._cached_active_models: Optional[List[str]] = None

    def _discover_active_models(self) -> List[str]:
        """Dynamically queries Groq API to discover working chat models for this API key."""
        if self._cached_active_models:
            return self._cached_active_models

        try:
            available = [m.id for m in self.client.models.list().data]
            chat_models = [
                m_id for m_id in available
                if not any(
                    x in m_id.lower()
                    for x in ["whisper", "guard", "audio", "tts", "safeguard", "vision", "embed"]
                )
            ]
            
            # Prioritize best reasoning models first
            ranked: List[str] = []
            for pref in self.DEFAULT_FALLBACK_MODELS:
                if pref in chat_models and pref not in ranked:
                    ranked.append(pref)
            for m in chat_models:
                if m not in ranked:
                    ranked.append(m)

            if ranked:
                self._cached_active_models = ranked
                return ranked
        except Exception as exc:
            logger.warning(f"Could not auto-discover Groq models: {exc}")

        # Fallback to configured model or default list
        env_model = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b").strip()
        fallback_list = [env_model] + [m for m in self.DEFAULT_FALLBACK_MODELS if m != env_model]
        self._cached_active_models = fallback_list
        return fallback_list

    # -----------------------------------------------------------------
    # MAIN PUBLIC PIPELINE
    # -----------------------------------------------------------------
    def analyze(self, resume_text: str, job_description: str) -> AnalysisResponse:
        """Runs deterministic pre-audit -> Groq LLM -> Pydantic validation."""
        clean_resume = self._truncate_safely(resume_text.strip(), max_chars=22000)
        clean_jd = self._truncate_safely(job_description.strip(), max_chars=12000)

        if len(clean_resume) < 20:
            raise ValueError("Resume text is too short to analyze.")
        if len(clean_jd) < 15:
            raise ValueError("Job description is too short to analyze.")

        # Stage 1: Deterministic Skill & Experience Pre-Analysis
        pre_audit = self.skill_analyzer.run_pre_analysis(clean_resume, clean_jd)
        logger.info(
            f"Pre-Analysis Complete | Matched: {len(pre_audit['matched_skills'])} | "
            f"Missing: {len(pre_audit['missing_skills'])} | "
            f"Baseline Skill Score: {pre_audit['deterministic_skill_score']}%"
        )

        # Stage 2: Prompt LLM with ground truth audit
        system_prompt = self._build_system_prompt()
        user_prompt = self._build_user_prompt(clean_resume, clean_jd, pre_audit)

        raw_llm_json = self._call_groq_with_fallback(system_prompt, user_prompt)

        # Stage 3: Validate, heal, and enforce schema
        validated_response = self._validate_and_heal_response(raw_llm_json, pre_audit)
        return validated_response

    # -----------------------------------------------------------------
    # PROMPT ENGINEERING
    # -----------------------------------------------------------------
    def _build_system_prompt(self) -> str:
        schema_dict = AnalysisResponse.model_json_schema()
        return f"""You are JobReadyAI, an elite Principal Technical Recruiter, Staff Software Architect, and Career Coach.
Your task is to perform a rigorous, 100% accurate, evidence-based evaluation comparing a candidate's RESUME against a target JOB DESCRIPTION.

CRITICAL RULES:
1. NO HALLUCINATION: Only include skills in `matched_skills` if there is clear evidence in the RESUME AND they are relevant to the JOB DESCRIPTION.
2. MISSING SKILLS: Every skill/technology required in the JOB DESCRIPTION that is absent from the RESUME must be listed in `missing_skills`.
3. SCORING RUBRIC (`match_score` from 0 to 100):
   - 55% weight: Technical Skills match
   - 25% weight: Project & Experience Depth
   - 20% weight: Cloud/Tools/Architecture alignment
4. READINESS LEVEL:
   - score >= 75 -> "High"
   - score 45 to 74 -> "Moderate"
   - score < 45 -> "Low"
5. ROADMAP: 4-6 sequential learning steps tailored to `missing_skills` with realistic durations and learning resources.
6. PROJECTS: 3 practical portfolio projects covering the missing skills. `difficulty` MUST be "Beginner", "Intermediate", or "Advanced".
7. RESUME TIPS: 4-6 actionable tips to rewrite resume bullets for this exact role.

OUTPUT FORMAT:
Return ONLY a valid JSON object matching this schema:
{json.dumps(schema_dict, indent=2)}
"""

    def _build_user_prompt(
        self,
        resume_text: str,
        jd_text: str,
        pre_audit: Dict[str, Any],
    ) -> str:
        return f"""Evaluate the candidate resume against the job description.

=====================================================================
[DETERMINISTIC PYTHON SKILL AUDIT (GROUND TRUTH)]
- JD Required Skills: {json.dumps(pre_audit['jd_skills'])}
- Candidate Matched Skills: {json.dumps(pre_audit['matched_skills'])}
- Candidate Missing Skills: {json.dumps(pre_audit['missing_skills'])}
- Candidate Extra Skills: {json.dumps(pre_audit['extra_resume_skills'])}
- Deterministic Skill Score: {pre_audit['deterministic_skill_score']}/100
- JD Required Experience: {pre_audit['jd_years_required']} years
- Resume Experience: {pre_audit['resume_years_mentioned']} years
=====================================================================

[JOB DESCRIPTION]
\"\"\"
{jd_text}
\"\"\"

=====================================================================

[RESUME]
\"\"\"
{resume_text}
\"\"\"

Return ONLY the final JSON object matching the required schema."""

    # -----------------------------------------------------------------
    # GROQ API EXECUTION WITH RETRY & AUTO-FALLBACK
    # -----------------------------------------------------------------
    def _call_groq_with_fallback(
        self,
        system_prompt: str,
        user_prompt: str,
    ) -> Dict[str, Any]:
        """Iterates through active Groq models until a successful JSON response is obtained."""
        models_to_try = self._discover_active_models()
        logger.info(f"Targeting active Groq models: {models_to_try}")

        last_error: Optional[Exception] = None

        for model_name in models_to_try:
            for attempt in range(1, 3):
                try:
                    logger.info(f"Calling Groq model '{model_name}' (Attempt {attempt})...")
                    completion = self.client.chat.completions.create(
                        model=model_name,
                        messages=[
                            {"role": "system", "content": system_prompt},
                            {"role": "user", "content": user_prompt},
                        ],
                        response_format={"type": "json_object"},
                        temperature=0.15,
                        max_completion_tokens=4096,
                    )

                    raw_content = completion.choices[0].message.content or ""
                    parsed_dict = self._extract_json_dict(raw_content)
                    logger.info(f"Groq model '{model_name}' succeeded!")
                    return parsed_dict

                except Exception as exc:
                    last_error = exc
                    logger.warning(f"Groq model '{model_name}' attempt {attempt} failed: {exc}")
                    time.sleep(0.5 * attempt)

        logger.error(f"All Groq models failed. Last error: {last_error}")
        raise RuntimeError(f"AI Engine could not complete request via Groq API: {str(last_error)}")

    def _extract_json_dict(self, raw_text: str) -> Dict[str, Any]:
        """Extracts and parses JSON from raw LLM output."""
        cleaned = raw_text.strip()

        if cleaned.startswith("```"):
            cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned, flags=re.IGNORECASE)
            cleaned = re.sub(r"\s*```$", "", cleaned)

        try:
            return json.loads(cleaned)
        except json.JSONDecodeError:
            start_idx = cleaned.find("{")
            end_idx = cleaned.rfind("}")
            if start_idx != -1 and end_idx != -1 and end_idx > start_idx:
                return json.loads(cleaned[start_idx : end_idx + 1])
            raise

    # -----------------------------------------------------------------
    # STAGE 3: SELF-HEALING POST-PROCESSOR & PYDANTIC VALIDATION
    # -----------------------------------------------------------------
    def _validate_and_heal_response(
        self,
        raw_data: Dict[str, Any],
        pre_audit: Dict[str, Any],
    ) -> AnalysisResponse:
        """Merges ground-truth skills with LLM output and guarantees a valid schema."""
        # 1. Matched Skills
        llm_matched = self._ensure_str_list(raw_data.get("matched_skills", []))
        merged_matched = self._deduplicate_case_insensitive(
            pre_audit["matched_skills"] + llm_matched
        )

        # 2. Missing Skills (no overlap with matched)
        llm_missing = self._ensure_str_list(raw_data.get("missing_skills", []))
        matched_lower = {s.lower() for s in merged_matched}
        merged_missing = [
            s for s in self._deduplicate_case_insensitive(pre_audit["missing_skills"] + llm_missing)
            if s.lower() not in matched_lower
        ]

        # 3. Calibrate Match Score
        raw_score = raw_data.get("match_score", pre_audit["deterministic_skill_score"])
        try:
            llm_score = int(float(raw_score))
        except (ValueError, TypeError):
            llm_score = pre_audit["deterministic_skill_score"]

        llm_score = max(0, min(100, llm_score))
        if pre_audit["jd_skills"]:
            calibrated_score = int(
                round(0.70 * llm_score + 0.30 * pre_audit["deterministic_skill_score"])
            )
        else:
            calibrated_score = llm_score
        calibrated_score = max(0, min(100, calibrated_score))

        # 4. Readiness Level
        if calibrated_score >= 75:
            readiness_level = "High"
        elif calibrated_score >= 45:
            readiness_level = "Moderate"
        else:
            readiness_level = "Low"

        # 5. Summary
        summary = str(raw_data.get("summary", "")).strip()
        if not summary:
            summary = (
                f"Candidate matches {len(merged_matched)} core skills for this role with a "
                f"readiness score of {calibrated_score}%. Bridging the {len(merged_missing)} "
                f"missing skills will significantly increase interview readiness."
            )

        # 6. Roadmap Steps
        raw_roadmap = raw_data.get("roadmap", [])
        healed_roadmap: List[Dict[str, Any]] = []
        if isinstance(raw_roadmap, list):
            for idx, step in enumerate(raw_roadmap, start=1):
                if isinstance(step, dict):
                    healed_roadmap.append(
                        {
                            "step_number": idx,
                            "duration": str(step.get("duration") or f"Week {idx * 2 - 1}-{idx * 2}"),
                            "topic": str(step.get("topic") or f"Master Core Skill #{idx}"),
                            "description": str(
                                step.get("description")
                                or "Deepen hands-on proficiency and build project modules."
                            ),
                            "resources": self._ensure_str_list(step.get("resources", [])),
                        }
                    )

        if not healed_roadmap:
            target_gaps = merged_missing[:4] or ["System Design", "Cloud Infrastructure"]
            for idx, gap in enumerate(target_gaps, start=1):
                healed_roadmap.append(
                    {
                        "step_number": idx,
                        "duration": f"Week {idx * 2 - 1}-{idx * 2}",
                        "topic": f"Master {gap}",
                        "description": f"Learn production best practices and core architectures for {gap}.",
                        "resources": [f"Official {gap} Documentation", f"{gap} Deep-Dive Guide"],
                    }
                )

        # 7. Suggested Projects
        raw_projects = raw_data.get("suggested_projects", [])
        healed_projects: List[Dict[str, Any]] = []
        valid_difficulties = {"Beginner", "Intermediate", "Advanced"}

        if isinstance(raw_projects, list):
            for proj in raw_projects:
                if isinstance(proj, dict):
                    diff = str(proj.get("difficulty", "Intermediate")).strip().capitalize()
                    if diff not in valid_difficulties:
                        diff = "Intermediate"
                    tech_stack = self._ensure_str_list(proj.get("tech_stack", []))
                    if not tech_stack:
                        tech_stack = (merged_missing[:3] + merged_matched[:2]) or ["Python", "React.js"]
                    healed_projects.append(
                        {
                            "title": str(proj.get("title") or "Full-Stack Portfolio System"),
                            "description": str(
                                proj.get("description")
                                or "Production-ready project demonstrating required role skills."
                            ),
                            "tech_stack": tech_stack,
                            "difficulty": diff,
                        }
                    )

        if not healed_projects:
            healed_projects.append(
                {
                    "title": "Cloud-Native Enterprise Application",
                    "description": "Design and deploy a scalable microservices app addressing the missing requirements.",
                    "tech_stack": (merged_missing[:3] + merged_matched[:2]) or ["FastAPI", "React.js", "Docker"],
                    "difficulty": "Intermediate",
                }
            )

        # 8. Resume Tips
        resume_tips = self._ensure_str_list(raw_data.get("resume_tips", []))
        if not resume_tips:
            resume_tips = [
                "Quantify bullet points with engineering impact (e.g., latency reduced %, cost saved %, users supported).",
                f"Highlight matched keywords directly: {', '.join(merged_matched[:4])}.",
                "Include direct links to live demos and GitHub repositories for your key projects.",
            ]

        healed_payload = {
            "match_score": calibrated_score,
            "readiness_level": readiness_level,
            "summary": summary,
            "matched_skills": merged_matched,
            "missing_skills": merged_missing,
            "roadmap": healed_roadmap,
            "suggested_projects": healed_projects,
            "resume_tips": resume_tips,
        }

        try:
            return AnalysisResponse(**healed_payload)
        except ValidationError as val_err:
            logger.error(f"Pydantic validation error: {val_err}")
            raise ValueError(f"Failed to validate AI output: {val_err}")

    # -----------------------------------------------------------------
    # UTILITY HELPERS
    # -----------------------------------------------------------------
    @staticmethod
    def _truncate_safely(text: str, max_chars: int) -> str:
        if len(text) <= max_chars:
            return text
        return text[:max_chars] + "\n...[Truncated]"

    @staticmethod
    def _ensure_str_list(val: Any) -> List[str]:
        if isinstance(val, list):
            return [str(item).strip() for item in val if str(item).strip()]
        if isinstance(val, str) and val.strip():
            return [s.strip() for s in val.split(",") if s.strip()]
        return []

    @staticmethod
    def _deduplicate_case_insensitive(items: List[str]) -> List[str]:
        seen: Set[str] = set()
        result: List[str] = []
        for item in items:
            cleaned = item.strip()
            if not cleaned:
                continue
            key = cleaned.lower()
            if key not in seen:
                seen.add(key)
                result.append(cleaned)
        return result


# =====================================================================
# PUBLIC HELPER FUNCTIONS CALLED BY FASTAPI (main.py)
# =====================================================================

_engine_instance: Optional[JobReadyAIEngine] = None


def get_ai_engine() -> JobReadyAIEngine:
    global _engine_instance
    if _engine_instance is None:
        _engine_instance = JobReadyAIEngine()
    return _engine_instance


def analyze_resume_with_job(resume_text: str, job_description: str) -> AnalysisResponse:
    """Primary function called by main.py."""
    engine = get_ai_engine()
    return engine.analyze(resume_text=resume_text, job_description=job_description)