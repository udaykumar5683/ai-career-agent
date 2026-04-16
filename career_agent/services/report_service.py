from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import List

from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

from career_agent.models import AnalysisResult


class ReportService:
    def __init__(self, output_dir: Path) -> None:
        self.output_dir = output_dir
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def save_reports(self, result: AnalysisResult) -> tuple[Path, Path]:
        # Use timestamp + resume name for unique ID
        ts = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
        safe_name = "".join(c for c in result.resume_name if c.isalnum() or c in (" ", "_", "-")).strip().replace(" ", "_")
        file_id = f"{ts}_{safe_name}"
        
        json_path = self.output_dir / f"analysis_{file_id}.json"
        pdf_path = self.output_dir / f"analysis_{file_id}.pdf"
        
        self._save_json(json_path, result)
        self._save_pdf(pdf_path, result)
        return json_path, pdf_path

    def list_analyses(self) -> List[dict]:
        """Lists all saved analyses with metadata."""
        analyses = []
        for json_file in self.output_dir.glob("analysis_*.json"):
            try:
                data = json.loads(json_file.read_text(encoding="utf-8"))
                analyses.append({
                    "id": json_file.stem.replace("analysis_", ""),
                    "file_path": str(json_file),
                    "resume_name": data.get("resume_name", "Unknown"),
                    "target_role": data.get("target_role", "Unknown"),
                    "match_score": data.get("match_score", 0),
                    "generated_at": data.get("generated_at", ""),
                })
            except Exception:
                continue
        # Sort by generated_at descending
        return sorted(analyses, key=lambda x: x["generated_at"], reverse=True)

    def load_analysis(self, analysis_id: str) -> AnalysisResult | None:
        """Loads a specific analysis result by ID."""
        json_file = self.output_dir / f"analysis_{analysis_id}.json"
        if not json_file.exists():
            return None
        try:
            data = json.loads(json_file.read_text(encoding="utf-8"))
            # Remove generated_at from data to let dataclass handle it or keep it
            return AnalysisResult(**data)
        except Exception:
            return None

    def delete_analysis(self, analysis_id: str) -> bool:
        """Deletes JSON and PDF for a given analysis ID."""
        json_file = self.output_dir / f"analysis_{analysis_id}.json"
        pdf_file = self.output_dir / f"analysis_{analysis_id}.pdf"
        try:
            if json_file.exists(): json_file.unlink()
            if pdf_file.exists(): pdf_file.unlink()
            return True
        except Exception:
            return False

    def _save_json(self, output: Path, result: AnalysisResult) -> None:
        output.write_text(json.dumps(result.to_dict(), indent=2), encoding="utf-8")

    def _save_pdf(self, output: Path, result: AnalysisResult) -> None:
        c = canvas.Canvas(str(output), pagesize=A4)
        y = 800
        c.setFont("Helvetica-Bold", 14)
        c.drawString(40, y, f"AI Career Agent Report - {result.resume_name}")
        y -= 24
        c.setFont("Helvetica", 10)
        for title, content in result.to_dict().items():
            if title in ("resume_name", "target_role", "match_score", "generated_at"):
                continue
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
