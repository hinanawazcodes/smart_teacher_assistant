"""
try_rag.py — watch every RAG step in the terminal
Run with:   python try_rag.py
       or:  python try_rag.py "Why is photosynthesis important?"
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))  # project root

import sys

import config
from services import notes_service
from services.llm import get_embeddings, is_api_key_set

question = sys.argv[1] if len(sys.argv) > 1 else "What are the raw materials of photosynthesis?"

# Use the sample notes if the notes folder is empty
if not notes_service.list_note_files():
    sample = config.SAMPLE_NOTES_FILE
    notes_service.add_note_file(sample.name, sample.read_bytes())

# STEP 1: LOAD
documents = notes_service.load_documents()
print(f"STEP 1  LOAD:     {len(documents)} document(s) from {notes_service.list_note_files()}")

# STEP 2: SPLIT
chunks = notes_service.split_documents(documents)
print(f"STEP 2  SPLIT:    {len(chunks)} chunks. The first chunk starts with:")
print("        ", chunks[0].page_content[:80].replace("\n", " "), "...")

# STEP 3: EMBED + STORE
print("STEP 3  EMBED:    loading the embedding model (slow the first time)...")
vector = get_embeddings().embed_query(chunks[0].page_content)
print(f"        one chunk = a vector of {len(vector)} numbers, e.g. {[round(x, 3) for x in vector[:4]]}")
notes_service.build_index()
print("        all chunks are saved in the FAISS index")

# STEP 4: RETRIEVE
print(f"\nQuestion: {question}")
found = notes_service.search_notes(question)
print(f"STEP 4  RETRIEVE: the {len(found)} closest chunks are:")
for number, chunk in enumerate(found, start=1):
    print(f"        {number}. {chunk.page_content[:70].replace(chr(10), ' ')}...")

# STEP 5: GENERATE
if not is_api_key_set():
    raise SystemExit("\nAdd GROQ_API_KEY to .env to run STEP 5 (the AI answer).")
answer, _ = notes_service.answer_from_notes(question)
print(f"\nSTEP 5  GENERATE: {answer}")
