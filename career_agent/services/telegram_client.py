from __future__ import annotations

import re
from pathlib import Path

import requests

from career_agent.utils.retry import with_retry


class TelegramNotifier:
    def __init__(self, bot_token: str, chat_id: str, timeout: int = 10) -> None:
        self.bot_token = self._normalize_token(bot_token)
        self.chat_id = chat_id
        self.timeout = timeout

    def _is_enabled(self) -> bool:
        return bool(self.bot_token and self.chat_id and self._is_valid_token(self.bot_token))

    @staticmethod
    def _normalize_token(token: str) -> str:
        value = (token or "").strip()
        # Recover from accidental "id:id:secret" format by keeping last two segments.
        parts = value.split(":")
        if len(parts) == 3 and parts[0].isdigit() and parts[1].isdigit():
            return f"{parts[1]}:{parts[2]}"
        return value

    @staticmethod
    def _is_valid_token(token: str) -> bool:
        return bool(re.match(r"^\d+:[A-Za-z0-9_-]{20,}$", token))

    @with_retry()
    def send_message(self, text: str) -> bool:
        if not self._is_enabled():
            return False
        url = f"https://api.telegram.org/bot{self.bot_token}/sendMessage"
        response = requests.post(url, json={"chat_id": self.chat_id, "text": text[:3900]}, timeout=self.timeout)
        response.raise_for_status()
        return True

    @with_retry()
    def send_document(self, file_path: Path, caption: str) -> bool:
        if not self._is_enabled() or not file_path.exists():
            return False
        url = f"https://api.telegram.org/bot{self.bot_token}/sendDocument"
        with file_path.open("rb") as fp:
            response = requests.post(
                url,
                data={"chat_id": self.chat_id, "caption": caption[:1000]},
                files={"document": fp},
                timeout=self.timeout,
            )
            response.raise_for_status()
        return True
