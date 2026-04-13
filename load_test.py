from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from time import perf_counter

from career_agent.config import get_settings
from career_agent.orchestrator import CareerAnalysisOrchestrator


def run_once(orchestrator: CareerAnalysisOrchestrator, resume_text: str, role: str) -> float:
    start = perf_counter()
    orchestrator.analyze(resume_text, role)
    return perf_counter() - start


def main(concurrency: int = 3) -> None:
    settings = get_settings()
    orchestrator = CareerAnalysisOrchestrator(settings)
    sample_resume = Path("sample_resume.txt").read_text(encoding="utf-8")
    futures = []
    with ThreadPoolExecutor(max_workers=concurrency) as executor:
        for _ in range(concurrency):
            futures.append(executor.submit(run_once, orchestrator, sample_resume, "Data Analyst"))
        durations = [future.result() for future in as_completed(futures)]
    print(f"Runs: {len(durations)}, avg={sum(durations)/len(durations):.2f}s, max={max(durations):.2f}s")


if __name__ == "__main__":
    main()
