from pathlib import Path

from career_agent.models import AnalysisResult
from career_agent.services.report_service import ReportService


def test_report_generation(tmp_path: Path):
    service = ReportService(tmp_path)
    result = AnalysisResult(
        resume_summary="summary",
        job_roles="roles",
        companies_hiring="companies",
        skill_gaps="gaps",
        learning_roadmap="roadmap",
        resume_improvements="resume fixes",
        interview_prep="prep",
        market_insights="insights",
    )
    json_path, pdf_path = service.save_reports(result)
    assert json_path.exists()
    assert pdf_path.exists()
