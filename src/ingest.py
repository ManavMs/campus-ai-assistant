"""PDF extraction and page-aware chunking with disk caching."""
from __future__ import annotations

import hashlib
import json
import re
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import List

import numpy as np
import pymupdf

from .config import (
    CHUNK_OVERLAP_WORDS,
    CHUNK_WORDS,
    DEFAULT_PDF_PATH,
    EMBED_CACHE_DIR,
    EMBED_MODEL_NAME,
    INDEX_CACHE_DIR,
    MIN_CHUNK_CHARS,
)


@dataclass
class Chunk:
    chunk_id: int
    pdf_page: int
    printed_page: str
    section_hint: str
    text: str
    word_count: int


_HEADER_RE = re.compile(
    r"AICTE Model Curriculum for UG Degree Course in Computer Science and Engineering\s*\(Artificial Intelligence and Data Science \(AI&DS\)\)",
    re.IGNORECASE,
)


def _clean_page_text(raw: str) -> tuple[str, str]:
    """Strip repeating running headers while capturing printed page number if present."""
    text = raw.replace("\xa0", " ").replace("\r", "\n")
    text = _HEADER_RE.sub("", text)
    lines = [ln.strip() for ln in text.splitlines()]
    lines = [ln for ln in lines if ln]

    printed_page = ""
    if lines and re.fullmatch(r"\d{1,3}", lines[0]):
        printed_page = lines[0]
        lines = lines[1:]

    # Normalize excessive whitespace while keeping line structure useful for tables
    cleaned = "\n".join(lines)
    cleaned = re.sub(r"[ \t]{2,}", " ", cleaned)
    return cleaned.strip(), printed_page


def _detect_section_hint(text: str) -> str:
    """Return a short heading label for display alongside retrieved excerpts."""
    for ln in text.splitlines()[:6]:
        s = ln.strip()
        if 4 <= len(s) <= 90 and not s.endswith("."):
            if s.isupper() or re.match(r"^(Semester|UNIT|Module|Course|Appendix|Table|[A-Z]\.)", s):
                return s[:72]
    first = text.splitlines()[0].strip() if text.splitlines() else ""
    return first[:64]


def _chunk_page_words(
    page_text: str,
    pdf_page: int,
    printed_page: str,
    chunk_words: int,
    overlap_words: int,
    start_id: int,
) -> List[Chunk]:
    words = page_text.split()
    if not words:
        return []

    chunks: List[Chunk] = []
    cid = start_id
    step = max(1, chunk_words - overlap_words)

    if len(words) <= chunk_words:
        if len(page_text) >= MIN_CHUNK_CHARS:
            chunks.append(
                Chunk(
                    chunk_id=cid,
                    pdf_page=pdf_page,
                    printed_page=printed_page,
                    section_hint=_detect_section_hint(page_text),
                    text=page_text,
                    word_count=len(words),
                )
            )
        return chunks

    pos = 0
    while pos < len(words):
        window = words[pos : pos + chunk_words]
        chunk_text = " ".join(window).strip()
        if len(chunk_text) >= MIN_CHUNK_CHARS:
            chunks.append(
                Chunk(
                    chunk_id=cid,
                    pdf_page=pdf_page,
                    printed_page=printed_page,
                    section_hint=_detect_section_hint(page_text if pos == 0 else chunk_text),
                    text=chunk_text,
                    word_count=len(window),
                )
            )
            cid += 1
        if pos + chunk_words >= len(words):
            break
        pos += step
    return chunks


def _file_fingerprint(pdf_path: Path, chunk_words: int, overlap_words: int) -> str:
    h = hashlib.sha256()
    stat = pdf_path.stat()
    h.update(f"{pdf_path.name}:{stat.st_size}:{int(stat.st_mtime)}:{chunk_words}:{overlap_words}".encode())
    return h.hexdigest()[:12]


def build_or_load_chunks(
    pdf_path: Path = DEFAULT_PDF_PATH,
    chunk_words: int = CHUNK_WORDS,
    overlap_words: int = CHUNK_OVERLAP_WORDS,
    force: bool = False,
) -> tuple[List[Chunk], int, str]:
    """Extract PDF into page-preserving chunks and cache to disk."""
    INDEX_CACHE_DIR.mkdir(parents=True, exist_ok=True)
    fp = _file_fingerprint(pdf_path, chunk_words, overlap_words)
    cache_file = INDEX_CACHE_DIR / f"chunks_{fp}.json"

    if cache_file.exists() and not force:
        payload = json.loads(cache_file.read_text(encoding="utf-8"))
        return [Chunk(**c) for c in payload["chunks"]], int(payload["num_pages"]), fp

    doc = pymupdf.open(str(pdf_path))
    num_pages = len(doc)
    chunks: List[Chunk] = []
    next_id = 0

    for i, page in enumerate(doc):
        pdf_page = i + 1
        cleaned, printed_page = _clean_page_text(page.get_text("text"))
        if not cleaned or len(cleaned) < MIN_CHUNK_CHARS:
            continue
        page_chunks = _chunk_page_words(
            cleaned, pdf_page, printed_page, chunk_words, overlap_words, next_id
        )
        chunks.extend(page_chunks)
        next_id += len(page_chunks)

    doc.close()
    cache_file.write_text(
        json.dumps(
            {
                "pdf_name": pdf_path.name,
                "num_pages": num_pages,
                "chunk_words": chunk_words,
                "overlap_words": overlap_words,
                "chunks": [asdict(c) for c in chunks],
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    return chunks, num_pages, fp


def build_or_load_embeddings(chunks: List[Chunk], fingerprint: str, force: bool = False) -> np.ndarray:
    """Compute or load normalized dense embeddings via local ONNX fastembed."""
    INDEX_CACHE_DIR.mkdir(parents=True, exist_ok=True)
    EMBED_CACHE_DIR.mkdir(parents=True, exist_ok=True)
    emb_file = INDEX_CACHE_DIR / f"emb_{fingerprint}.npy"

    if emb_file.exists() and not force:
        arr = np.load(str(emb_file))
        if arr.shape[0] == len(chunks):
            return arr

    from fastembed import TextEmbedding

    embedder = TextEmbedding(model_name=EMBED_MODEL_NAME, cache_dir=str(EMBED_CACHE_DIR))
    texts = [f"[Page {c.pdf_page}] {c.text}" for c in chunks]
    vectors = list(embedder.embed(texts, batch_size=32))
    mat = np.asarray(vectors, dtype=np.float32)
    norms = np.linalg.norm(mat, axis=1, keepdims=True)
    norms[norms == 0] = 1.0
    mat = mat / norms
    np.save(str(emb_file), mat)
    return mat


if __name__ == "__main__":
    chunks, n_pages, fp = build_or_load_chunks(force=True)
    print(f"Indexed {n_pages} PDF pages -> {len(chunks)} chunks (fp={fp})")
    emb = build_or_load_embeddings(chunks, fp, force=True)
    print(f"Built embeddings matrix: shape={emb.shape}, dtype={emb.dtype}")
