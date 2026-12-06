"""
agent_service.py — the AI Assistant (Agent = LLM + Tools)
---------------------------------------------------------
Analogy: the LLM is a smart MANAGER who cannot touch the computer.
TOOLS are its helpers: "you check attendance", "you search the notes".

The agent loop (LangChain's create_agent runs it for us):
    1. Teacher asks:   "Who was absent today?"
    2. LLM decides:    "I need the get_attendance_on_date tool"
    3. Tool runs:      our normal Python function returns real data
    4. LLM answers:    a friendly reply that uses that data

A tool is a normal function + the @tool decorator.
The DOCSTRING matters: the LLM reads it to decide WHEN to use the tool.
"""

from datetime import date

from langchain.agents import create_agent
from langchain.tools import tool

from services import attendance_service
from services import notes_service
from services import student_service
from services.llm import get_llm


# ---------- Tools (each one reuses a function we already wrote) ------------
@tool
def list_students() -> str:
    """List all students with roll number, name, class and email."""
    df = student_service.get_all_students()
    return "No students found." if df.empty else df.to_string(index=False)


@tool
def get_student_results(roll_no: str) -> str:
    """Get one student's marks in every subject. Input: a roll number like 'R001'."""
    df = student_service.get_results(roll_no)
    return f"No results for {roll_no}." if df.empty else df.to_string(index=False)


@tool
def get_all_results() -> str:
    """Get the marks of ALL students in all subjects (use this to compare students)."""
    df = student_service.get_results()
    return "No results saved yet." if df.empty else df.to_string(index=False)


@tool
def get_attendance_on_date(on_date: str) -> str:
    """Get every student's attendance status on one date. Date format: YYYY-MM-DD."""
    df = attendance_service.get_attendance_by_date(on_date)
    return "No students found." if df.empty else df.to_string(index=False)


@tool
def get_attendance_summary() -> str:
    """Get attendance %, present days and absent days for every student."""
    return attendance_service.get_attendance_summary().to_string(index=False)


@tool
def mark_attendance(roll_no: str, status: str, on_date: str) -> str:
    """Mark one student's attendance. status: Present, Absent or Leave. on_date: YYYY-MM-DD."""
    if student_service.find_student(roll_no) is None:
        return f"Student {roll_no} does not exist."
    try:
        attendance_service.mark_attendance(roll_no, status, on_date)
    except ValueError as error:
        return str(error)
    return f"Marked {roll_no} as {status} on {on_date}."


@tool
def search_class_notes(query: str) -> str:
    """Search the teacher's uploaded class notes and return the most relevant passages."""
    chunks = notes_service.search_notes(query)
    return notes_service.chunks_to_text(chunks) if chunks else "No notes uploaded yet."


TOOLS = [
    list_students,
    get_student_results,
    get_all_results,
    get_attendance_on_date,
    get_attendance_summary,
    mark_attendance,
    search_class_notes,
]


def ask_agent(chat_history):
    """chat_history = [{"role": "user", "content": "..."}, {"role": "assistant", ...}]
    We send the whole history so the agent remembers the conversation."""
    agent = create_agent(
        model=get_llm(),
        tools=TOOLS,
        system_prompt=(
            "You are a Smart Teacher Assistant. You help the teacher with students, "
            "attendance, marks and class notes. ALWAYS use the tools to get real data; "
            "never invent names, marks or attendance. Keep answers short and clear, and "
            "use tables or bullet points for lists. "
            f"Today's date is {date.today().isoformat()}."
        ),
    )
    result = agent.invoke({"messages": chat_history})
    return result["messages"][-1].text  # the last message is the final answer
