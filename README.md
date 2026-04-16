# AI Career Agent Platform

Production-ready browser-based career analysis platform built with Streamlit + CrewAI.

## Features
- Seven specialized CrewAI agents for complete career guidance workflow.
- Groq LLM integration (`max_tokens=800`) and Serper-powered market research.
- Telegram notifications with report attachments.
- Secure resume upload (`PDF`, `DOCX`, `TXT`) with 5MB file-size validation.
- Timestamped JSON and PDF report generation in `outputs/`.

## Quick Start
1. Create a virtual environment:
   - `python -m venv .venv`
   - `.venv\Scripts\activate`
2. Install dependencies:
   - `pip install -r requirements.txt`
3. Ensure `.env` contains:
   - `GROQ_API_KEY`
   - `SERPER_API_KEY`
   - `TELEGRAM_BOT_TOKEN`
   - `TELEGRAM_CHAT_ID`
4. Run app:
   - `streamlit run app.py`

## Run Tests
- `pytest`

## Load Test
- `python load_test.py`

## Project Structure
- `app.py` - Streamlit frontend
- `career_agent/` - Backend services and CrewAI orchestration
- `tests/` - Unit tests with coverage threshold
- `docs/` - Deployment guide, API config guide, user manual

## Job Roles Rendering Update
The "Job Roles" section has been updated to use modern, accessible HTML/CSS rendering instead of raw text output.
- **Rendering Method**: Uses `st.markdown(..., unsafe_allow_html=True)` for all outputs.
- **Components**:
  - `.role-card`: Responsive container for job recommendations.
  - `.role-tag`: Stylized badges for skills.
  - `.role-meta`: Typography for secondary metadata (match score, level, salary).
- **CSS Variables**:
  - `--default-borderColor`: Border color for cards (light/dark adaptive).
  - `--background-color`: Card background color (light/dark adaptive).
  - `--secondary-text-color`: Text color for metadata (WCAG 2.1 AA compliant).
- **Accessibility**: Added `role="article"` and `aria-label` to role cards, and `role="alert"` for empty states.
- **Responsiveness**: Cards scale to 100% width on mobile (<640px) and are capped at 720px on desktop.
