"""Lightweight local FastAPI web server for the on-device campus AI assistant."""
from __future__ import annotations

import os
from dataclasses import asdict
from pathlib import Path
from typing import Literal

import psutil
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from .assistant import CampusAssistant
from .config import DEFAULT_PDF_PATH, EVAL_DIR, TOP_K, WEB_DIR

app = FastAPI(title="Campus AI Assistant (100% On-Device)", version="1.0.0")
_assistant: CampusAssistant | None = None


def get_assistant() -> CampusAssistant:
    global _assistant
    if _assistant is None:
        _assistant = CampusAssistant()
    return _assistant


class AskRequest(BaseModel):
    question: str = Field(..., min_length=2, max_length=600)
    mode: Literal["bm25", "hybrid"] = "hybrid"
    top_k: int = Field(default=TOP_K, ge=1, le=6)


@app.on_event("startup")
def startup_load() -> None:
    get_assistant()


@app.get("/api/health")
def health() -> dict:
    a = get_assistant()
    proc = psutil.Process(os.getpid())
    vm = psutil.virtual_memory()
    return {
        "status": "ok",
        "on_device": True,
        "cloud_calls": 0,
        "document": a.doc_name,
        "pdf_pages": a.num_pages,
        "chunks": len(a.chunks),
        "model": a.llm.model_name if a.llm else "not loaded",
        "parameters": "1.54B (Q4_K_M GGUF)",
        "license": "Apache-2.0",
        "rss_mb": a.llm.memory_rss_mb() if a.llm else round(proc.memory_info().rss / (1024 * 1024), 1),
        "system_ram_total_gb": round(vm.total / 1e9, 1),
        "system_ram_avail_gb": round(vm.available / 1e9, 1),
    }


@app.post("/api/ask")
def ask(req: AskRequest) -> dict:
    a = get_assistant()
    try:
        resp = a.ask(req.question.strip(), mode=req.mode, top_k=req.top_k)
        return asdict(resp)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@app.get("/api/pdf")
def serve_pdf():
    if not DEFAULT_PDF_PATH.exists():
        raise HTTPException(status_code=404, detail="PDF not found")
    return FileResponse(str(DEFAULT_PDF_PATH), media_type="application/pdf", filename=DEFAULT_PDF_PATH.name)


@app.get("/api/eval-summary")
def eval_summary() -> dict:
    p = EVAL_DIR / "summary.json"
    if not p.exists():
        return {"available": False}
    import json

    return {"available": True, "summary": json.loads(p.read_text(encoding="utf-8"))}


@app.get("/")
def index():
    return FileResponse(str(WEB_DIR / "index.html"))


if WEB_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(WEB_DIR)), name="static")
