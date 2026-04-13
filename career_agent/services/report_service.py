from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

from career_agent.models import AnalysisResult


class ReportService:
    def __init__(self, output_dir: Path) -> None:
        self.output_dir = output_dir
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def save_reports(self, result: AnalysisResult) -> tuple[Path, Path]:
        ts = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
        json_path = self.output_dir / f"career_analysis_{ts}.json"
        pdf_path = self.output_dir / f"career_analysis_{ts}.pdf"
        self._save_json(json_path, result)
        self._save_pdf(pdf_path, result)
        return json_path, pdf_path

    def _save_json(self, output: Path, result: AnalysisResult) -> None:
        output.write_text(json.dumps(result.to_dict(), indent=2), encoding="utf-8")

    def _save_pdf(self, output: Path, result: AnalysisResult) -> None:
        c = canvas.Canvas(str(output), pagesize=A4)
        y = 800
        c.setFont("Helvetica-Bold", 14)
        c.drawString(40, y, "AI Career Agent Report")
        y -= 24
        c.setFont("Helvetica", 10)
        for title, content in result.to_dict().items():
            text = f"{title.replace('_', ' ').title()}: {str(content)}"
            lines = [text[i : i + 110] for i in range(0, len(text), 110)]
            for line in lines:
                if y < 60:
                    c.showPage()
                    c.setFont("Helvetica", 10)
                    y = 800
                c.drawString(40, y, line)
                y -= 14
            y -= 8
        c.save()
