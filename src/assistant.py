"""End-to-end on-device RAG QA assistant."""
from __future__ import annotations

import os
import time
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import List

import psutil

from .config import DEFAULT_DOC_NAME, DEFAULT_PDF_PATH, MODEL_PATH, TOP_K
from .ingest import build_or_load_chunks
from .llm import LocalSLM
from .retriever import DocumentRetriever, RetrievalMode, RetrievedPassage


@dataclass
class AssistantResponse:
    question: str
    answer: str
    mode: str
    source_pages: List[int]
    passages: List[dict]
    retrieval_ms: float
    generation_s: float
    total_s: float
    prompt_tokens: int
    completion_tokens: int
    tokens_per_sec: float
    process_rss_mb: float
    model_name: str
    cloud_calls: int = 0


def _rss_mb() -> float:
    return round(psutil.Process(os.getpid()).memory_info().rss / (1024 * 1024), 1)


class CampusAssistant:
    def __init__(
        self,
        pdf_path: Path = DEFAULT_PDF_PATH,
        model_path: Path = MODEL_PATH,
        load_llm: bool = True,
        enable_dense: bool = True,
    ):
        self.pdf_path = Path(pdf_path)
        self.doc_name = DEFAULT_DOC_NAME if self.pdf_path.name == DEFAULT_PDF_PATH.name else self.pdf_path.name
        t0 = time.perf_counter()
        self.chunks, self.num_pages, self.fingerprint = build_or_load_chunks(self.pdf_path)
        self.retriever = DocumentRetriever(self.chunks, self.fingerprint, enable_dense=enable_dense)
        self.index_load_s = round(time.perf_counter() - t0, 2)
        self.llm: LocalSLM | None = None
        if load_llm:
            self.llm = LocalSLM(model_path=model_path)
        self.startup_rss_mb = self.llm.memory_rss_mb() if self.llm else _rss_mb()

    def ask(
        self,
        question: str,
        mode: RetrievalMode = "hybrid",
        top_k: int = TOP_K,
    ) -> AssistantResponse:
        if self.llm is None:
            raise RuntimeError("Local SLM is not loaded.")

        t_total = time.perf_counter()
        t_ret = time.perf_counter()
        passages: List[RetrievedPassage] = self.retriever.retrieve(question, mode=mode, top_k=top_k)
        ret_ms = round((time.perf_counter() - t_ret) * 1000, 1)

        blocks = []
        for p in passages:
            label = f"[Page {p.pdf_page}" + (f" (printed p.{p.printed_page})" if p.printed_page else "") + "]"
            blocks.append(f"{label}\n{p.text}")

        gen = self.llm.answer_from_passages(question, blocks)
        total_s = round(time.perf_counter() - t_total, 3)

        source_pages = sorted({p.pdf_page for p in passages})
        return AssistantResponse(
            question=question,
            answer=gen.answer,
            mode=mode,
            source_pages=source_pages,
            passages=[asdict(p) for p in passages],
            retrieval_ms=ret_ms,
            generation_s=gen.latency_s,
            total_s=total_s,
            prompt_tokens=gen.prompt_tokens,
            completion_tokens=gen.completion_tokens,
            tokens_per_sec=gen.tokens_per_sec,
            process_rss_mb=self.llm.memory_rss_mb(),
            model_name=self.llm.model_name,
            cloud_calls=0,
        )
