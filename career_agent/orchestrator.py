from __future__ import annotations

import re
import time

from crewai import Crew, Process, Task

from career_agent.agents.factory import build_agents
from career_agent.config import Settings
from career_agent.models import AnalysisResult
from career_agent.services.serper_client import SerperClient


def summarize(text: str, max_chars: int = 1200) -> str:
    return text[:max_chars].strip()


def _wait_for_rate_limit(error: Exception) -> bool:
    message = str(error).lower()
    if "rate limit" not in message and "429" not in message:
        return False
    match = re.search(r"try again in\s+([0-9]+(?:\.[0-9]+)?)s", message)
    wait_seconds = float(match.group(1)) if match else 20.0
    time.sleep(min(wait_seconds + 1.0, 45.0))
    return True


class CareerAnalysisOrchestrator:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.agents = build_agents(settings)
        self.serper = SerperClient(settings.serper_api_key, timeout=settings.request_timeout_seconds)

    def analyze(self, resume_text: str, target_role: str) -> AnalysisResult:
        compact_resume = summarize(resume_text, max_chars=2500)
        market_data = self.serper.search_jobs(f"{target_role} hiring trends salary companies")
        token_guardrail = (
            f"Keep output concise and below {self.settings.max_tokens} tokens. "
            "Use short bullet points where possible."
        )

        parse_task = Task(
            agent=self.agents["resume_parser"],
            description=f"{token_guardrail}\nParse this resume and provide concise structured summary:\n{compact_resume}",
            expected_output="A short structured profile summary with core skills and experience.",
        )
        parser_crew = Crew(
            agents=[self.agents["resume_parser"]],
            tasks=[parse_task],
            process=Process.sequential,
            verbose=self.settings.verbose,
            memory=False,
            cache=False,
        )
        resume_result = self._kickoff_with_retry(parser_crew, fallback="Structured resume summary unavailable.")
        if isinstance(resume_result, str):
            resume_summary = summarize(resume_result)
        else:
            resume_outputs = getattr(resume_result, "tasks_output", []) or []
            resume_summary = summarize(str(resume_outputs[0])) if resume_outputs else "Structured resume summary unavailable."

        shared_profile = (
            f"Candidate profile summary:\n{resume_summary}\n\n"
            f"Target role: {target_role}\n"
            f"Market research snippets:\n{summarize(market_data, max_chars=1500)}"
        )

        values = []
        jobs = [
            (
                self.agents["job_role_analyzer"],
                f"{token_guardrail}\nBased on this profile, list top job roles and fit rationale:\n{shared_profile}",
                "Top 5 role recommendations with one-line fit reason each.",
            ),
            (
                self.agents["job_market_research"],
                f"{token_guardrail}\nUse this market data to list companies hiring and salary trend notes:\n{shared_profile}",
                "Companies currently hiring and concise market/salary insights.",
            ),
            (
                self.agents["skill_gap_analyzer"],
                f"{token_guardrail}\nFind skill gaps between this profile and target role '{target_role}':\n{shared_profile}",
                "Prioritized skill gaps and urgency level.",
            ),
            (
                self.agents["learning_roadmap"],
                f"{token_guardrail}\nCreate a 12-week roadmap to close skill gaps for '{target_role}'.\n{shared_profile}",
                "Week-by-week learning roadmap with outcomes.",
            ),
            (
                self.agents["resume_improver"],
                f"{token_guardrail}\nSuggest resume improvements for ATS and impact:\n{shared_profile}",
                "Actionable resume optimization suggestions.",
            ),
            (
                self.agents["interview_prep"],
                f"{token_guardrail}\nGenerate interview prep for target role '{target_role}'.\n{shared_profile}",
                "Likely interview questions, model points, and prep steps.",
            ),
        ]
        for agent, description, expected_output in jobs:
            result = self._run_single_task(
                agent=agent,
                description=description,
                expected_output=expected_output,
                fallback="Unavailable due to temporary provider rate limits.",
            )
            values.append(summarize(result))
            # Reduce TPM burst risk on low-tier quotas.
            time.sleep(1.2)

        return AnalysisResult(
            resume_summary=resume_summary,
            job_roles=values[0],
            companies_hiring=values[1],
            skill_gaps=values[2],
            learning_roadmap=values[3],
            resume_improvements=values[4],
            interview_prep=values[5],
            market_insights=summarize(market_data, max_chars=800),
        )

    def _kickoff_with_retry(self, crew: Crew, fallback: str | None = None):
        attempts = 3
        for attempt in range(1, attempts + 1):
            try:
                return crew.kickoff()
            except Exception as exc:  # noqa: BLE001
                handled = _wait_for_rate_limit(exc)
                if attempt == attempts or not handled:
                    if fallback is not None:
                        return fallback
                    raise

    def _run_single_task(self, agent, description: str, expected_output: str, fallback: str) -> str:
        task = Task(agent=agent, description=description, expected_output=expected_output)
        crew = Crew(
            agents=[agent],
            tasks=[task],
            process=Process.sequential,
            verbose=self.settings.verbose,
            memory=False,
            cache=False,
        )
        result = self._kickoff_with_retry(crew, fallback=fallback)
        if isinstance(result, str):
            return result
        outputs = getattr(result, "tasks_output", []) or []
        if not outputs:
            return fallback
        return str(outputs[0])
