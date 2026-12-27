"""Interactive CLI for the on-device campus AI assistant."""
from __future__ import annotations

import argparse

from .assistant import CampusAssistant


def main() -> None:
    parser = argparse.ArgumentParser(description="On-device campus document QA assistant (100% local).")
    parser.add_argument("--mode", choices=["bm25", "hybrid"], default="hybrid", help="Retrieval method")
    parser.add_argument("--top-k", type=int, default=3, help="Number of passages to retrieve")
    parser.add_argument("--question", type=str, default="", help="Optional single question (non-interactive)")
    args = parser.parse_args()

    print("Loading document index and local SLM (Qwen2.5-1.5B-Instruct Q4_K_M)...")
    assistant = CampusAssistant()
    print(
        f"Ready! {assistant.num_pages} PDF pages | {len(assistant.chunks)} chunks | "
        f"Mode: {args.mode} | RAM: {assistant.startup_rss_mb} MB | Cloud calls: 0\n"
    )

    def handle(q: str) -> None:
        resp = assistant.ask(q, mode=args.mode, top_k=args.top_k)
        print(f"\nAnswer ({resp.total_s}s | {resp.tokens_per_sec} tok/s | RSS {resp.process_rss_mb} MB):")
        print(resp.answer)
        print("\nSources used:")
        for p in resp.passages:
            snippet = p["text"].replace("\n", " ")[:220]
            print(f"  - [PDF Page {p['pdf_page']}] (score {p['score']}) {snippet}...")
        print("-" * 72)

    if args.question:
        handle(args.question)
        return

    print("Ask a question about the AICTE B.Tech CSE (AI&DS) curriculum. Type 'exit' to quit.\n")
    while True:
        try:
            q = input("You> ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if not q:
            continue
        if q.lower() in {"exit", "quit", "q"}:
            break
        handle(q)


if __name__ == "__main__":
    main()
