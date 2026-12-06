"""
config.py — all settings in ONE place
--------------------------------------
NEW in Phase 3: settings for RAG (searching the teacher's notes).
"""

import os
from pathlib import Path

from dotenv import load_dotenv

# The folder this file is in (the phase folder)
APP_DIR = Path(__file__).resolve().parent

# Read the .env file. We look in this folder first, then in the parent
# folder, so ONE .env file can be shared by all phases.
load_dotenv(APP_DIR / ".env")
load_dotenv(APP_DIR.parent / ".env")

# ---- Data ------------------------------------------------------------------
DATA_DIR = APP_DIR / "data"
DATA_DIR.mkdir(exist_ok=True)

DATABASE_PATH = DATA_DIR / "school.db"
SAMPLE_STUDENTS_CSV = DATA_DIR / "sample_students.csv"

ATTENDANCE_STATUSES = ["Present", "Absent", "Leave"]
LOW_ATTENDANCE_LIMIT = 75  # percent: below this, the student is "at risk"
LOW_MARKS_LIMIT = 40       # percent: average marks below this, the student is "at risk"

# ---- AI (Groq — free) ------------------------------------------------------
# Free key: https://console.groq.com/keys   (it starts with "gsk_")
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "").strip()

# Free models on Groq: openai/gpt-oss-20b (fast), openai/gpt-oss-120b (smarter).
# Model names change sometimes — see https://console.groq.com/docs/models
CHAT_MODEL = os.getenv("CHAT_MODEL") or "openai/gpt-oss-20b"

# Creativity: 0 = same answer every time, 1 = more creative
TEMPERATURE = float(os.getenv("TEMPERATURE") or 0.4)

# ---- RAG (NEW) -------------------------------------------------------------
NOTES_DIR = DATA_DIR / "notes"                # uploaded notes are saved here
VECTOR_STORE_DIR = DATA_DIR / "vector_store"  # the FAISS index (searchable notes)
SAMPLE_NOTES_FILE = DATA_DIR / "sample_notes" / "photosynthesis.txt"

# Free embedding model. It runs on YOUR computer (no API key).
# It downloads once (about 90 MB) the first time you use it.
EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"

CHUNK_SIZE = 500     # characters in each chunk
CHUNK_OVERLAP = 50   # characters shared by two neighbouring chunks
TOP_K = 3            # how many chunks to find for each question
