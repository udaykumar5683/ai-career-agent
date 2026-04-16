from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime
from typing import Any


@dataclass
class AnalysisResult:
    resume_summary: str
    job_roles: str
    companies_hiring: str
    skill_gaps: str
    learning_roadmap: str
    resume_improvements: str
    interview_prep: str
    market_insights: str
    resume_name: str = ""
    target_role: str = ""
    match_score: int = 0
    generated_at: str = field(default_factory=lambda: datetime.utcnow().isoformat())

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
