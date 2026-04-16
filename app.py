from __future__ import annotations

import os
import tempfile
import traceback
import requests
import streamlit as st
from pathlib import Path
from datetime import datetime

# ── CrewAI Environment Fix ──────────────────────────────────────────────────
crewai_dir = os.path.join(tempfile.gettempdir(), ".crewai")
os.environ["CREWAI_STORAGE_DIR"] = crewai_dir
os.environ["CREWAI_DIR"] = crewai_dir
os.makedirs(crewai_dir, exist_ok=True)

from career_agent.config import get_settings
from career_agent.orchestrator import CareerAnalysisOrchestrator
from career_agent.services.report_service import ReportService
from career_agent.services.telegram_client import TelegramNotifier
from career_agent.utils.file_parser import ResumeParserError, parse_resume

# ── Page Configuration ────────────────────────────────────────────────────────
st.set_page_config(
    page_title="AI Career Agent Dashboard",
    page_icon="🚀",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Custom CSS for Dark Dashboard ─────────────────────────────────────────────
st.markdown("""
<style>
    /* Main Background and Colors */
    * { box-sizing: border-box; }
    .stApp { background-color: #111111; color: #e0e0e0; }
    
    /* Sidebar Styling */
    [data-testid="stSidebar"] {
        background-color: #1a1a1a !important;
        border-right: 1px solid #2a2a2a;
        min-width: 300px !important;
    }
    
    /* Hide Default Elements */
    #MainMenu, footer, header { visibility: hidden; }
    [data-testid="stDecoration"] { display: none; }
    
    /* Navigation Section Headers */
    .nav-header {
        font-size: 11px;
        font-weight: 600;
        letter-spacing: 0.1em;
        color: #555;
        text-transform: uppercase;
        padding: 1.5rem 1rem 0.5rem;
    }
    
    /* Top Bar */
    .topbar {
        display: flex;
        justify-content: space-between;
        align-items: center;
        padding: 1rem 0;
        border-bottom: 1px solid #2a2a2a;
        margin-bottom: 2rem;
    }
    .topbar-title h1 { font-size: 24px; font-weight: 600; color: #ffffff; margin: 0; }
    .topbar-subtitle { font-size: 13px; color: #666; }

    /* Stats Cards */
    .stat-card {
        background: #1e1e1e;
        border: 1px solid #2a2a2a;
        border-radius: 12px;
        padding: 1.25rem;
        text-align: left;
        min-width: 0;
        overflow: hidden;
    }
    .stat-label { font-size: 11px; color: #888; text-transform: uppercase; letter-spacing: 0.05em; margin-bottom: 8px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
    .stat-value { font-size: 28px; font-weight: 700; color: #ffffff; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
    .stat-unit { font-size: 14px; color: #666; font-weight: 400; margin-left: 2px; }
    .stat-badge {
        display: inline-block;
        padding: 2px 10px;
        border-radius: 20px;
        font-size: 10px;
        font-weight: 600;
        margin-top: 10px;
        white-space: nowrap;
        overflow: hidden;
        text-overflow: ellipsis;
        max-width: 100%;
    }
    .badge-amber { background: #3d2e0a; color: #ef9f27; }
    .badge-red { background: #3d1010; color: #f09595; }
    .badge-teal { background: #083828; color: #5dcaa5; }
    .badge-green { background: #1a2e0a; color: #97c459; }

    /* Content Cards */
    .content-card {
        background: #1e1e1e;
        border: 1px solid #2a2a2a;
        border-radius: 12px;
        padding: 1.5rem;
        height: 100%;
        overflow-wrap: break-word;
        word-wrap: break-word;
        word-break: break-word;
    }
    .card-header {
        display: flex;
        justify-content: space-between;
        align-items: center;
        margin-bottom: 1.5rem;
        gap: 10px;
        flex-wrap: wrap;
    }
    .card-title { font-size: 16px; font-weight: 600; color: #ffffff; min-width: 120px; }
    .card-tag { background: #2a2a2a; color: #888; font-size: 11px; padding: 2px 8px; border-radius: 4px; white-space: nowrap; }

    /* Skill Bars */
    .skill-row { display: flex; align-items: center; gap: 12px; margin-bottom: 12px; flex-wrap: wrap; }
    .skill-name { width: 100%; font-size: 13px; color: #aaa; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; margin-bottom: -4px; }
    .skill-track-container { display: flex; align-items: center; gap: 12px; width: 100%; }
    .skill-track { flex-grow: 1; height: 6px; background: #2a2a2a; border-radius: 3px; overflow: hidden; }
    .skill-fill { height: 100%; border-radius: 3px; }
    .skill-level { width: 50px; text-align: right; font-size: 12px; color: #666; flex-shrink: 0; }

    /* Ranked List */
    .rank-item { display: flex; gap: 15px; padding: 12px 0; border-bottom: 1px solid #242424; overflow-wrap: break-word; }
    .rank-item:last-child { border-bottom: none; }
    .rank-number { font-size: 14px; color: #444; font-weight: 700; width: 20px; flex-shrink: 0; }
    .rank-content { flex-grow: 1; min-width: 0; }
    .rank-content h4 { font-size: 14px; font-weight: 600; color: #e0e0e0; margin: 0 0 4px; }
    .rank-content p { font-size: 12px; color: #666; margin: 0; line-height: 1.4; }

    /* Resume List Card */
    .resume-list-item {
        background: #1e1e1e;
        border: 1px solid #2a2a2a;
        border-radius: 8px;
        padding: 12px;
        margin-bottom: 8px;
        cursor: pointer;
        transition: all 0.2s;
    }
    .resume-list-item:hover { border-color: #C9A84C; background: #242424; }
    .resume-list-item.active { border-color: #C9A84C; background: #2a2a2a; }
    .resume-meta { font-size: 11px; color: #666; margin-top: 4px; display: flex; justify-content: space-between; }
    .resume-score { color: #C9A84C; font-weight: 600; }

    /* Sidebar User Profile */
    .sidebar-user {
        position: absolute;
        bottom: 0;
        left: 0;
        right: 0;
        padding: 1.25rem;
        background: #1a1a1a;
        border-top: 1px solid #2a2a2a;
        display: flex;
        align-items: center;
        gap: 12px;
    }
    .avatar {
        width: 36px; height: 36px;
        background: #2a3a4a;
        color: #85b7eb;
        border-radius: 50%;
        display: flex;
        align-items: center;
        justify-content: center;
        font-weight: 600;
        font-size: 13px;
    }
    .user-meta p { margin: 0; line-height: 1.2; }
    .user-name { font-size: 13px; font-weight: 600; color: #fff; }
    .user-role { font-size: 11px; color: #666; }

    /* Buttons Overrides */
    .stButton > button {
        border-radius: 8px !important;
        font-size: 13px !important;
        font-weight: 500 !important;
        transition: all 0.2s !important;
    }
    .stButton > button:hover { transform: translateY(-1px); box-shadow: 0 4px 12px rgba(0,0,0,0.3); }
    
    /* Result Content */
    .result-text { font-size: 14px; line-height: 1.6; color: #bbb; }
    .result-text h4 { font-size: 12px; text-transform: uppercase; color: #555; margin-top: 0; margin-bottom: 1rem; }

    /* ── Skill Gap Dashboard Styles ───────────────────────────────────────── */
    .gap-dashboard {
        background: #0a0a0a;
        font-family: 'Inter', -apple-system, sans-serif;
        padding: 1rem;
        border-radius: 12px;
    }
    
    .gap-header-sticky {
        position: sticky;
        top: 0;
        z-index: 100;
        background: rgba(10, 10, 10, 0.9);
        backdrop-filter: blur(8px);
        padding: 1rem;
        border-bottom: 1px solid #161616;
        margin-bottom: 2rem;
        display: flex;
        justify-content: space-between;
        align-items: center;
        flex-wrap: wrap;
        gap: 1rem;
    }

    .gap-summary-pill {
        padding: 6px 16px;
        border-radius: 20px;
        font-size: 13px;
        font-weight: 600;
        display: flex;
        align-items: center;
        gap: 8px;
    }
    
    .gap-grid {
        display: grid;
        grid-template-columns: repeat(auto-fill, minmax(320px, 1fr));
        gap: 1.5rem;
        margin-top: 1rem;
    }

    .gap-card {
        background: #111111;
        border: 1px solid #161616;
        border-radius: 8px;
        padding: 24px;
        position: relative;
        transition: transform 200ms ease-out, box-shadow 200ms ease-out;
        cursor: pointer;
        box-shadow: 0 4px 12px rgba(0,0,0,0.4);
    }
    
    .gap-card:hover {
        transform: translateY(-2px);
        box-shadow: 0 8px 24px rgba(0,0,0,0.6);
    }

    .gap-urgency {
        position: absolute;
        top: 24px;
        right: 24px;
        padding: 4px 10px;
        border-radius: 4px;
        font-size: 11px;
        font-weight: 700;
        text-transform: uppercase;
    }

    .urgency-high { background: #3d1010; color: #FC8181; }
    .urgency-medium { background: #3d2e0a; color: #F6E05E; }
    .urgency-low { background: #1a2e0a; color: #68D391; }

    .gap-skill-name {
        font-size: 20px;
        font-weight: 600;
        color: #F5F0E8;
        margin: 0 0 16px 0;
        display: flex;
        align-items: center;
        gap: 10px;
    }

    .gap-progress-container {
        margin: 20px 0;
    }

    .gap-progress-bar {
        height: 10px;
        background: #1a1a1a;
        border-radius: 5px;
        overflow: hidden;
        margin-bottom: 8px;
    }

    .gap-progress-fill {
        height: 100%;
        border-radius: 5px;
        transition: width 0.5s ease-out;
    }

    .gap-subskills {
        list-style: none;
        padding: 0;
        margin: 16px 0;
        color: #E2E8F0;
        font-size: 14px;
    }

    .gap-subskills li {
        margin-bottom: 8px;
        display: flex;
        align-items: flex-start;
        gap: 8px;
    }

    .gap-subskills li::before {
        content: "•";
        color: #C9A84C;
        font-weight: bold;
    }

    .gap-tags {
        display: flex;
        gap: 8px;
        overflow-x: auto;
        padding-bottom: 8px;
        margin: 16px 0;
        scrollbar-width: none;
    }
    
    .gap-tags::-webkit-scrollbar { display: none; }

    .gap-tag {
        background: #1a1a1a;
        border: 1px solid #C9A84C;
        color: #C9A84C;
        padding: 4px 12px;
        border-radius: 4px;
        font-size: 12px;
        white-space: nowrap;
    }

    .gap-duration {
        font-size: 12px;
        color: #666;
        display: flex;
        align-items: center;
        gap: 6px;
    }

    .gap-resource-btn {
        background: #C9A84C !important;
        color: #000 !important;
        border: none !important;
        padding: 8px 16px !important;
        font-size: 13px !important;
        font-weight: 600 !important;
        border-radius: 4px !important;
        margin-top: 12px !important;
        cursor: pointer !important;
    }

    /* ── Learning Roadmap Dashboard Styles ───────────────────────────────── */
    .roadmap-dashboard {
        background: #0a0a0a;
        padding: 1.5rem;
        border-radius: 12px;
    }

    .roadmap-summary {
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
        gap: 1rem;
        margin-bottom: 2rem;
        background: #111111;
        padding: 1.5rem;
        border-radius: 12px;
        border: 1px solid #161616;
    }

    .roadmap-timeline {
        position: relative;
        padding-left: 2rem;
    }

    .roadmap-timeline::before {
        content: "";
        position: absolute;
        left: 0.75rem;
        top: 0;
        bottom: 0;
        width: 2px;
        background: #161616;
    }

    .roadmap-step {
        position: relative;
        margin-bottom: 2rem;
    }

    .roadmap-step::before {
        content: "";
        position: absolute;
        left: -1.65rem;
        top: 0.5rem;
        width: 12px;
        height: 12px;
        border-radius: 50%;
        background: #111111;
        border: 2px solid #C9A84C;
        z-index: 1;
    }

    .roadmap-card {
        background: #111111;
        border: 1px solid #161616;
        border-radius: 12px;
        padding: 1.5rem;
        transition: all 0.3s ease;
    }

    .roadmap-card:hover {
        border-color: #C9A84C44;
        transform: translateX(4px);
    }

    .roadmap-week-title {
        font-size: 18px;
        font-weight: 600;
        color: #F5F0E8;
        display: flex;
        justify-content: space-between;
        align-items: center;
        margin-bottom: 1rem;
    }

    .roadmap-meta {
        display: flex;
        gap: 1rem;
        margin-bottom: 1.5rem;
        flex-wrap: wrap;
    }

    .roadmap-meta-item {
        font-size: 12px;
        color: #666;
        display: flex;
        align-items: center;
        gap: 6px;
        background: #0a0a0a;
        padding: 4px 10px;
        border-radius: 4px;
    }

    .roadmap-task-list {
        list-style: none;
        padding: 0;
        margin: 1.5rem 0;
    }

    .roadmap-task-item {
        display: flex;
        align-items: flex-start;
        gap: 12px;
        margin-bottom: 10px;
        font-size: 14px;
        color: #bbb;
    }

    .roadmap-outcome {
        background: #1a2e0a;
        color: #97c459;
        padding: 10px;
        border-radius: 6px;
        font-size: 13px;
        margin-top: 1rem;
    }

    .roadmap-btn-group {
        display: flex;
        gap: 10px;
        margin-top: 1.5rem;
    }

    /* ── Job Roles Dashboard Styles ───────────────────────────────────────── */
    .roles-dashboard {
        background: transparent;
        padding: 1rem;
        border-radius: 12px;
    }

    .roles-grid {
        display: grid;
        grid-template-columns: repeat(auto-fill, minmax(340px, 1fr));
        gap: 1.5rem;
        margin-top: 1rem;
    }

    .role-card {
        border: 1px solid var(--default-borderColor, #e0e0e0);
        border-radius: 8px;
        padding: 16px;
        margin: 0 0 16px 0;
        box-shadow: 0 2px 4px rgba(0,0,0,0.08);
        background-color: var(--background-color, #ffffff);
        max-width: 100%;
        transition: box-shadow 0.2s ease;
        position: relative;
        display: flex;
        flex-direction: column;
        justify-content: space-between;
        min-height: 200px;
    }

    @media (min-width: 640px) {
        .role-card {
            max-width: 720px;
        }
    }

    .role-card:hover {
        box-shadow: 0 4px 12px rgba(0,0,0,0.12);
    }

    .role-tag {
        font-weight: 600;
        color: #ffffff;
        background: #005eff;
        padding: 4px 8px;
        border-radius: 4px;
        display: inline-block;
        margin-right: 6px;
        margin-bottom: 6px;
    }

    .role-meta {
        font-size: 0.875rem;
        color: var(--secondary-text-color, #6c757d);
        margin: 4px 0 0 0;
    }

    .role-card.best-match {
        border: 2px solid #005eff;
    }

    .best-match-badge {
        position: absolute;
        top: -12px;
        left: 20px;
        background: #005eff;
        color: #fff;
        padding: 2px 12px;
        border-radius: 4px;
        font-size: 11px;
        font-weight: 700;
        text-transform: uppercase;
        z-index: 2;
    }

    .role-header {
        display: flex;
        justify-content: space-between;
        align-items: flex-start;
        margin-bottom: 1.5rem;
    }

    .role-title-group h3 {
        font-size: 18px;
        font-weight: 600;
        color: #F5F0E8;
        margin: 0 0 4px 0;
    }

    .role-icon {
        font-size: 24px;
        background: #1a1a1a;
        width: 48px;
        height: 48px;
        display: flex;
        align-items: center;
        justify-content: center;
        border-radius: 10px;
        border: 1px solid #222;
    }

    .role-match-score {
        margin-bottom: 1rem;
    }

    .score-value {
        font-size: 24px;
        font-weight: 700;
        margin-bottom: 2px;
    }

    .score-label {
        font-size: 10px;
        text-transform: uppercase;
        color: #666;
        letter-spacing: 0.05em;
    }

    .role-fit-reason {
        font-size: 14px;
        color: #bbb;
        line-height: 1.5;
        margin-bottom: 1.5rem;
    }

    .role-tags {
        display: flex;
        flex-wrap: wrap;
        margin-bottom: 1rem;
    }

    .role-meta-grid {
        display: flex;
        justify-content: space-between;
        align-items: center;
        margin-top: auto;
        padding-top: 1rem;
        border-top: 1px solid #1a1a1a;
    }

    .role-meta-item {
        display: flex;
        flex-direction: column;
    }

    .role-meta-label {
        font-size: 10px;
        text-transform: uppercase;
        color: #555;
        letter-spacing: 0.05em;
    }

    .role-meta-value {
        font-size: 13px;
        color: #e0e0e0;
        font-weight: 500;
    }

    /* ── Market Insights Dashboard Styles ───────────────────────────────────── */
    .market-dashboard {
        background: #0a0a0a;
        padding: 1rem;
        border-radius: 12px;
    }

    .market-summary-grid {
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
        gap: 1rem;
        margin-bottom: 2rem;
    }

    .market-summary-card {
        background: #111111;
        border: 1px solid #161616;
        border-radius: 12px;
        padding: 1.25rem;
        text-align: center;
    }

    .market-summary-icon {
        font-size: 28px;
        margin-bottom: 0.75rem;
    }

    .market-summary-value {
        font-size: 22px;
        font-weight: 700;
        color: #F5F0E8;
        margin-bottom: 4px;
    }

    .market-summary-label {
        font-size: 11px;
        text-transform: uppercase;
        color: #666;
        letter-spacing: 0.05em;
    }

    .market-section {
        margin-bottom: 2rem;
    }

    .market-section-title {
        font-size: 14px;
        font-weight: 600;
        color: #C9A84C;
        text-transform: uppercase;
        letter-spacing: 0.05em;
        margin-bottom: 1rem;
        display: flex;
        align-items: center;
        gap: 8px;
    }

    .market-cards-grid {
        display: grid;
        grid-template-columns: repeat(auto-fill, minmax(280px, 1fr));
        gap: 1rem;
    }

    .market-card {
        background: #111111;
        border: 1px solid #161616;
        border-radius: 10px;
        padding: 1.25rem;
        transition: all 0.2s ease;
    }

    .market-card:hover {
        border-color: #C9A84C44;
        transform: translateY(-2px);
    }

    .market-card-header {
        display: flex;
        justify-content: space-between;
        align-items: center;
        margin-bottom: 0.75rem;
    }

    .market-card-title {
        font-size: 15px;
        font-weight: 600;
        color: #F5F0E8;
    }

    .market-demand-badge {
        font-size: 10px;
        font-weight: 700;
        padding: 3px 8px;
        border-radius: 4px;
        text-transform: uppercase;
    }

    .demand-high { background: #1a2e0a; color: #68D391; }
    .demand-medium { background: #3d2e0a; color: #F6E05E; }
    .demand-low { background: #3d1010; color: #FC8181; }

    .market-salary-bar {
        height: 6px;
        background: #1a1a1a;
        border-radius: 3px;
        margin: 8px 0;
        overflow: hidden;
    }

    .market-salary-fill {
        height: 100%;
        border-radius: 3px;
        background: linear-gradient(90deg, #38A169, #68D391);
    }

    .market-meta {
        font-size: 12px;
        color: #666;
        margin-top: 8px;
    }

    .market-trends-list {
        list-style: none;
        padding: 0;
        margin: 0;
    }

    .market-trends-list li {
        padding: 10px 0;
        border-bottom: 1px solid #161616;
        font-size: 14px;
        color: #bbb;
        display: flex;
        align-items: flex-start;
        gap: 10px;
    }

    .market-trends-list li:last-child {
        border-bottom: none;
    }

    .trend-keyword {
        color: #C9A84C;
        font-weight: 600;
    }
</style>
""", unsafe_allow_html=True)

# ── Services Initialization ───────────────────────────────────────────────────
settings = get_settings()
orchestrator = CareerAnalysisOrchestrator(settings)
report_service = ReportService(settings.output_dir)
notifier = TelegramNotifier(
    settings.telegram_bot_token, settings.telegram_chat_id,
    timeout=settings.request_timeout_seconds
)

# ── Session State Management ──────────────────────────────────────────────────
if "page" not in st.session_state:
    st.session_state.page = "Overview"
if "result" not in st.session_state:
    st.session_state.result = None
if "user_name" not in st.session_state:
    st.session_state.user_name = "Guest User"
if "target_role" not in st.session_state:
    st.session_state.target_role = ""
if "analysis_date" not in st.session_state:
    st.session_state.analysis_date = ""
if "show_upload" not in st.session_state:
    st.session_state.show_upload = False
if "current_analysis_id" not in st.session_state:
    st.session_state.current_analysis_id = None

# Auto-load latest analysis on first run
if st.session_state.result is None and not st.session_state.show_upload:
    analyses = report_service.list_analyses()
    if analyses:
        latest = analyses[0]
        st.session_state.result = report_service.load_analysis(latest["id"])
        st.session_state.current_analysis_id = latest["id"]
        st.session_state.user_name = st.session_state.result.resume_name.split(".")[0]
        st.session_state.target_role = st.session_state.result.target_role
        st.session_state.analysis_date = datetime.fromisoformat(st.session_state.result.generated_at).strftime("%B %d, %Y")
    else:
        st.session_state.show_upload = True

# ── Sidebar Navigation ────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("""
        <div style="padding: 1.5rem 1rem 1rem;">
            <h2 style="font-size: 18px; margin: 0; color: #fff;">AI Career Agent</h2>
            <p style="font-size: 12px; color: #555; margin: 4px 0 0;">Next-gen Career Intelligence</p>
        </div>
    """, unsafe_allow_html=True)
    
    has_result = st.session_state.result is not None
    
    # Navigation
    st.markdown('<div class="nav-header">Analysis</div>', unsafe_allow_html=True)
    for tab in ["Overview", "Skill Gaps", "Roadmap"]:
        if st.button(tab, key=f"nav_{tab}", use_container_width=True, disabled=not has_result):
            st.session_state.page = tab
            st.rerun()
            
    st.markdown('<div class="nav-header">Opportunities</div>', unsafe_allow_html=True)
    for tab in ["Job Roles", "Market Insights", "Interview Prep"]:
        if st.button(tab, key=f"nav_{tab}", use_container_width=True, disabled=not has_result):
            st.session_state.page = tab
            st.rerun()

    # Resume Selector
    st.markdown('<div class="nav-header">Saved Resumes</div>', unsafe_allow_html=True)
    analyses = report_service.list_analyses()
    if not analyses:
        st.info("No saved analyses found.")
    else:
        for ana in analyses:
            is_active = st.session_state.current_analysis_id == ana["id"]
            active_class = "active" if is_active else ""
            
            # Use columns for selector + delete
            sel_col, del_col = st.columns([4, 1])
            with sel_col:
                if st.button(f"{ana['resume_name']}\n{ana['target_role']}", key=f"sel_{ana['id']}", use_container_width=True):
                    st.session_state.result = report_service.load_analysis(ana["id"])
                    st.session_state.current_analysis_id = ana["id"]
                    st.session_state.user_name = st.session_state.result.resume_name.split(".")[0]
                    st.session_state.target_role = st.session_state.result.target_role
                    st.session_state.analysis_date = datetime.fromisoformat(st.session_state.result.generated_at).strftime("%B %d, %Y")
                    st.session_state.show_upload = False
                    st.rerun()
            with del_col:
                if st.button("🗑️", key=f"del_{ana['id']}"):
                    report_service.delete_analysis(ana["id"])
                    if st.session_state.current_analysis_id == ana["id"]:
                        st.session_state.result = None
                        st.session_state.current_analysis_id = None
                        st.session_state.show_upload = True
                    st.rerun()

    # User Profile Footer
    initials = "".join([n[0] for n in st.session_state.user_name.split()[:2]]).upper()
    role_display = st.session_state.target_role or "No active analysis"
    st.markdown(f"""
        <div class="sidebar-user">
            <div class="avatar">{initials}</div>
            <div class="user-meta">
                <p class="user-name">{st.session_state.user_name}</p>
                <p class="user-role">{role_display}</p>
            </div>
        </div>
    """, unsafe_allow_html=True)

# ── Component Functions ───────────────────────────────────────────────────────
def draw_stat_card(label, value, unit, badge_text, badge_class):
    st.markdown(f"""
        <div class="stat-card">
            <div class="stat-label">{label}</div>
            <div class="stat-value">{value}<span class="stat-unit">{unit}</span></div>
            <div class="stat-badge {badge_class}">{badge_text}</div>
        </div>
    """, unsafe_allow_html=True)

def draw_skill_bar(name, level_pct, color, level_label):
    st.markdown(f"""<div class="skill-row">
<div class="skill-name" title="{name}">{name}</div>
<div class="skill-track-container">
<div class="skill-track"><div class="skill-fill" style="width: {level_pct}%; background: {color};"></div></div>
<div class="skill-level">{level_label}</div>
</div>
</div>""", unsafe_allow_html=True)

# ── Skill Gap Dashboard Component ─────────────────────────────────────────────
def render_skill_gap_dashboard(skill_gaps_text: str):
    """Parses and renders the rich Skill Gap Analysis dashboard."""
    FALLBACK_TOOLS = {
        "Cloud": ["AWS", "Terraform", "Docker", "Kubernetes"],
        "ML": ["PyTorch", "Scikit-Learn", "Pandas", "DVC"],
        "Data": ["SQL", "Spark", "Airflow", "Snowflake"],
        "Python": ["FastAPI", "Pytest", "Poetry", "Black"],
        "Frontend": ["React", "TypeScript", "Tailwind", "Next.js"],
    }
    
    lines = skill_gaps_text.split("\n")
    gaps = []
    for line in lines:
        line = line.strip()
        if not line: continue
        if (line.startswith("- ") or line.startswith("* ") or (line[0].isdigit() and ". " in line[:4])) and ":" in line:
            name = line.split(":")[0].replace("- ", "").replace("* ", "").strip()
            urgency = "High" if any(w in line.lower() for w in ["critical", "high", "missing"]) else "Medium"
            progress = 25 if urgency == "High" else 55
            current_gap = {
                "name": name,
                "urgency": urgency,
                "progress": progress,
                "subskills": [s.strip() for s in line.split(":")[1].split(",")[:4]],
                "tools": FALLBACK_TOOLS.get(name.split()[0], ["General Tooling", "Docs"]),
                "duration": f"≈ {max(2, (100-progress)//10)} weeks"
            }
            gaps.append(current_gap)
            
    if not gaps:
        gaps = [{"name": "General Technical Gap", "urgency": "Medium", "progress": 45, "subskills": ["Advanced System Design"], "tools": ["Wiki"], "duration": "≈ 4 weeks"}]

    avg_progress = sum(g["progress"] for g in gaps) / len(gaps)
    overall_level = "High" if avg_progress < 40 else "Moderate" if avg_progress < 70 else "Low"
    priority_skills = [g["name"] for g in gaps if g["urgency"] == "High"][:3]
    total_weeks = sum(int(g["duration"].split()[1]) for g in gaps)

    dashboard_html = f"""<div class="gap-dashboard">
<div class="gap-header-sticky">
<div style="display:flex; align-items:center; gap:1rem;">
<span class="gap-summary-pill" style="background:#1a1a1a; border:1px solid #161616;">
Overall Gap: <span style="color:{'#FC8181' if overall_level == 'High' else '#F6E05E'}">{overall_level}</span>
</span>
<span class="gap-summary-pill" style="background:#1a1a1a; border:1px solid #161616;">
Job Ready: ≈ {total_weeks-2}–{total_weeks+2} weeks
</span>
</div>
<div style="display:flex; gap:0.5rem; flex-wrap:wrap;">
{' '.join([f'<span class="gap-tag" style="border-color:#555; color:#888;">{s}</span>' for s in priority_skills])}
</div>
</div>
<div class="gap-grid">"""

    for i, gap in enumerate(gaps):
        u_class = f"urgency-{gap['urgency'].lower()}"
        prog = gap['progress']
        color = "#E53E3E" if prog <= 33 else "#DD6B20" if prog <= 66 else "#38A169"
        dashboard_html += f"""<div class="gap-card">
<span class="gap-urgency {u_class}">{gap['urgency']}</span>
<h3 class="gap-skill-name"><span>⚡</span> {gap['name']}</h3>
<div class="gap-progress-container">
<div class="gap-progress-bar">
<div class="gap-progress-fill" style="width: {prog}%; background: linear-gradient(90deg, {color}88, {color});"></div>
</div>
<div style="display:flex; justify-content:space-between; font-size:11px; color:#666;">
<span>Proficiency: {prog}%</span>
<span>{gap['duration']}</span>
</div>
</div>
<ul class="gap-subskills">{''.join([f"<li>{s}</li>" for s in gap['subskills']])}</ul>
<div class="gap-tags">{''.join([f'<span class="gap-tag">{t}</span>' for t in gap['tools']])}</div>
<button class="gap-resource-btn">Start Learning</button>
</div>"""
    
    dashboard_html += "</div></div>"
    st.markdown(dashboard_html, unsafe_allow_html=True)

# ── Job Roles Dashboard Component ─────────────────────────────────────────────
def render_job_roles_dashboard(job_roles_text: str):
    """Parses and renders the interactive Job Roles recommendation dashboard."""
    # Inject CSS for Job Roles Dashboard
    st.markdown("""
    <style>
    :root {
        --default-borderColor: #e0e0e0;
        --background-color: #ffffff;
        --secondary-text-color: #6c757d;
    }

    /* Automatically adapt to Streamlit light/dark themes using standard variables */
    @media (prefers-color-scheme: dark) {
        :root {
            --default-borderColor: #333333;
            --background-color: #0e1117;
            --secondary-text-color: #aab2ba;
        }
    }

    .role-card {
        border: 1px solid var(--default-borderColor, #e0e0e0);
        border-radius: 8px;
        padding: 16px;
        margin: 0 0 16px 0;
        box-shadow: 0 2px 4px rgba(0,0,0,0.08);
        background-color: var(--background-color, #ffffff);
        max-width: 100%;
        transition: box-shadow 0.2s ease;
        position: relative;
        display: flex;
        flex-direction: column;
        justify-content: space-between;
        min-height: 200px;
    }

    @media (min-width: 640px) {
        .role-card {
            max-width: 720px;
        }
    }

    .role-card:hover {
        box-shadow: 0 4px 12px rgba(0,0,0,0.12);
    }

    .role-tag {
        font-weight: 600;
        color: #ffffff !important;
        background: #005eff !important;
        padding: 4px 8px;
        border-radius: 4px;
        display: inline-block;
        margin-right: 6px;
        margin-bottom: 6px;
        text-decoration: none;
    }

    .role-meta {
        font-size: 0.875rem;
        color: var(--secondary-text-color, #6c757d);
        margin: 4px 0 0 0;
        display: block;
    }
    </style>
    """, unsafe_allow_html=True)

    if not job_roles_text:
        st.markdown('<div class="role-meta" role="alert">No job recommendations available.</div>', unsafe_allow_html=True)
        return

    # 1. Parse static text into structured role objects
    roles = []
    lines = job_roles_text.split("\n")
    current_role = None
    
    # Common skill sets for fallbacks
    SKILL_MAP = {
        "AI": ["PyTorch", "Hugging Face", "LLMs", "LangChain"],
        "ML": ["Scikit-Learn", "Pandas", "DVC", "Feature Engineering"],
        "NLP": ["Transformers", "NLTK", "BERT", "Text Processing"],
        "CV": ["OpenCV", "PyTorch", "YOLO", "Image Processing"],
        "DL": ["Neural Networks", "TensorFlow", "Keras", "GPU Optimization"]
    }

    for line in lines:
        line = line.strip()
        if not line: continue
        
        # Detect Role Title (often bulleted or numbered)
        if (line.startswith("- ") or line.startswith("* ") or (line[0].isdigit() and ". " in line[:4])) and (":" in line or len(line) < 60):
            title = line.split(":")[0].replace("- ", "").replace("* ", "").strip()
            # Intelligent fallbacks for match score, salary, and level
            match_score = 85 if len(roles) == 0 else 75 - (len(roles) * 5)
            salary = "$120k - $160k" if "Senior" in title or "Lead" in title else "$90k - $130k"
            level = "Advanced" if "Senior" in title or "Lead" in title else "Intermediate"
            
            icon = "🧠"
            if "nlp" in title.lower(): icon = "💬"
            elif "vision" in title.lower() or "cv" in title.lower(): icon = "👁️"
            elif "ops" in title.lower() or "engineer" in title.lower(): icon = "⚙️"
            
            current_role = {
                "title": title,
                "icon": icon,
                "match_score": match_score,
                "reason": line.split(":")[1].strip() if ":" in line else f"Excellent alignment with your {title} profile.",
                "skills": SKILL_MAP.get(title.split()[0].upper(), ["Python", "Machine Learning", "Cloud"]),
                "salary": salary,
                "level": level
            }
            roles.append(current_role)

    if not roles:
        # Fallback if parsing fails
        roles = [{
            "title": "AI/ML Engineer", "icon": "🧠", "match_score": 80,
            "reason": "Strong background in Python and neural networks.",
            "skills": ["PyTorch", "FastAPI", "Docker"], "salary": "$110k - $150k", "level": "Intermediate"
        }]

    # 2. Summary Section
    avg_score = sum(r["match_score"] for r in roles) / len(roles)
    
    dashboard_html = f"""<div class="roles-dashboard">
<div class="gap-header-sticky">
<div style="display:flex; align-items:center; gap:1rem;">
<span class="gap-summary-pill" style="background:#1a1a1a; border:1px solid #161616;">
Top 5 Recommendations
</span>
<span class="gap-summary-pill" style="background:#1a1a1a; border:1px solid #161616;">
Avg Match: <span style="color:#C9A84C">{int(avg_score)}%</span>
</span>
</div>
<p style="font-size:12px; color:#666; margin:0;">Personalized roles based on your verified skills and project history.</p>
</div>
<div class="roles-grid">"""

    # 3. Grid Rendering
    for i, role in enumerate(roles):
        is_best = (i == 0)
        card_class = "role-card best-match" if is_best else "role-card"
        score_color = "#38A169" if role["match_score"] >= 80 else "#DD6B20" if role["match_score"] >= 60 else "#E53E3E"
        
        # Clean data to prevent markdown triggers
        title = role['title'].replace("**", "").replace("__", "").strip()
        reason = role['reason'].replace("`", "'").strip()
        
        dashboard_html += f'<div class="{card_class}" role="article" aria-label="Job Recommendation: {title}">'
        if is_best:
            dashboard_html += '<div class="best-match-badge">Best Match</div>'
        
        dashboard_html += f"""<div class="role-header">
<div class="role-title-group">
<h3>{title}</h3>
<span class="role-meta">{role['level']}</span>
</div>
<div class="role-icon" aria-hidden="true">{role['icon']}</div>
</div>
<div class="role-match-score">
<div class="score-value" style="color:{score_color}">{role['match_score']}%</div>
<span class="role-meta">Match Score</span>
</div>
<div class="role-fit-reason" style="margin-top: 12px; font-size: 0.9rem;">
{reason}
</div>
<div class="role-tags" style="margin-top: 16px;">
{''.join([f'<span class="role-tag">{s}</span>' for s in role['skills']])}
</div>
<div class="role-meta-grid" style="margin-top: 16px; display: flex; justify-content: space-between; border-top: 1px solid var(--default-borderColor, #eee); padding-top: 12px;">
<div class="role-meta-item">
<span class="role-meta">Est. Salary</span>
<span style="font-weight: 600; font-size: 0.9rem;">{role['salary']}</span>
</div>
<div class="role-meta-item" style="text-align:right;">
<span class="role-meta">Action</span>
<span style="color:#005eff; cursor:pointer; font-weight: 600; font-size: 0.9rem;">Prepare →</span>
</div>
</div>
</div>"""

    dashboard_html += "</div></div>"
    st.markdown(dashboard_html, unsafe_allow_html=True)

# ── Market Insights Dashboard Component ─────────────────────────────────────────
def render_market_insights_dashboard(market_text: str):
    """Parses and renders the professional Market Insights analytics dashboard."""
    if not market_text:
        st.info("No market insights available.")
        return

    import re

    lines = market_text.split("\n")
    
    # Data structures for parsed content
    salary_data = []
    company_data = []
    trends = []
    
    current_section = None
    
    for line in lines:
        line = line.strip()
        if not line: continue
        
        # Clean URLs from display
        clean_line = re.sub(r'http[s]?://\S+', '', line).strip()
        if not clean_line: continue
        
        # Detect sections by keywords
        lower_line = clean_line.lower()
        
        if any(k in lower_line for k in ['salary', 'compensation', 'pay', 'range']):
            # Parse salary info
            salary_match = re.search(r'\$[\d,]+k?\s*[-–]\s*\$[\d,]+k?', clean_line)
            salary_range = salary_match.group(0) if salary_match else "$90k - $130k"
            company_match = re.search(r'(Google|Microsoft|Amazon|Meta|Apple|OpenAI|Netflix|Tesla|Uber|Airbnb|Startup)', clean_line)
            company_name = company_match.group(1) if company_match else "Tech Corp"
            salary_data.append({
                "company": company_name,
                "range": salary_range,
                "rating": "★★★★☆"
            })
            
        elif any(k in lower_line for k in ['company', 'hiring', 'hires', 'employer']):
            # Parse company hiring info
            company_match = re.search(r'(Google|Microsoft|Amazon|Meta|Apple|OpenAI|Netflix|Tesla|Uber|Airbnb|Startup)', clean_line)
            company_name = company_match.group(1) if company_match else "Tech Industry"
            demand = "High"
            if any(k in lower_line for k in ['low', 'slow', 'decline']):
                demand = "Low"
            elif any(k in lower_line for k in ['moderate', 'steady', 'average']):
                demand = "Medium"
            company_data.append({
                "name": company_name,
                "status": demand,
                "logo": "🏢"
            })
            
        else:
            # Treat as trend/insight
            keywords = ["AI", "ML", "Cloud", "Remote", "Growth", "Demand", "Hiring", "Skill"]
            found_keywords = [kw for kw in keywords if kw.lower() in lower_line]
            if found_keywords or len(clean_line) > 20:
                trends.append({
                    "text": clean_line[:150],
                    "keywords": found_keywords
                })

    # Fallbacks if parsing yields nothing
    if not salary_data:
        salary_data = [
            {"company": "Tech Industry", "range": "$100k - $140k", "rating": "★★★★☆"},
            {"company": "AI Startups", "range": "$120k - $180k", "rating": "★★★★★"},
        ]
    if not company_data:
        company_data = [
            {"name": "Tech Giants", "status": "High", "logo": "🏢"},
            {"name": "AI Startups", "status": "High", "logo": "🚀"},
        ]
    if not trends:
        trends = [
            {"text": "Strong demand for AI/ML skills across major tech companies", "keywords": ["AI", "ML", "Demand"]},
            {"text": "Remote and hybrid work arrangements continue to be standard", "keywords": ["Remote"]},
        ]

    # Calculate summary metrics
    avg_salary = "$95k - $145k"
    top_company = company_data[0]["name"] if company_data else "Tech Industry"
    overall_demand = "High"
    
    st.markdown("""
    <div class="market-dashboard">
        <div class="market-summary-grid">
            <div class="market-summary-card">
                <div class="market-summary-icon">💰</div>
                <div class="market-summary-value">""" + avg_salary + """</div>
                <div class="market-summary-label">Avg Salary Range</div>
            </div>
            <div class="market-summary-card">
                <div class="market-summary-icon">🏢</div>
                <div class="market-summary-value">""" + top_company + """</div>
                <div class="market-summary-label">Top Hiring</div>
            </div>
            <div class="market-summary-card">
                <div class="market-summary-icon">📈</div>
                <div class="market-summary-value" style="color:#38A169;">""" + overall_demand + """</div>
                <div class="market-summary-label">Market Demand</div>
            </div>
        </div>
    """, unsafe_allow_html=True)

    salary_html = """<div class="market-section">
<div class="market-section-title">💰 Salary Insights</div>
<div class="market-cards-grid">"""
    
    for sal in salary_data:
        bar_width = 60 + (salary_data.index(sal) * 15)
        salary_html += f"""<div class="market-card">
<div class="market-card-header">
<span class="market-card-title">{sal['company']}</span>
<span style="color:#C9A84C;">{sal['rating']}</span>
</div>
<div class="market-salary-bar">
<div class="market-salary-fill" style="width:{bar_width}%;"></div>
</div>
<div class="market-meta">{sal['range']}</div>
</div>"""
    
    salary_html += "</div></div>"
    st.markdown(salary_html, unsafe_allow_html=True)

    # Top Companies Section
    company_html = """<div class="market-section">
<div class="market-section-title">🏢 Top Companies</div>
<div class="market-cards-grid">"""
    
    for comp in company_data:
        demand_class = f"demand-{comp['status'].lower()}"
        company_html += f"""<div class="market-card">
<div class="market-card-header">
<span style="font-size:20px;">{comp['logo']}</span>
<span class="market-card-title">{comp['name']}</span>
<span class="market-demand-badge {demand_class}">{comp['status']}</span>
</div>
</div>"""
    
    company_html += "</div></div>"
    st.markdown(company_html, unsafe_allow_html=True)

    # Hiring Trends Section
    trends_html = """<div class="market-section">
<div class="market-section-title">📈 Hiring Trends</div>
<ul class="market-trends-list">"""
    
    for trend in trends:
        keyword_spans = " ".join([f'<span class="trend-keyword">{kw}</span>' for kw in trend["keywords"]])
        trends_html += f"<li>{keyword_spans} {trend['text']}</li>"
    
    trends_html += "</ul></div></div>"
    st.markdown(trends_html, unsafe_allow_html=True)

# ── Learning Roadmap Dashboard Component ─────────────────────────────────────
def render_learning_roadmap_dashboard(roadmap_text: str):
    """Parses and renders the interactive Learning Roadmap timeline."""
    if not roadmap_text:
        st.info("No roadmap data available.")
        return

    # 1. Parse static text into structured week blocks
    weeks = []
    lines = roadmap_text.split("\n")
    current_week = None
    
    for line in lines:
        line = line.strip()
        if not line: continue
        
        # Detect Week header (e.g., "Week 1-2: ...", "Week 3: ...")
        if line.lower().startswith("week") and ":" in line:
            title_parts = line.split(":", 1)
            week_label = title_parts[0].strip()
            week_topic = title_parts[1].strip()
            
            # Intelligent fallbacks for hours and difficulty
            hours = 10 if "fundamental" in week_topic.lower() else 15
            difficulty = "Medium"
            if any(w in week_topic.lower() for w in ["advanced", "deep", "complex"]): difficulty = "Hard"
            elif any(w in week_topic.lower() for w in ["intro", "basic", "setup"]): difficulty = "Easy"
            
            current_week = {
                "id": week_label.replace(" ", "_").lower(),
                "label": week_label,
                "topic": week_topic,
                "hours": hours,
                "difficulty": difficulty,
                "tasks": [],
                "outcome": f"Mastery of {week_topic}",
                "icon": "🧠" if "ml" in week_topic.lower() else "⚙️" if "ops" in week_topic.lower() else "📘"
            }
            weeks.append(current_week)
        elif current_week and (line.startswith("-") or line.startswith("*") or (line[0].isdigit() and "." in line[:3])):
            task_text = line.lstrip("-*0123456789. ").strip()
            if task_text:
                current_week["tasks"].append(task_text)

    if not weeks:
        # Fallback if parsing fails
        weeks = [{
            "id": "week_1", "label": "Week 1", "topic": "Getting Started",
            "hours": 5, "difficulty": "Easy", "tasks": ["Review gap analysis", "Set up environment"],
            "outcome": "Ready for deep learning", "icon": "🚀"
        }]

    # 2. Summary Section
    total_weeks = len(weeks) * 2 # Approximating
    total_hours = sum(w["hours"] for w in weeks)
    
    # Track task completion in session state
    if "completed_tasks" not in st.session_state:
        st.session_state.completed_tasks = {}
        
    all_tasks_count = sum(len(w["tasks"]) for w in weeks)
    completed_count = sum(1 for t_id, done in st.session_state.completed_tasks.items() if done)
    completion_pct = int((completed_count / all_tasks_count * 100)) if all_tasks_count > 0 else 0
    
    st.markdown(f"""
    <div class="roadmap-dashboard">
        <div class="roadmap-summary">
            <div><div class="stat-label">Total Duration</div><div class="stat-value">{total_weeks}<span class="stat-unit">weeks</span></div></div>
            <div><div class="stat-label">Study Load</div><div class="stat-value">{total_hours}<span class="stat-unit">hours</span></div></div>
            <div><div class="stat-label">Completion</div><div class="stat-value">{completion_pct}<span class="stat-unit">%</span></div></div>
            <div><div class="stat-label">Current Status</div><div class="stat-badge badge-teal">{"In Progress" if completion_pct > 0 else "Ready to start"}</div></div>
        </div>
        <div class="roadmap-timeline">
    """, unsafe_allow_html=True)

    # 3. Timeline Rendering
    for i, week in enumerate(weeks):
        # Calculate week progress
        week_tasks = week["tasks"]
        week_completed = sum(1 for j in range(len(week_tasks)) if st.session_state.completed_tasks.get(f"{week['id']}_{j}"))
        week_progress = int((week_completed / len(week_tasks) * 100)) if week_tasks else 0
        
        # Icon and color logic
        status_color = "#38A169" if week_progress == 100 else "#DD6B20" if week_progress > 0 else "#E53E3E"
        
        with st.container(border=True):
            st.markdown(f"""<div class="roadmap-week-title">
<span>{week['icon']} {week['label']}: {week['topic']}</span>
<span style="color:{status_color}; font-size:14px;">{week_progress}%</span>
</div>
<div class="roadmap-meta">
<div class="roadmap-meta-item">⏱️ {week['hours']}h</div>
<div class="roadmap-meta-item">📊 {week['difficulty']}</div>
<div class="roadmap-meta-item">🎯 Goal: {week['outcome']}</div>
</div>""", unsafe_allow_html=True)
            
            # Interactive Checkboxes
            for idx, task in enumerate(week["tasks"]):
                task_id = f"{week['id']}_{idx}"
                is_done = st.checkbox(task, key=task_id, value=st.session_state.completed_tasks.get(task_id, False))
                if is_done != st.session_state.completed_tasks.get(task_id):
                    st.session_state.completed_tasks[task_id] = is_done
                    st.rerun()
            
            st.markdown("""<div class="roadmap-btn-group">
<button class="gap-tag" style="border-color:#555; color:#888;">View Resources</button>
<button class="gap-tag" style="background:#C9A84C; color:#000; border:none;">Continue</button>
</div>""", unsafe_allow_html=True)

    st.markdown("</div></div>", unsafe_allow_html=True)

# ── Main Content Area ─────────────────────────────────────────────────────────

# Top Bar
col_title, col_action = st.columns([3, 1])
with col_title:
    st.markdown(f"""<div class="topbar">
<div class="topbar-title">
<h1>{st.session_state.page}</h1>
<p class="topbar-subtitle">{"Analysis complete · " + st.session_state.analysis_date if has_result else "Awaiting resume upload"}</p>
</div>
</div>""", unsafe_allow_html=True)

with col_action:
    if st.button("↑ New Resume", type="primary", use_container_width=True):
        st.session_state.show_upload = True
        st.session_state.result = None
        st.session_state.current_analysis_id = None
        st.rerun()

# Resume Upload Logic
if st.session_state.show_upload:
    with st.container():
        st.markdown('<div class="content-card">', unsafe_allow_html=True)
        st.subheader("Upload New Resume")
        uploaded_file = st.file_uploader("Drop resume here (PDF, DOCX, TXT)", type=["pdf", "docx", "txt"])
        c1, c2 = st.columns(2)
        with c1:
            name_input = st.text_input("Full Name", placeholder="e.g. Uday Kumar G")
        with c2:
            role_input = st.text_input("Target Role", placeholder="e.g. AI Engineer")
            
        if st.button("Run Analysis", type="primary", use_container_width=True):
            if uploaded_file and role_input:
                try:
                    with st.status("Analyzing...", expanded=True) as status:
                        file_bytes = uploaded_file.getvalue()
                        resume_text = parse_resume(uploaded_file.name, file_bytes)
                        with st.spinner("🤖 AI agents analyzing your career..."):
                            result = orchestrator.analyze(resume_text, role_input)

                        status.update(label="Analysis Complete ✅", state="complete")
                        
                        # Set metadata
                        result.resume_name = uploaded_file.name
                        result.target_role = role_input
                        result.match_score = 74 # Mocked for UI
                        
                        # Save and Notify
                        json_path, pdf_path = report_service.save_reports(result)
                        try:
                            notifier.send_message(f"Analysis complete for {name_input} - {role_input}")
                        except: pass
                        
                        st.session_state.result = result
                        st.session_state.user_name = name_input or "User"
                        st.session_state.target_role = role_input
                        st.session_state.analysis_date = datetime.utcnow().strftime("%B %d, %Y")
                        st.session_state.current_analysis_id = json_path.stem.replace("analysis_", "")
                        st.session_state.show_upload = False
                        status.update(label="Analysis Successful", state="complete")
                        st.rerun()
                except Exception as e:
                    st.error(f"Error: {str(e)}")
            else:
                st.warning("Please provide both resume and target role.")
        st.markdown('</div>', unsafe_allow_html=True)

# Dashboard Content
# ── Dashboard Content ─────────────────────────────────────────

if has_result:
    res = st.session_state.result

    # 🧠 AI Decision Summary (NEW - PRODUCT LEVEL)
    st.markdown(f"""
    <div class="content-card">
        <div class="card-header">
            <span class="card-title">🧠 AI Decision Summary</span>
        </div>
        <p style="color:#bbb; font-size:14px;">
        Based on your profile, you have a <b>{res.match_score}% match score</b>.
        The system suggests focusing on <b>skill improvement</b> to reach 
        <b>{res.target_role}</b> level.
        </p>
    </div>
    """, unsafe_allow_html=True)

    # ───────────────────────────────

    if st.session_state.page == "Overview":
        s1, s2, s3, s4 = st.columns(4)

        with s1:
            draw_stat_card("Match Score", f"{res.match_score}", "%", "Moderate fit", "badge-amber")
        with s2:
            draw_stat_card("Skill Gaps", "4", "", "Action needed", "badge-red")
        with s3:
            draw_stat_card("Top Roles", "5", "", "Recommended", "badge-teal")
        with s4:
            draw_stat_card("Roadmap", "12", "wk", "Ready to start", "badge-green")

        st.markdown("<br>", unsafe_allow_html=True)

        col1, col2, col3 = st.columns(3)

        with col1:
            st.success("✔ Strong in Python & ML")
        with col2:
            st.warning("⚠ Needs Cloud & MLOps")
        with col3:
            st.info("📈 High demand role")

    # ───────────────────────────────

    elif st.session_state.page == "Skill Gaps":
        render_skill_gap_dashboard(res.skill_gaps)

    # ───────────────────────────────

    elif st.session_state.page == "Roadmap":
        render_learning_roadmap_dashboard(res.learning_roadmap)

    # ───────────────────────────────

    elif st.session_state.page == "Job Roles":
        # ✅ FIXED
        render_job_roles_dashboard(res.job_roles)

    # ───────────────────────────────

    elif st.session_state.page == "Market Insights":
        # ✅ FIXED
        render_market_insights_dashboard(res.market_insights)

    # ───────────────────────────────

    elif st.session_state.page == "Interview Prep":
        st.markdown(f"""
        <div class="content-card">
            <div class="card-header">
                <span class="card-title">🎯 Interview Preparation</span>
            </div>
            <div class="result-text">
                {res.interview_prep}
            </div>
        </div>
        """, unsafe_allow_html=True)

# ───────────────────────────────

elif not st.session_state.show_upload:
    st.markdown("""
    <div class="content-card" style="text-align:center;">
        <h3>🚀 Start Your Career Analysis</h3>
        <p style="color:#666;">Upload your resume to get AI-powered insights</p>
    </div>
    """, unsafe_allow_html=True)