"""
rag.py
------
Retrieval-Augmented Generation pipeline for PDF Chat.

This is the technically distinct piece of the app: instead of just prompting
an LLM, we build a real local vector search system.

Pipeline:
    1. chunk_text()      -- split extracted document text into overlapping chunks
    2. DocumentIndex      -- embeds chunks (Sentence-Transformers) and builds a
                             FAISS index for fast similarity search, in memory
    3. DocumentIndex.query() -- embeds the user's question, retrieves the most
                             relevant chunks via FAISS, and returns them
    4. answer_question()  -- feeds retrieved chunks + question to the LLM,
                             instructed to answer ONLY from that context

No data leaves the machine except the final LLM call (Gemini/OpenAI) --
embeddings and vector search run entirely locally, which is worth pointing
out in an interview as a deliberate cost/privacy tradeoff.
"""

from dataclasses import dataclass
from typing import Optional

import numpy as np
import faiss
from sentence_transformers import SentenceTransformer

from core.llm_provider import generate

EMBEDDING_MODEL_NAME = "all-MiniLM-L6-v2"  # small, fast, runs locally, no API cost

_embedding_model: Optional[SentenceTransformer] = None


def _get_embedding_model() -> SentenceTransformer:
    """Lazy-load the embedding model once and reuse it (it's ~80MB, don't reload per call)."""
    global _embedding_model
    if _embedding_model is None:
        _embedding_model = SentenceTransformer(EMBEDDING_MODEL_NAME)
    return _embedding_model


def chunk_text(text: str, chunk_size: int = 200, overlap: int = 40) -> list[str]:
    """
    Split text into overlapping word-based chunks.

    Overlap matters: without it, an answer that spans a chunk boundary in the
    original document gets cut in half and neither chunk retrieves well.

    Args:
        text: Full extracted document text.
        chunk_size: Approximate words per chunk.
        overlap: Words shared between consecutive chunks.

    Returns:
        List of text chunks.
    """
    words = text.split()
    if not words:
        return []

    chunks = []
    start = 0
    while start < len(words):
        end = start + chunk_size
        chunk = " ".join(words[start:end])
        chunks.append(chunk)
        if end >= len(words):
            break
        start = end - overlap  # step forward, but re-include the overlap window

    return chunks


@dataclass
class RetrievedChunk:
    text: str
    score: float
    chunk_index: int


class DocumentIndex:
    """
    Wraps a FAISS index over a document's chunks for similarity search.

    One instance = one uploaded document. Kept in Streamlit session_state
    so it persists across reruns without re-embedding on every interaction.
    """

    def __init__(self, chunks: list[str]):
        if not chunks:
            raise ValueError("Cannot build an index from zero chunks.")

        self.chunks = chunks
        model = _get_embedding_model()

        # Embed all chunks. normalize_embeddings=True lets us use inner-product
        # search (IndexFlatIP) as cosine similarity, which is what we want for
        # semantic search rather than raw Euclidean distance.
        embeddings = model.encode(chunks, normalize_embeddings=True, show_progress_bar=False)
        embeddings = np.asarray(embeddings, dtype="float32")

        self.dimension = embeddings.shape[1]
        self.index = faiss.IndexFlatIP(self.dimension)
        self.index.add(embeddings)

    def query(self, question: str, top_k: int = 4) -> list[RetrievedChunk]:
        """Embed the question and return the top_k most similar chunks."""
        model = _get_embedding_model()
        query_embedding = model.encode([question], normalize_embeddings=True, show_progress_bar=False)
        query_embedding = np.asarray(query_embedding, dtype="float32")

        scores, indices = self.index.search(query_embedding, top_k)

        results = []
        for score, idx in zip(scores[0], indices[0]):
            if idx == -1:  # FAISS pads with -1 if fewer than top_k results exist
                continue
            results.append(RetrievedChunk(text=self.chunks[idx], score=float(score), chunk_index=int(idx)))
        return results


ANSWER_SYSTEM_PROMPT = """You are a helpful assistant answering questions about
a specific document. You answer ONLY using the provided context excerpts --
never use outside knowledge, even if you're confident about the answer.
If the context doesn't contain enough information to answer, say so clearly
instead of guessing. Keep answers concise and cite which excerpt(s) you used
when helpful (e.g. "According to the first excerpt...")."""

ANSWER_PROMPT_TEMPLATE = """CONTEXT EXCERPTS FROM THE DOCUMENT:
{context}

QUESTION: {question}

Answer the question using only the context above."""


def answer_question(
    question: str,
    index: DocumentIndex,
    top_k: int = 4,
    provider: str = "gemini",
) -> tuple[str, list[RetrievedChunk]]:
    """
    Answer a question about the document using retrieval-augmented generation.

    Args:
        question: The user's question.
        index: A DocumentIndex built from the document's chunks.
        top_k: How many chunks to retrieve as context.
        provider: Which LLM provider to use for the final answer.

    Returns:
        (answer_text, retrieved_chunks) -- chunks are returned so the UI can
        show "sources" for transparency.
    """
    if not question or not question.strip():
        raise ValueError("question is empty.")

    retrieved = index.query(question, top_k=top_k)
    if not retrieved:
        return "I couldn't find any relevant content in the document to answer that.", []

    context = "\n\n".join(f"[Excerpt {i+1}]\n{r.text}" for i, r in enumerate(retrieved))
    prompt = ANSWER_PROMPT_TEMPLATE.format(context=context, question=question.strip())

    answer = generate(prompt=prompt, provider=provider, system=ANSWER_SYSTEM_PROMPT, temperature=0.3)
    return answer, retrieved