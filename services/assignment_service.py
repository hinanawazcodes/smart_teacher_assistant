"""
assignment_service.py — AI writes assignments (Prompt Template + Chain)
---------------------------------------------------------------------
A PROMPT TEMPLATE is a fill-in-the-blanks letter:
    "Create a {assignment_type} for {grade} students on: {topic}"
We fill the {blanks} with what the teacher typed in the form.

A CHAIN connects steps with the | symbol (like a pipe):
    prompt  ->  LLM  ->  output parser (gives us plain text)

NEW in Phase 3: the assignment can be based on the teacher's notes (RAG).
"""

from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate

from services.llm import get_llm
from services.notes_service import chunks_to_text, search_notes

ASSIGNMENT_TYPES = ["Homework", "Short-answer questions", "Essay", "Project", "Worksheet"]

ASSIGNMENT_PROMPT = ChatPromptTemplate.from_messages(
    [
        # "system" = the AI's job description
        (
            "system",
            "You are an experienced school teacher. Write assignments that are clear, "
            "age-appropriate and ready to give to students. Use Markdown formatting.",
        ),
        # "human" = the actual request, with {blanks} to fill in
        (
            "human",
            "Create a {assignment_type} assignment for {grade} students on: {topic}\n"
            "Number of tasks/questions: {num_tasks}\n"
            "Extra instructions from the teacher: {instructions}\n\n"
            "Include these sections:\n"
            "1. Title and learning objectives\n"
            "2. Instructions for students\n"
            "3. The tasks/questions (numbered, with marks for each)\n"
            "4. A marking rubric for the teacher\n\n"
            "Base the content on these class notes when they are relevant (may be empty):\n"
            "{notes}",
        ),
    ]
)


def generate_assignment(topic, assignment_type="Homework", grade="Grade 8",
                        num_tasks=5, instructions="", use_notes=False):
    """Returns the assignment as Markdown text."""
    notes = chunks_to_text(search_notes(topic)) if use_notes else ""

    chain = ASSIGNMENT_PROMPT | get_llm() | StrOutputParser()
    return chain.invoke(
        {
            "topic": topic,
            "assignment_type": assignment_type,
            "grade": grade,
            "num_tasks": num_tasks,
            "instructions": instructions or "None",
            "notes": notes or "(no notes)",
        }
    )
