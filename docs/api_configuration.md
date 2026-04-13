# API Configuration Guide

The app reads credentials from `.env`:

```env
GROQ_API_KEY=...
SERPER_API_KEY=...
TELEGRAM_BOT_TOKEN=...
TELEGRAM_CHAT_ID=...
```

## Notes
- `GROQ_API_KEY`: Used by CrewAI `ChatGroq` model.
- `SERPER_API_KEY`: Used for market and hiring search.
- `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID`: Used to send summary and report files.

## Security
- Never commit `.env` into version control.
- Rotate keys immediately if exposed.
- For production, use vault/secret manager injection.
