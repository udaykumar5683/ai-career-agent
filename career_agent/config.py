from __future__ import annotations

import os
import tempfile
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

# Set CrewAI storage to a local writable directory to avoid SQLite permission errors
crewai_dir = os.path.join(tempfile.gettempdir(), ".crewai")
os.environ["CREWAI_STORAGE_DIR"] = crewai_dir
os.environ["CREWAI_DIR"] = crewai_dir
os.makedirs(crewai_dir, exist_ok=True)


@dataclass(frozen=True)
class Settings:
    groq_api_key: str
    serper_api_key: str
    telegram_bot_token: str
    telegram_chat_id: str
    max_tokens: int = 800
    request_timeout_seconds: int = 10
    max_resume_size_mb: int = 5
    output_dir: Path = Path("outputs")
    verbose: bool = True

    @property
    def max_resume_size_bytes(self) -> int:
        return self.max_resume_size_mb * 1024 * 1024


def get_settings() -> Settings:
    return Settings(
        groq_api_key=os.getenv("GROQ_API_KEY", "").strip(),
        serper_api_key=os.getenv("SERPER_API_KEY", "").strip(),
        telegram_bot_token=os.getenv("TELEGRAM_BOT_TOKEN", "").strip(),
        telegram_chat_id=os.getenv("TELEGRAM_CHAT_ID", "").strip(),
    )
