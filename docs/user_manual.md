# User Manual

## How to Use
1. Open the web app (`streamlit run app.py`).
2. Upload your resume (`PDF`, `DOCX`, or `TXT`, max 5MB).
3. Enter your target job role.
4. Click **Analyze**.
5. Review results in collapsible sections:
   - Resume Summary
   - Job Roles
   - Companies Hiring
   - Skill Gaps
   - Learning Roadmap

## Extra Outputs
- JSON and PDF reports are saved to `outputs/`.
- Telegram receives a concise summary plus report files.

## Error Handling
- Unsupported file type: upload only PDF, DOCX, or TXT.
- Large file: reduce file below 5MB.
- API errors: verify `.env` keys and internet connectivity.
