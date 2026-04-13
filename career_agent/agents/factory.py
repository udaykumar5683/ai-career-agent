from __future__ import annotations

import os

from crewai import Agent

from career_agent.config import Settings


def build_llm(settings: Settings) -> str:
    # CrewAI validates llm as a provider/model string or BaseLLM type.
    # Using provider string keeps compatibility with current CrewAI releases.
    if settings.groq_api_key:
        os.environ["GROQ_API_KEY"] = settings.groq_api_key
    return "groq/llama-3.1-8b-instant"


def build_agents(settings: Settings) -> dict[str, Agent]:
    llm = build_llm(settings)
    common = {"llm": llm, "verbose": settings.verbose, "max_iter": 1}
    return {
        "resume_parser": Agent(
            role="Resume Parser Agent",
            goal="Extract and structure resume information with at least 95% fidelity.",
            backstory="Expert ATS parser with deep understanding of resumes.",
            **common,
        ),
        "job_role_analyzer": Agent(
            role="Job Role Analyzer Agent",
            goal="Identify best-fit job roles from skills and experience.",
            backstory="Career strategist who maps profiles to open roles.",
            **common,
        ),
        "job_market_research": Agent(
            role="Job Market Research Agent",
            goal="Summarize hiring trends and salary signals from market data.",
            backstory="Market analyst focused on hiring and compensation trends.",
            **common,
        ),
        "skill_gap_analyzer": Agent(
            role="Skill Gap Analyzer Agent",
            goal="Compare current profile to role requirements and list gaps.",
            backstory="Gap analyst for modern tech and business roles.",
            **common,
        ),
        "learning_roadmap": Agent(
            role="Learning Roadmap Agent",
            goal="Create a practical, time-sequenced learning roadmap.",
            backstory="Learning architect for skill development plans.",
            **common,
        ),
        "resume_improver": Agent(
            role="Resume Improver Agent",
            goal="Generate improvements for wording, impact, and ATS score.",
            backstory="Resume optimization specialist.",
            **common,
        ),
        "interview_prep": Agent(
            role="Interview Prep Agent",
            goal="Create role-specific interview preparation guidance.",
            backstory="Interview coach with domain-specific prep playbooks.",
            **common,
        ),
    }
