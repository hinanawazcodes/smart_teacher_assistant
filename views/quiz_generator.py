"""Quiz Generator — the AI writes multiple-choice quizzes."""

import streamlit as st

from services.llm import is_api_key_set
from services.notes_service import notes_ready
from services.quiz_service import correct_option, generate_quiz, quiz_to_text
from ui import theme
from ui.feedback import AI_NOT_CONNECTED, show_error

theme.page_header("quiz", "Quiz Generator", "Create a multiple-choice quiz on any topic in seconds.")

if not is_api_key_set():
    st.warning(AI_NOT_CONNECTED, icon=":material/key:")
    st.stop()

# ---------- 1. The form -----------------------------------------------------
with st.form("quiz_form"):
    topic = st.text_input("Topic", placeholder="Photosynthesis")
    col1, col2, col3 = st.columns(3)
    num_questions = col1.slider("Number of questions", 3, 100, 5)
    difficulty = col2.selectbox("Difficulty", ["easy", "medium", "hard"], index=1)
    grade = col3.text_input("Grade", value="Grade 8")
    use_notes = st.checkbox(
        "Use my class notes",
        value=notes_ready(),
        disabled=not notes_ready(),
        help="Add notes on the Class Notes page first.",
    )
    submitted = st.form_submit_button("Generate quiz", type="primary", icon=":material/auto_awesome:")

if submitted:
    if not topic.strip():
        st.warning("Please type a topic.")
    else:
        with st.spinner("The AI is writing your quiz..."):
            try:
                # session_state keeps the quiz when the page reruns (e.g. on a click)
                st.session_state.quiz = generate_quiz(topic, num_questions, difficulty, grade, use_notes)
                for key in [k for k in st.session_state if k.startswith("q") and k[1:].isdigit()]:
                    del st.session_state[key]  # forget the answers of the previous quiz
            except Exception as error:
                show_error("generate_quiz", error, "We couldn't create the quiz. Please try again.")

# ---------- 2. Show the quiz ------------------------------------------------
quiz = st.session_state.get("quiz")
if quiz:
    head, clear = st.columns([5, 1])
    head.subheader(quiz.title)
    if clear.button("Clear quiz", icon=":material/delete_sweep:", width="stretch"):
        del st.session_state["quiz"]
        st.rerun()

    teacher_view = st.toggle("Teacher view (show answers)")

    for number, q in enumerate(quiz.questions, start=1):
        with st.container(border=True):
            st.markdown(f"**Q{number}. {q.question}**")
            choice = st.radio("Choose", q.options, key=f"q{number}", index=None, label_visibility="collapsed")
            right = correct_option(q)

            if teacher_view:
                st.success(f"Answer: {right} — {q.explanation}")
            elif choice == right:
                st.success("Correct!", icon=":material/check_circle:")
            elif choice:
                st.error("Not quite. Try again!", icon=":material/cancel:")

    col1, col2 = st.columns(2)
    col1.download_button("Download student copy", quiz_to_text(quiz, with_answers=False), "quiz.txt",
                         icon=":material/download:", width="stretch")
    col2.download_button("Download with answers", quiz_to_text(quiz, with_answers=True), "quiz_answers.txt",
                         icon=":material/download:", width="stretch")
else:
    theme.empty_state("quiz", "No quiz yet", "Fill in the form above and click Generate quiz.")
