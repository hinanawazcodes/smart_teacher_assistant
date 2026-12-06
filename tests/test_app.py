"""
Automated checks for Smart Teacher Assistant
--------------------------------------------
Run from the project folder with:   python tests/test_app.py

What is tested FOR REAL: the database, students, marks, attendance, analytics,
the agent tools, the RAG pipeline (with a fake embedding model) and every page
of the app (using Streamlit's AppTest, which clicks the real buttons).

What is NOT tested here: live calls to Groq (needs internet + your API key)
and the real embedding model download. For those, the AI answer is replaced
by a fixed answer so that the PAGE can still be checked.
"""

import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import config  # noqa: E402

# ---- Work in a temporary folder, so the teacher's real data is never touched --
TMP = Path(tempfile.mkdtemp())
config.DATABASE_PATH = TMP / "school.db"
config.NOTES_DIR = TMP / "notes"
config.VECTOR_STORE_DIR = TMP / "vector_store"
config.GROQ_API_KEY = ""

from langchain_core.embeddings import DeterministicFakeEmbedding  # noqa: E402
from streamlit.testing.v1 import AppTest  # noqa: E402

from services import (agent_service, analytics_service, attendance_service,  # noqa: E402
                      notes_service, student_service)
from services.database import create_tables  # noqa: E402
from services.quiz_service import Question, Quiz  # noqa: E402
from services.sample_data import load_sample_data  # noqa: E402

RESULTS = []


def check(name, condition, detail=""):
    RESULTS.append((name, bool(condition), detail))
    print(("PASS  " if condition else "FAIL  ") + name + (f"   [{detail}]" if detail and not condition else ""))


def button(at, label):
    found = [b for b in at.button if b.label == label]
    assert found, f"button '{label}' not found. Buttons: {[b.label for b in at.button]}"
    return found[0]


def open_page(path, key="app"):
    at = AppTest.from_file(str(ROOT / "Home.py"), default_timeout=60)
    at.run()
    if path != "views/dashboard.py":
        at.switch_page(path).run()
    return at


def no_error(at):
    return not at.exception and not at.error


create_tables()

# =================== 1. Services (real code, real database) ===================
check("Sample data loads 8 students", load_sample_data() == 8)
check("Sample data is not loaded twice", load_sample_data() == 0)
students = student_service.get_all_students()
check("Students table has 8 rows", len(students) == 8)

student_service.add_student("R100", "Test Student", "Grade 8-A", "t@example.com")
check("add_student works", student_service.find_student("R100") is not None)
student_service.add_result("R100", "math", 80, 100)
student_service.add_result("R100", "Math", 90, 100)
res = student_service.get_results("R100")
check("Saving marks twice updates (no duplicate row)", len(res) == 1 and res.iloc[0]["marks"] == 90)
try:
    student_service.add_result("R100", "Math", 120, 100)
    check("Marks above total are refused", False)
except ValueError:
    check("Marks above total are refused", True)

attendance_service.mark_attendance("R100", "Absent", "2026-01-05")
attendance_service.mark_attendance("R100", "Present", "2026-01-05")
sheet = attendance_service.get_attendance_by_date("2026-01-05")
check("Marking attendance again updates it", sheet[sheet.roll_no == "R100"].iloc[0]["status"] == "Present")
try:
    attendance_service.mark_attendance("R100", "Late", "2026-01-05")
    check("Invalid attendance status is refused", False)
except ValueError:
    check("Invalid attendance status is refused", True)

summary = attendance_service.get_attendance_summary()
check("Attendance summary has a % column", "attendance_%" in summary.columns and len(summary) == 9)
overview = analytics_service.get_student_overview()
check("Analytics overview works", len(overview) == 9 and "risk_reason" in overview.columns)
check("Class summary has 4 numbers", set(analytics_service.get_class_summary(overview)) ==
      {"students", "class_attendance", "class_average_marks", "at_risk"})

student_service.delete_student("R100")
check("delete_student removes the student and their records",
      student_service.find_student("R100") is None and student_service.get_results("R100").empty)

# =================== 2. Agent tools (the real functions the AI calls) ==========
check("Agent has 7 tools", len(agent_service.TOOLS) == 7)
check("Tool: list_students", "R001" in agent_service.list_students.invoke({}))
check("Tool: get_student_results", "Math" in agent_service.get_student_results.invoke({"roll_no": "R001"}))
check("Tool: get_attendance_summary", "attendance_%" in agent_service.get_attendance_summary.invoke({}))
out = agent_service.mark_attendance.invoke({"roll_no": "R005", "status": "Absent", "on_date": "2026-01-06"})
check("Tool: mark_attendance writes to the database", "Marked R005" in out and
      attendance_service.get_attendance_by_date("2026-01-06").set_index("roll_no").loc["R005", "status"] == "Absent")
check("Tool: mark_attendance refuses unknown student",
      "does not exist" in agent_service.mark_attendance.invoke({"roll_no": "R999", "status": "Present", "on_date": "2026-01-06"}))

# =================== 3. RAG pipeline (fake embeddings: no download) ============
with patch("services.notes_service.get_embeddings", lambda: DeterministicFakeEmbedding(size=64)):
    notes_service.add_note_file(config.SAMPLE_NOTES_FILE.name, config.SAMPLE_NOTES_FILE.read_bytes())
    check("Notes: file is saved and listed", notes_service.list_note_files() == ["photosynthesis.txt"])
    chunks = notes_service.build_index()
    check("Notes: split + store builds an index", chunks > 0 and notes_service.notes_ready(), f"chunks={chunks}")
    found = notes_service.search_notes("What do plants need?")
    check("Notes: search returns TOP_K passages", len(found) == config.TOP_K)
    try:
        notes_service.add_note_file("empty.txt", b"   ")
        check("Notes: empty file is refused", False)
    except ValueError:
        check("Notes: empty file is refused and removed", "empty.txt" not in notes_service.list_note_files())

# =================== 4. Every page in the real app =============================
at = open_page("views/dashboard.py")
check("Dashboard opens without errors", no_error(at))
check("Dashboard shows the cards and charts", len(at.markdown) > 10)

at = open_page("views/students.py")
check("Students page opens", no_error(at))
at.text_input[1].set_value("R200")  # first text_input is the search box
at.run()
# Add student form
labels = {t.label: t for t in at.text_input}
labels["Roll number"].set_value("R200")
labels["Full name"].set_value("Page Test")
button(at, "Save student").click()
at.run()
check("Students page: Add student button saves", student_service.find_student("R200") is not None and no_error(at))
labels = {t.label: t for t in at.text_input}
labels["Roll number"].set_value("R200")
labels["Full name"].set_value("Duplicate")
button(at, "Save student").click()
at.run()
check("Students page: duplicate roll number shows a friendly error",
      any("already exists" in e.value for e in at.error) and not at.exception)
labels = {t.label: t for t in at.text_input}
labels["Roll number"].set_value("")
button(at, "Save student").click()
at.run()
check("Students page: empty form shows a friendly error", any("required" in e.value for e in at.error))
# search
[t for t in at.text_input if t.label == "Search"][0].set_value("page test")
at.run()
check("Students page: search filters the list", any("Showing 1 of" in c.value for c in at.caption), 
      str([c.value for c in at.caption]))
# marks
button(at, "Save marks").click()
at.run()
check("Students page: Save marks button saves", not student_service.get_results("R001").empty and no_error(at))
# delete
[s for s in at.selectbox if s.label == "Student to delete"][0].set_value("R200")
at.run()
button(at, "Delete student").click()
at.run()
check("Students page: Delete student button deletes", student_service.find_student("R200") is None and no_error(at))

at = open_page("views/attendance.py")
check("Attendance page opens", no_error(at))
check("Attendance page: Present/Absent/Leave/Not marked cards shown", len([m for m in at.markdown if "stat-card" in m.value]) >= 4)
button(at, "Save attendance").click()
at.run()
check("Attendance page: Save attendance button saves",
      any("Attendance saved" in s.value for s in at.success) and no_error(at))

# --- AI pages WITHOUT a key: friendly message, no crash
for name, path in [("Quiz Generator", "views/quiz_generator.py"), ("Assignment Generator", "views/assignment_generator.py"),
                   ("AI Assistant", "views/ai_assistant.py")]:
    at = open_page(path)
    check(f"{name}: shows 'AI not connected' message when there is no key",
          any("not connected" in w.value for w in at.warning) and not at.exception)

# --- AI pages WITH a (fake) key. The AI answer itself is replaced by a fixed one.
config.GROQ_API_KEY = "gsk_fake_key_for_testing"
fake_quiz = Quiz(title="Photosynthesis Quiz", questions=[
    Question(question="What do plants release?", options=["Oxygen", "Helium", "Neon", "Argon"], answer="A",
             explanation="Plants release oxygen.")])

with patch("services.quiz_service.generate_quiz", return_value=fake_quiz):
    at = open_page("views/quiz_generator.py")
    check("Quiz page opens with a key", no_error(at))
    [t for t in at.text_input if t.label == "Topic"][0].set_value("Photosynthesis")
    button(at, "Generate quiz").click()
    at.run()
    check("Quiz page: Generate quiz shows the quiz", any(s.value == "Photosynthesis Quiz" for s in at.subheader) and no_error(at))
    at.radio[0].set_value("Oxygen")
    at.run()
    check("Quiz page: correct answer is recognised", any("Correct" in s.value for s in at.success))
    button(at, "Clear quiz").click()
    at.run()
    check("Quiz page: Clear quiz button clears it", not any(s.value == "Photosynthesis Quiz" for s in at.subheader))

# a real failure (no internet / bad key) must give a friendly message and write the real error to the log
log_file = config.APP_DIR / "logs" / "app.log"
before = log_file.stat().st_size if log_file.exists() else 0
at = open_page("views/quiz_generator.py")
[t for t in at.text_input if t.label == "Topic"][0].set_value("Photosynthesis")
button(at, "Generate quiz").click()
at.run()
shown = " ".join(e.value for e in at.error)
check("Real AI failure: friendly message, no traceback on the page",
      "couldn't create the quiz" in shown and "Traceback" not in shown and not at.exception, shown[:200])
after = log_file.stat().st_size if log_file.exists() else 0
check("Real AI failure: technical error is written to logs/app.log", after > before)

with patch("services.assignment_service.generate_assignment", return_value="# Homework\n1. Explain photosynthesis."):
    at = open_page("views/assignment_generator.py")
    [t for t in at.text_input if t.label == "Topic"][0].set_value("Photosynthesis")
    button(at, "Generate assignment").click()
    at.run()
    check("Assignment page: Generate assignment shows the result", any("Homework" in m.value for m in at.markdown) and no_error(at))
    button(at, "Clear assignment").click()
    at.run()
    check("Assignment page: Clear assignment button clears it", not any("Homework" in m.value for m in at.markdown))

with patch("services.agent_service.ask_agent", return_value="R003 and R007 were absent today."):
    at = open_page("views/ai_assistant.py")
    check("AI Assistant opens with suggestion buttons", len([b for b in at.button if "absent" in b.label.lower()]) >= 1 and no_error(at))
    button(at, "Who was absent today?").click()
    at.run()
    texts = [m.value for m in at.chat_message[0].markdown] + [m.value for m in at.chat_message[1].markdown]
    check("AI Assistant: a suggestion button sends the question and shows the answer",
          "Who was absent today?" in texts and "R003 and R007 were absent today." in texts and no_error(at), str(texts))
    at.chat_input[0].set_value("Show Ali Raza's marks").run()
    check("AI Assistant: typed message gets an answer", len(at.chat_message) == 4 and no_error(at))
    button(at, "Clear chat").click()
    at.run()
    check("AI Assistant: Clear chat button clears the chat", len(at.chat_message) == 0)

with patch("services.agent_service.ask_agent", side_effect=RuntimeError("secret internal failure")):
    at = open_page("views/ai_assistant.py")
    at.chat_input[0].set_value("hello").run()
    reply = " ".join(m.value for m in at.chat_message[1].markdown)
    check("AI Assistant: on failure the chat shows a friendly sentence (no internal error text)",
          "couldn't complete" in reply and "secret internal failure" not in reply and not at.exception, reply)

with patch("services.notes_service.get_embeddings", lambda: DeterministicFakeEmbedding(size=64)), \
     patch("services.notes_service.answer_from_notes", return_value=("Plants need light, water and CO2.", found)):
    notes_service.delete_all_notes()
    at = open_page("views/class_notes.py")
    check("Class Notes page opens (empty state)", no_error(at))
    button(at, "Use sample notes (Photosynthesis)").click()
    at.run()
    check("Class Notes: sample notes button adds and indexes the notes",
          notes_service.list_note_files() == ["photosynthesis.txt"] and any("ready" in s.value for s in at.success) and no_error(at))
    [t for t in at.text_input if t.label == "Question"][0].set_value("What do plants need?")
    at.run()
    button(at, "Ask").click()
    at.run()
    check("Class Notes: Ask button shows an answer", any("Plants need light" in m.value for m in at.markdown) and no_error(at))
    button(at, "Delete all notes").click()
    at.run()
    check("Class Notes: Delete all notes button works", notes_service.list_note_files() == [])

# ---------------------------------------------------------------------------
failed = [r for r in RESULTS if not r[1]]
print(f"\n{len(RESULTS) - len(failed)} of {len(RESULTS)} checks passed.")
sys.exit(1 if failed else 0)
