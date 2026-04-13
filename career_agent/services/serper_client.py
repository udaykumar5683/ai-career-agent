from __future__ import annotations

import requests

from career_agent.utils.retry import with_retry


class SerperClient:
    def __init__(self, api_key: str, timeout: int = 10) -> None:
        self.api_key = api_key
        self.timeout = timeout
        self.url = "https://google.serper.dev/search"

    @with_retry()
    def search_jobs(self, query: str) -> str:
        if not self.api_key:
            return "Serper API key missing. Market research skipped."
        response = requests.post(
            self.url,
            headers={"X-API-KEY": self.api_key, "Content-Type": "application/json"},
            json={"q": query, "num": 5},
            timeout=self.timeout,
        )
        response.raise_for_status()
        data = response.json()
        snippets = []
        for item in data.get("organic", [])[:5]:
            title = item.get("title", "Unknown")
            link = item.get("link", "")
            snippet = item.get("snippet", "")
            snippets.append(f"- {title}: {snippet} ({link})")
        return "\n".join(snippets) if snippets else "No current market records found."
