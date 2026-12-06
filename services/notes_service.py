"""
notes_service.py — RAG: the AI answers from the teacher's own notes
-------------------------------------------------------------------
RAG = Retrieval-Augmented Generation.
Analogy: an OPEN-BOOK exam. The AI is a clever student, but it has never
read YOUR notes. RAG finds the right paragraphs in the notes and puts them
on the desk, so the AI answers from them instead of guessing.

The 5 steps:
    1. LOAD      read the PDF / TXT files
    2. SPLIT     cut the text into small chunks (like index cards)
    3. EMBED     turn every chunk into a vector (a list of numbers that
                 captures its meaning) and save them in FAISS
    4. RETRIEVE  find the chunks whose meaning is closest to the question
    5. GENERATE  give those chunks + the question to the LLM

Steps 1-3 happen once, when notes are added.
Steps 4-5 happen every time someone asks a question.
"""

import shutil

from langchain_community.document_loaders import PyPDFLoader, TextLoader
from langchain_community.vectorstores import FAISS
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_text_splitters import RecursiveCharacterTextSplitter

import config
from services.llm import get_embeddings, get_llm

FILE_TYPES = [".pdf", ".txt", ".md"]


# ---------- The notes folder (our "bookshelf") -----------------------------
def list_note_files():
    if not config.NOTES_DIR.exists():
        return []
    return sorted(f.name for f in config.NOTES_DIR.iterdir() if f.suffix.lower() in FILE_TYPES)


def add_note_file(file_name, file_bytes):
    """Save one file in the notes folder. Refuses files with no readable text."""
    config.NOTES_DIR.mkdir(parents=True, exist_ok=True)
    path = config.NOTES_DIR / file_name
    path.write_bytes(file_bytes)

    try:
        documents = read_file(path)
        if not any(doc.page_content.strip() for doc in documents):
            raise ValueError("no readable text (a scanned PDF is a picture, not text)")
    except Exception:
        path.unlink()  # don't keep a broken file on the shelf
        raise


def delete_all_notes():
    shutil.rmtree(config.NOTES_DIR, ignore_errors=True)
    shutil.rmtree(config.VECTOR_STORE_DIR, ignore_errors=True)


# ---------- STEP 1: LOAD ----------------------------------------------------
def read_file(path):
    """Read one file into LangChain Documents (a PDF gives one per page)."""
    if path.suffix.lower() == ".pdf":
        loader = PyPDFLoader(str(path))
    else:
        loader = TextLoader(str(path), encoding="utf-8")

    documents = loader.load()
    for doc in documents:
        doc.metadata["source"] = path.name  # remember which file it came from
    return documents


def load_documents():
    """Read EVERY file in the notes folder."""
    documents = []
    for file_name in list_note_files():
        documents += read_file(config.NOTES_DIR / file_name)
    return documents


# ---------- STEP 2: SPLIT ---------------------------------------------------
def split_documents(documents):
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=config.CHUNK_SIZE,
        chunk_overlap=config.CHUNK_OVERLAP,
    )
    return splitter.split_documents(documents)


# ---------- STEP 3: EMBED + STORE ------------------------------------------
def build_index():
    """Load -> split -> embed -> save ALL notes. Returns the number of chunks."""
    chunks = split_documents(load_documents())
    if not chunks:
        delete_all_notes()
        return 0

    store = FAISS.from_documents(chunks, get_embeddings())  # embeds every chunk
    store.save_local(str(config.VECTOR_STORE_DIR))
    return len(chunks)


def notes_ready():
    """True when there is a saved index we can search."""
    return (config.VECTOR_STORE_DIR / "index.faiss").exists()


# ---------- STEP 4: RETRIEVE ------------------------------------------------
def search_notes(question, k=config.TOP_K):
    """Find the k chunks whose meaning is closest to the question."""
    if not notes_ready():
        return []
    store = FAISS.load_local(
        str(config.VECTOR_STORE_DIR),
        get_embeddings(),
        allow_dangerous_deserialization=True,  # safe: WE created this file
    )
    return store.similarity_search(question, k=k)


def chunks_to_text(chunks):
    """Join the chunks into one block of text for the prompt."""
    return "\n\n---\n\n".join(
        f"[From {chunk.metadata['source']}]\n{chunk.page_content}" for chunk in chunks
    )


# ---------- STEP 5: GENERATE ------------------------------------------------
ANSWER_PROMPT = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            "You are a helpful teaching assistant. Answer ONLY from the notes below. "
            "If the answer is not in the notes, say: \"I couldn't find that in the notes.\" "
            "Keep the answer short and simple.\n\nNOTES:\n{notes}",
        ),
        ("human", "{question}"),
    ]
)


def answer_from_notes(question):
    """Returns (answer, chunks_used) so the page can SHOW what was retrieved."""
    chunks = search_notes(question)
    if not chunks:
        return "No notes yet. Please add notes first.", []

    chain = ANSWER_PROMPT | get_llm() | StrOutputParser()
    answer = chain.invoke({"notes": chunks_to_text(chunks), "question": question})
    return answer, chunks
