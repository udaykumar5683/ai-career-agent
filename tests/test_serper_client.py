from career_agent.services.serper_client import SerperClient


def test_missing_serper_key_graceful():
    client = SerperClient(api_key="")
    out = client.search_jobs("data analyst jobs")
    assert "missing" in out.lower()
