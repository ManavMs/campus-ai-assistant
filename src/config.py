"""Single source of truth for paths, model, chunking, and retrieval settings."""
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
DOCS_DIR = ROOT_DIR / "docs"
MODELS_DIR = ROOT_DIR / "models"
BIN_DIR = ROOT_DIR / "bin" / "llama"
LLAMA_SERVER_PORT = 8089
INDEX_CACHE_DIR = ROOT_DIR / "index_cache"
EVAL_DIR = ROOT_DIR / "eval"
WEB_DIR = ROOT_DIR / "web"

DEFAULT_PDF_PATH = DOCS_DIR / "aicte_aids_curriculum.pdf"
DEFAULT_DOC_NAME = "AICTE Model Curriculum — B.Tech CSE (AI & Data Science, 2021)"

MODEL_REPO = "Qwen/Qwen2.5-1.5B-Instruct-GGUF"
MODEL_FILENAME = "qwen2.5-1.5b-instruct-q4_k_m.gguf"
MODEL_PATH = MODELS_DIR / MODEL_FILENAME
EMBED_MODEL_NAME = "BAAI/bge-small-en-v1.5"
EMBED_CACHE_DIR = MODELS_DIR / "fastembed"

# Chunking (kept identical across v1 and v2 for fair single-variable ablation)
CHUNK_WORDS = 220
CHUNK_OVERLAP_WORDS = 45
MIN_CHUNK_CHARS = 80

# Retrieval
TOP_K = 3
RRF_K = 60  # Reciprocal Rank Fusion constant for hybrid mode
CANDIDATE_POOL = 20

# Generation (kept identical across v1 and v2)
N_CTX = 3072
TEMPERATURE = 0.1
MAX_NEW_TOKENS = 256
SYSTEM_PROMPT = (
    "You are an on-device campus curriculum assistant answering questions STRICTLY from "
    "the provided document excerpts. Rules:\n"
    "1. Cite the exact PDF page number(s) like [Page 15] for every factual claim.\n"
    "2. If the provided excerpts do NOT contain enough information to answer the question, "
    "reply clearly: 'Not found in the provided document.' Do NOT guess or use outside knowledge.\n"
    "3. Keep answers concise, accurate, and directly grounded in the excerpts."
)
