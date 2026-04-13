from __future__ import annotations

import traceback

import requests
import streamlit as st

from career_agent.config import get_settings
from career_agent.orchestrator import CareerAnalysisOrchestrator
from career_agent.services.report_service import ReportService
from career_agent.services.telegram_client import TelegramNotifier
from career_agent.utils.file_parser import ResumeParserError, parse_resume

st.set_page_config(page_title="AI Career Agent", page_icon="🚀", layout="wide")

settings = get_settings()
orchestrator = CareerAnalysisOrchestrator(settings)
report_service = ReportService(settings.output_dir)
notifier = TelegramNotifier(
    settings.telegram_bot_token, settings.telegram_chat_id, timeout=settings.request_timeout_seconds
)

st.title("AI Career Agent")
st.caption("Resume analysis and career guidance with CrewAI agents.")

with st.container(border=True):
    st.subheader("Upload Resume")
    uploaded_file = st.file_uploader("Accepted formats: PDF, DOCX, TXT", type=["pdf", "docx", "txt"])
    target_role = st.text_input("Target Role", placeholder="e.g., Data Analyst")

analyze = st.button("Analyze", type="primary", use_container_width=True)

if analyze:
    if uploaded_file is None:
        st.error("Please upload a resume file.")
        st.stop()
    if not target_role.strip():
        st.error("Please provide a target role.")
        st.stop()

    file_bytes = uploaded_file.getvalue()
    if len(file_bytes) > settings.max_resume_size_bytes:
        st.error(f"File too large. Limit is {settings.max_resume_size_mb}MB.")
        st.stop()

    try:
        with st.status("Running career analysis...", expanded=True) as status:
            st.write("Parsing resume")
            resume_text = parse_resume(uploaded_file.name, file_bytes)
            if not resume_text:
                raise ResumeParserError("Resume content is empty or unreadable.")

            st.write("Orchestrating 7 AI agents")
            result = orchestrator.analyze(resume_text=resume_text, target_role=target_role.strip())

            st.write("Generating reports")
            json_path, pdf_path = report_service.save_reports(result)

            st.write("Sending Telegram notification")
            telegram_ok = True
            try:
                telegram_ok = notifier.send_message(
                    f"Career analysis complete for role: {target_role}\n"
                    f"Top insight: {result.job_roles[:300]}"
                )
                if telegram_ok:
                    notifier.send_document(json_path, "Career analysis JSON report")
                    notifier.send_document(pdf_path, "Career analysis PDF report")
            except requests.RequestException:
                telegram_ok = False
            status.update(label="Analysis complete", state="complete")

        st.success("Analysis completed successfully.")
        with st.expander("Resume Summary", expanded=True):
            st.write(result.resume_summary)
        with st.expander("Job Roles", expanded=True):
            st.write(result.job_roles)
        with st.expander("Companies Hiring", expanded=True):
            st.write(result.companies_hiring)
        with st.expander("Skill Gaps", expanded=True):
            st.write(result.skill_gaps)
        with st.expander("Learning Roadmap", expanded=True):
            st.write(result.learning_roadmap)
        with st.expander("Resume Improver"):
            st.write(result.resume_improvements)
        with st.expander("Interview Prep"):
            st.write(result.interview_prep)
        with st.expander("Market Insights"):
            st.write(result.market_insights)
        st.info(f"Saved reports: `{json_path}` and `{pdf_path}`")
        if not telegram_ok:
            st.warning(
                "Analysis succeeded, but Telegram notification failed. "
                "Please verify `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID` in `.env`."
            )
    except Exception as exc:
        st.error(f"Analysis failed: {exc}")
        st.code(traceback.format_exc(), language="text")
