"""Class Notes — upload notes once; quizzes, assignments and the assistant can use them (RAG)."""

import streamlit as st

import config
from services import notes_service
from services.llm import is_api_key_set
from ui import theme
from ui.feedback import AI_NOT_CONNECTED, show_error

theme.page_header("menu_book", "Class Notes", "Add your notes once. The AI can then answer from them.")

# ---------- 1. Add notes (LOAD -> SPLIT -> EMBED -> STORE) -------------------
theme.section("Add notes")
uploaded_files = st.file_uploader(
    "Upload notes (PDF, TXT or MD)", type=["pdf", "txt", "md"], accept_multiple_files=True
)

col1, col2, _ = st.columns([1, 1.4, 1.6])
add_clicked = col1.button("Add to notes", type="primary", disabled=not uploaded_files,
                          icon=":material/upload:", width="stretch")
sample_clicked = col2.button("Use sample notes (Photosynthesis)", icon=":material/science:", width="stretch")

if add_clicked or sample_clicked:
    if sample_clicked:
        files = [(config.SAMPLE_NOTES_FILE.name, config.SAMPLE_NOTES_FILE.read_bytes())]
    else:
        files = [(file.name, file.getvalue()) for file in uploaded_files]

    for file_name, file_bytes in files:
        try:
            notes_service.add_note_file(file_name, file_bytes)
        except ValueError as error:  # our own readable message, e.g. a scanned PDF
            st.error(f"We couldn't use {file_name}: {error}")
        except Exception as error:
            show_error("add_note_file", error, f"We couldn't read {file_name}. Please check the file and try again.")

    with st.spinner("Preparing your notes (the first time can take about a minute)..."):
        try:
            chunks = notes_service.build_index()
            if chunks:
                st.success(f"Your notes are ready ({chunks} sections saved).")
        except Exception as error:
            show_error("build_index", error, "We couldn't prepare your notes. Please try again.")

note_files = notes_service.list_note_files()
theme.section("Your notes")
if note_files:
    with st.container(border=True):
        for file_name in note_files:
            st.markdown(f":material/description: {file_name}")
    if st.button("Delete all notes", icon=":material/delete:"):
        notes_service.delete_all_notes()
        st.rerun()
else:
    theme.empty_state("menu_book", "No notes yet", "Upload a file above, or try the sample notes.")

# ---------- 2. Ask the notes (RETRIEVE -> GENERATE) -------------------------
theme.section("Ask a question about your notes")

if not is_api_key_set():
    st.warning(AI_NOT_CONNECTED, icon=":material/key:")
    st.stop()

question = st.text_input("Question", placeholder="What are the raw materials of photosynthesis?",
                         label_visibility="collapsed")

if st.button("Ask", disabled=not question.strip(), type="primary", icon=":material/search:"):
    with st.spinner("Searching your notes..."):
        try:
            answer, chunks = notes_service.answer_from_notes(question)
        except Exception as error:
            show_error("answer_from_notes", error)
            st.stop()

    with st.container(border=True):
        st.markdown(answer)

    # Show the retrieved chunks, so the teacher can SEE what the AI read
    with st.expander("Passages the AI read"):
        for number, chunk in enumerate(chunks, start=1):
            st.markdown(f"**Passage {number}** — from `{chunk.metadata['source']}`")
            st.text(chunk.page_content)
