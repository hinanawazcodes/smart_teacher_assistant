"""
try_llm.py — your first AI call (in the terminal, no Streamlit)
Run with:   python try_llm.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))  # project root

from services.llm import get_llm, is_api_key_set

if not is_api_key_set():
    raise SystemExit("No Groq key found. Put GROQ_API_KEY=gsk_... in your .env file.")

llm = get_llm()

question = "Explain photosynthesis to a 12-year-old in 3 short sentences."
print("Question:", question)

reply = llm.invoke(question)  # send the question, wait for the answer
print("\nAnswer:", reply.content)
