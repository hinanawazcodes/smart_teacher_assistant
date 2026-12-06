"""
llm.py — connecting to the AI models
------------------------------------
We use TWO models:

1. Chat model  (Groq, free API)  -> reads and writes text
2. Embeddings  (runs locally)    -> turns text into numbers (vectors)
                                    so we can search notes by MEANING

Every feature gets its models from THIS file.
"""

from functools import lru_cache

from langchain_groq import ChatGroq

import config


def is_api_key_set():
    """True when a real Groq key is in .env (real keys start with 'gsk_')."""
    return config.GROQ_API_KEY.startswith("gsk_")


def get_llm():
    """Return the chat model, ready to use: get_llm().invoke("Hello")"""
    return ChatGroq(
        model=config.CHAT_MODEL,
        temperature=config.TEMPERATURE,
        api_key=config.GROQ_API_KEY,
    )


@lru_cache  # NEW: loading this model is slow, so we load it ONCE and reuse it
def get_embeddings():
    """Return the local embedding model (free, no API key)."""
    from langchain_huggingface import HuggingFaceEmbeddings

    return HuggingFaceEmbeddings(model_name=config.EMBEDDING_MODEL)
