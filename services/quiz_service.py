"""
quiz_service.py — AI writes MCQ quizzes (Structured Output)
-----------------------------------------------------------
Problem: an LLM normally replies with free text. But our app needs
exact pieces: the question, 4 options, and which one is correct.

Solution: we describe the shape with Pydantic classes and use
    llm.with_structured_output(Quiz)
Analogy: instead of "write about yourself", we hand the AI a FORM
with fixed boxes. It must fill every box, so we get clean data back.

NEW in Phase 3: questions can come from the teacher's notes (RAG).
"""

from langchain_core.prompts import ChatPromptTemplate
from pydantic import BaseModel, Field

from services.llm import get_llm
from services.notes_service import chunks_to_text, search_notes

LETTERS = ["A", "B", "C", "D"]


# ---------- The "form" the AI must fill ------------------------------------
class Question(BaseModel):
    question: str = Field(description="The question text")
    options: list[str] = Field(description="Exactly 4 answer choices, without letters")
    answer: str = Field(description="Letter of the correct option: A, B, C or D")
    explanation: str = Field(description="One short sentence explaining the answer")


class Quiz(BaseModel):
    title: str = Field(description="A short title for the quiz")
    questions: list[Question]


QUIZ_PROMPT = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            "You are an expert teacher who writes clear multiple-choice quizzes for "
            "{grade} students. Every question has exactly 4 options and one correct answer.",
        ),
        (
            "human",
            "Create a {difficulty} quiz with {num_questions} questions on the topic: {topic}\n\n"
            "Use these class notes as the main source (may be empty):\n{notes}",
        ),
    ]
)


def generate_quiz(topic, num_questions=5, difficulty="medium", grade="Grade 8", use_notes=False):
    """Returns a Quiz object: quiz.title, quiz.questions[0].options, ..."""
    notes = chunks_to_text(search_notes(topic)) if use_notes else ""

    # method="json_schema" makes Groq force the reply to match our form exactly
    chain = QUIZ_PROMPT | get_llm().with_structured_output(Quiz, method="json_schema")
    return chain.invoke(
        {
            "topic": topic,
            "num_questions": num_questions,
            "difficulty": difficulty,
            "grade": grade,
            "notes": notes or "(no notes)",
        }
    )


def correct_option(question):
    """Turn the answer letter ("B") into the option text."""
    letter = question.answer.strip().rstrip(")").upper()  # "b)" -> "B"
    if letter in LETTERS and LETTERS.index(letter) < len(question.options):
        return question.options[LETTERS.index(letter)]
    return question.answer  # the AI wrote the answer text instead of a letter


def quiz_to_text(quiz, with_answers=True):
    """Turn the quiz into plain text for downloading and printing."""
    lines = [quiz.title, "=" * len(quiz.title), ""]
    for number, q in enumerate(quiz.questions, start=1):
        lines.append(f"Q{number}. {q.question}")
        for letter, option in zip(LETTERS, q.options):
            lines.append(f"   {letter}) {option}")
        if with_answers:
            lines.append(f"   Answer: {q.answer} — {q.explanation}")
        lines.append("")
    return "\n".join(lines)
