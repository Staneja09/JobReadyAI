from pydantic import BaseModel, Field
from typing import List


class RoadmapStep(BaseModel):
    step_number: int = Field(
        ..., description="Order of the step, e.g., 1, 2, 3"
    )
    duration: str = Field(
        ..., description="Estimated time, e.g., 'Week 1-2'"
    )
    topic: str = Field(
        ..., description="Core skill or topic to learn"
    )
    description: str = Field(
        ..., description="What to focus on and practice in this step"
    )
    resources: List[str] = Field(
        default=[], description="Recommended docs, tutorials, or YouTube links"
    )


class SuggestedProject(BaseModel):
    title: str = Field(
        ..., description="Title of the portfolio project"
    )
    description: str = Field(
        ..., description="Short explanation of what the project does"
    )
    tech_stack: List[str] = Field(
        ..., description="Technologies used, e.g., ['FastAPI', 'React', 'Docker']"
    )
    difficulty: str = Field(
        ..., description="Must be one of: 'Beginner', 'Intermediate', or 'Advanced'"
    )


class AnalysisResponse(BaseModel):
    match_score: int = Field(
        ..., ge=0, le=100, description="Job readiness score from 0 to 100"
    )
    readiness_level: str = Field(
        ..., description="Must be one of: 'High', 'Moderate', or 'Low'"
    )
    summary: str = Field(
        ..., description="2-3 sentence overview of how well the candidate matches the job"
    )
    matched_skills: List[str] = Field(
        ..., description="Skills present in both the resume and the job description"
    )
    missing_skills: List[str] = Field(
        ..., description="Important skills required by the job but missing in the resume"
    )
    roadmap: List[RoadmapStep] = Field(
        ..., description="Step-by-step learning path to bridge the skill gap"
    )
    suggested_projects: List[SuggestedProject] = Field(
        ..., description="Practical projects to prove the missing skills"
    )
    resume_tips: List[str] = Field(
        ..., description="Actionable tips to tweak resume bullets for this specific JD"
    )