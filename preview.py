from pathlib import Path
from career_agent.config import get_settings
from career_agent.orchestrator import CareerAnalysisOrchestrator

settings = get_settings()
orchestrator = CareerAnalysisOrchestrator(settings)
sample_resume = Path("sample_resume.txt").read_text(encoding="utf-8")
result = orchestrator.analyze(sample_resume, "Data Analyst")
print(result)