# Deployment Documentation

## Local Deployment
1. Install Python 3.11+.
2. Create and activate virtual environment.
3. Install dependencies from `requirements.txt`.
4. Configure `.env` with required API keys.
5. Start Streamlit using `streamlit run app.py`.

## Production Recommendations
- Run behind reverse proxy (Nginx/Caddy) with HTTPS.
- Use process manager (systemd, NSSM, or container orchestrator).
- Store secrets in a secret manager (not plaintext files).
- Configure health checks for Streamlit endpoint.
- Enable log aggregation for app and API calls.

## Uptime Strategy (99% target)
- Retry logic is built into Serper and Telegram clients.
- Add monitoring for API latency/errors and alerting.
- Configure automatic restarts for process failures.
