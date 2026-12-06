# Testing report

Run: `python tests/test_app.py` (uses a temporary database, your real data is never touched).

**Result when this report was written: 54 of 54 checks passed.**

## What was tested for real
- **Database and services**: sample data, add / delete students, marks (saving twice updates, marks above total refused), attendance (update, invalid status refused), attendance summary, analytics and risk numbers.
- **Agent tools**: all 7 tools run against the real database (including `mark_attendance` writing a record and refusing an unknown student).
- **RAG pipeline code**: save note → split → build FAISS index → search → empty file refused. A *fake* embedding model was used instead of the real one.
- **Every page, with real button clicks (Streamlit AppTest)**: Dashboard, Students (add, duplicate, empty form, search, save marks, delete), Attendance (summary cards, save), Quiz, Assignment, Class Notes, AI Assistant (suggestion button, typed message, clear chat).
- **Messages**: with no key, each AI page shows a friendly message. When the AI call really fails, the page shows a short friendly message with no traceback, and the full error is written to `logs/app.log`.

## What was NOT tested
- **Live Groq answers** (needs internet and a real API key). For page tests, the AI answer was replaced with a fixed answer, so the *page* is tested but not the quality of the AI's text.
- **The real embedding model** (`all-MiniLM-L6-v2`) download and its answers. This needs internet.
- **PDF upload** with the real notes pipeline. Only TXT was used.
- **Looks on a phone or in other browsers.** Screenshots were taken in desktop Chrome at 1440 px.
- The **Quiz, Assignment, Class Notes and AI Assistant pages with a real key** have not been seen visually.

Please run these once yourself with your own key before the demonstration.
