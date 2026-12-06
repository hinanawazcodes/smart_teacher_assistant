"""Assignment Generator — the AI writes homework with a marking rubric."""

import streamlit as st

from services.assignment_service import ASSIGNMENT_TYPES, generate_assignment
from services.llm import is_api_key_set
from services.notes_service import notes_ready
from ui import theme
from ui.feedback import AI_NOT_CONNECTED, show_error

theme.page_header("assignment", "Assignment Generator", "Create ready-to-use assignments with a marking rubric.")

if not is_api_key_set():
    st.warning(AI_NOT_CONNECTED, icon=":material/key:")
    st.stop()

# ---------- 1. The form -----------------------------------------------------
with st.form("assignment_form"):
    topic = st.text_input("Topic", placeholder="Factors affecting photosynthesis")
    col1, col2, col3 = st.columns(3)
    assignment_type = col1.selectbox("Type", ASSIGNMENT_TYPES)
    grade = col2.text_input("Grade", value="Grade 8")
    num_tasks = col3.slider("Number of tasks", 1, 100, 5)
    instructions = st.text_area(
        "Extra instructions (optional)", placeholder="Include one real-life example question"
    )
    use_notes = st.checkbox(
        "Use my class notes",
        value=notes_ready(),
        disabled=not notes_ready(),
        help="Add notes on the Class Notes page first.",
    )
    submitted = st.form_submit_button("Generate assignment", type="primary", icon=":material/auto_awesome:")

if submitted:
    if not topic.strip():
        st.warning("Please type a topic.")
    else:
        with st.spinner("The AI is writing your assignment..."):
            try:
                st.session_state.assignment = generate_assignment(
                    topic, assignment_type, grade, num_tasks, instructions, use_notes
                )
            except Exception as error:
                show_error("generate_assignment", error, "We couldn't create the assignment. Please try again.")

# ---------- 2. Show the assignment ------------------------------------------
assignment = st.session_state.get("assignment")
if assignment:
    with st.container(border=True):
        st.markdown(assignment)

    col1, col2, _ = st.columns([1, 1, 2])
    col1.download_button("Download (Markdown)", assignment, "assignment.md",
                         icon=":material/download:", width="stretch")
    if col2.button("Clear assignment", icon=":material/delete_sweep:", width="stretch"):
        del st.session_state["assignment"]
        st.rerun()
else:
    theme.empty_state("assignment", "No assignment yet", "Fill in the form above and click Generate assignment.")
