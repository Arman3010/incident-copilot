import os

RUNBOOK_DIR = os.getenv("RUNBOOK_DIR", "runbooks")
# "tfidf" (no dependencies, works offline) or "faiss" (Ollama embeddings + FAISS)
RETRIEVER_BACKEND = os.getenv("RETRIEVER_BACKEND", "tfidf").lower()
# "ollama" (LLM generation, falls back to extractive on failure) or "none" (extractive only)
LLM_BACKEND = os.getenv("LLM_BACKEND", "ollama").lower()
OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434")
LLM_MODEL = os.getenv("LLM_MODEL", "llama3.2:3b")
EMBED_MODEL = os.getenv("EMBED_MODEL", "nomic-embed-text")

# Keep MIN_SCORE as a backwards-compatible fallback, but tune separate thresholds
# because TF-IDF and embedding similarity scores have different distributions.
MIN_SCORE_DEFAULT = float(os.getenv("MIN_SCORE", "0.08"))
MIN_SCORE_TFIDF = float(os.getenv("MIN_SCORE_TFIDF", str(MIN_SCORE_DEFAULT)))
MIN_SCORE_FAISS = float(os.getenv("MIN_SCORE_FAISS", str(MIN_SCORE_DEFAULT)))
MIN_SCORE_BY_BACKEND = {
    "tfidf": MIN_SCORE_TFIDF,
    "faiss": MIN_SCORE_FAISS,
}
MIN_SCORE = MIN_SCORE_BY_BACKEND.get(RETRIEVER_BACKEND, MIN_SCORE_DEFAULT)

# JSON cache of runbook chunk vectors, invalidated automatically by text/model/endpoint hash.
EMBEDDING_CACHE_PATH = os.getenv("EMBEDDING_CACHE_PATH", os.path.join(".cache", "runbook_embeddings.json"))
