"""Run all 25 test questions through v1 (BM25) and v2 (Hybrid RRF) on the local SLM."""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from dataclasses import asdict
from pathlib import Path

import psutil

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.assistant import CampusAssistant
from src.config import EVAL_DIR, TOP_K


def run_mode(assistant: CampusAssistant, questions: list[dict], mode: str, out_path: Path) -> dict:
    proc = psutil.Process(os.getpid())
    vm_before = psutil.virtual_memory()
    peak_rss_mb = proc.memory_info().rss / (1024 * 1024)

    records = []
    t_suite = time.perf_counter()

    for i, item in enumerate(questions, start=1):
        resp = assistant.ask(item["question"], mode=mode, top_k=TOP_K)
        peak_rss_mb = max(peak_rss_mb, resp.process_rss_mb)

        expected_pages = set(item["expected_pages"])
        retrieved_pages = set(resp.source_pages)
        retrieval_hit = None
        if expected_pages:
            retrieval_hit = len(expected_pages & retrieved_pages) > 0

        rec = {
            "id": item["id"],
            "category": item["category"],
            "question": item["question"],
            "expected_answer": item["expected_answer"],
            "expected_pages": item["expected_pages"],
            "key_facts": item["key_facts"],
            "answer": resp.answer,
            "retrieved_pages": resp.source_pages,
            "retrieval_hit": retrieval_hit,
            "retrieval_ms": resp.retrieval_ms,
            "generation_s": resp.generation_s,
            "total_s": resp.total_s,
            "prompt_tokens": resp.prompt_tokens,
            "completion_tokens": resp.completion_tokens,
            "tokens_per_sec": resp.tokens_per_sec,
            "process_rss_mb": resp.process_rss_mb,
            "top_snippets": [
                {
                    "pdf_page": p["pdf_page"],
                    "score": p["score"],
                    "bm25_score": p["bm25_score"],
                    "dense_score": p["dense_score"],
                    "excerpt": p["text"][:260].replace("\n", " "),
                }
                for p in resp.passages
            ],
        }
        records.append(rec)
        print(
            f"[{mode}] {i:02d}/{len(questions)} {item['id']} ({item['category'][:4]}) "
            f"| {resp.total_s:5.2f}s | pages={resp.source_pages} | hit={retrieval_hit} "
            f"| RSS={resp.process_rss_mb}MB",
            flush=True,
        )

    vm_after = psutil.virtual_memory()
    avg_total = round(sum(r["total_s"] for r in records) / len(records), 3)
    avg_ret_ms = round(sum(r["retrieval_ms"] for r in records) / len(records), 1)
    avg_tps = round(sum(r["tokens_per_sec"] for r in records) / len(records), 2)
    answerable = [r for r in records if r["retrieval_hit"] is not None]
    hit_rate = round(sum(1 for r in answerable if r["retrieval_hit"]) / len(answerable) * 100, 1)

    payload = {
        "mode": mode,
        "model": assistant.llm.model_name if assistant.llm else "",
        "top_k": TOP_K,
        "num_questions": len(records),
        "suite_wall_s": round(time.perf_counter() - t_suite, 2),
        "avg_latency_s": avg_total,
        "avg_retrieval_ms": avg_ret_ms,
        "avg_tokens_per_sec": avg_tps,
        "peak_rss_mb": round(peak_rss_mb, 1),
        "startup_rss_mb": assistant.startup_rss_mb,
        "system_ram_total_gb": round(vm_before.total / 1e9, 1),
        "system_ram_avail_start_gb": round(vm_before.available / 1e9, 2),
        "system_ram_avail_end_gb": round(vm_after.available / 1e9, 2),
        "retrieval_hit_rate_pct": hit_rate,
        "cloud_calls": 0,
        "results": records,
    }
    out_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Saved {out_path} | avg={avg_total}s | hit={hit_rate}% | peak_rss={peak_rss_mb:.1f} MB\n", flush=True)
    return payload


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--modes", nargs="+", choices=["bm25", "hybrid"], default=["bm25", "hybrid"])
    args = parser.parse_args()

    questions = json.loads((EVAL_DIR / "questions.json").read_text(encoding="utf-8"))
    print(f"Loading CampusAssistant ({len(questions)} questions)...", flush=True)
    assistant = CampusAssistant()
    print(f"Loaded in {assistant.index_load_s}s | startup RSS={assistant.startup_rss_mb} MB\n", flush=True)

    for mode in args.modes:
        fname = "results_v1_bm25.json" if mode == "bm25" else "results_v2_hybrid.json"
        run_mode(assistant, questions, mode, EVAL_DIR / fname)


if __name__ == "__main__":
    main()
