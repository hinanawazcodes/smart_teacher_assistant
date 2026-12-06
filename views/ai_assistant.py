"""AI Assistant — ask about students, attendance, marks and notes in plain English."""

import streamlit as st

from services.agent_service import ask_agent
from services.llm import is_api_key_set
from ui import theme
from ui.feedback import AI_NOT_CONNECTED, log_error

theme.page_header("smart_toy", "AI Assistant", "Ask in plain English. The assistant reads and updates your real class data.")

if not is_api_key_set():
    st.warning(AI_NOT_CONNECTED, icon=":material/key:")
    st.stop()

# (icon, question) shown as suggestion buttons before the first message
EXAMPLES = [
    ("event_busy", "Who was absent today?"),
    ("trending_down", "Which students have attendance below 80%?"),
    ("grade", "Show Ali Raza's marks"),
    ("emoji_events", "Who has the highest marks in Math?"),
    ("edit_calendar", "Mark R005 absent today"),
    ("menu_book", "What do my notes say about stomata?"),
]

# Design that only this page needs
st.markdown(
    """
    <style>
    .assistant-welcome {text-align: center; padding: 2.2rem 0 1.4rem 0;}
    .assistant-welcome .avatar {width: 62px; height: 62px; margin: 0 auto 16px auto; border-radius: 50%;
        display: flex; align-items: center; justify-content: center; color: #fff;
        background: linear-gradient(135deg, #4F46E5, #7C3AED); box-shadow: 0 10px 22px rgba(79, 70, 229, .30);}
    .assistant-welcome .avatar span {font-size: 32px;}
    .assistant-welcome h2 {margin: 0; padding: 0; font-size: 1.7rem; font-weight: 800; letter-spacing: -.02em; color: #0F172A;}
    .assistant-welcome p {margin: 8px 0 0 0; font-size: .98rem; color: #64748B;}
    .suggest-label {text-align: center; font-size: .74rem; font-weight: 700; letter-spacing: .08em;
                    text-transform: uppercase; color: #94A3B8; margin: .6rem 0 .8rem 0;}
    .st-key-suggestions {max-width: 820px; margin: 0 auto;}
    .st-key-suggestions .stButton > button {justify-content: flex-start; text-align: left; background: #fff;
        border: 1px solid #E2E8F0; padding: .75rem 1rem; font-weight: 500; color: #0F172A;
        box-shadow: 0 1px 2px rgba(15, 23, 42, .04);}
    .st-key-suggestions .stButton > button:hover {border-color: #4F46E5; color: #4F46E5; background: #EEF2FF;}
    </style>
    """,
    unsafe_allow_html=True,
)

# The chat history lives in session_state so it survives page reruns
if "messages" not in st.session_state:
    st.session_state.messages = []

# A click on a suggestion is sent like a typed message
pending = st.session_state.pop("pending_prompt", None)

# ---------- Welcome + suggestions (only before the first message) ----------
welcome = st.empty()
if not st.session_state.messages and pending is None:
    with welcome.container():
        st.markdown(
            """
            <div class="assistant-welcome">
              <div class="avatar"><span class="material-symbols-rounded">smart_toy</span></div>
              <h2>How can I help you today?</h2>
              <p>Ask about attendance, marks, students or your class notes.</p>
            </div>
            <div class="suggest-label">Try asking</div>
            """,
            unsafe_allow_html=True,
        )
        with st.container(key="suggestions"):
            columns = st.columns(2)
            for index, (icon, example) in enumerate(EXAMPLES):
                if columns[index % 2].button(example, key=f"example_{index}", icon=f":material/{icon}:", width="stretch"):
                    st.session_state.pending_prompt = example
                    st.rerun()
else:
    if st.button("Clear chat", icon=":material/delete_sweep:"):
        st.session_state.messages = []
        st.rerun()

# 1. Show the old messages
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

# 2. A new message from the teacher
prompt = st.chat_input("Ask about students, attendance, marks or notes...") or pending
if prompt:
    welcome.empty()
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        with st.spinner("Thinking..."):
            try:
                reply = ask_agent(st.session_state.messages)
            except Exception as error:
                log_error("ask_agent", error)
                reply = "Sorry, I couldn't complete that request. Please try again."
        st.markdown(reply)
    st.session_state.messages.append({"role": "assistant", "content": reply})