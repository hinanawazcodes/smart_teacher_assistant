"""
feedback.py — friendly messages for the teacher, real details for the developer
-------------------------------------------------------------------------------
The teacher sees a short, clear message.
The full technical error is saved in logs/app.log (never shown on the page).
Genuine errors are NEVER hidden: they are always shown as an error message
and always written to the log.
"""

import logging
from logging.handlers import RotatingFileHandler

import streamlit as st

import config

GENERIC_ERROR = "We couldn't complete your request. Please try again."
AI_NOT_CONNECTED = (
    "The AI is not connected yet. Add your Groq key to the `.env` file "
    "(see `.env.example`) and restart the app."
)

LOG_FILE = config.APP_DIR / "logs" / "app.log"


@st.cache_resource
def _logger():
    """Create the logger once (Streamlit reruns the script many times)."""
    LOG_FILE.parent.mkdir(exist_ok=True)
    logger = logging.getLogger("smart_teacher_assistant")
    logger.setLevel(logging.INFO)
    handler = RotatingFileHandler(LOG_FILE, maxBytes=500_000, backupCount=2, encoding="utf-8")
    handler.setFormatter(logging.Formatter("%(asctime)s  %(levelname)s  %(message)s"))
    logger.addHandler(handler)
    return logger


def log_error(context, error):
    """Write the full technical error to logs/app.log."""
    _logger().error("%s: %r", context, error, exc_info=error)


def show_error(context, error, message=GENERIC_ERROR):
    """Log the real error, show a short friendly message to the teacher."""
    log_error(context, error)
    st.error(f"{message} (Technical details were saved in `logs/app.log`.)", icon=":material/error:")
