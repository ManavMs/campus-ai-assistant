"""Local GGUF small language model wrapper using official llama.cpp llama-server (100% offline)."""
from __future__ import annotations

import atexit
import os
import shutil
import subprocess
import time
from dataclasses import dataclass
from pathlib import Path
from typing import List

import psutil
import requests

from .config import (
    BIN_DIR,
    LLAMA_SERVER_PORT,
    MAX_NEW_TOKENS,
    MODEL_FILENAME,
    MODEL_PATH,
    MODEL_REPO,
    MODELS_DIR,
    N_CTX,
    SYSTEM_PROMPT,
    TEMPERATURE,
)


@dataclass
class GenerationResult:
    answer: str
    latency_s: float
    prompt_tokens: int
    completion_tokens: int
    tokens_per_sec: float


def ensure_model_downloaded(model_path: Path = MODEL_PATH) -> Path:
    if model_path.exists() and model_path.stat().st_size > 100_000_000:
        return model_path
    from huggingface_hub import hf_hub_download

    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    downloaded = hf_hub_download(
        repo_id=MODEL_REPO,
        filename=MODEL_FILENAME,
        local_dir=str(MODELS_DIR),
    )
    return Path(downloaded)


def _find_llama_server() -> Path | None:
    candidates = [
        BIN_DIR / "llama-server.exe",
        BIN_DIR / "llama-server",
    ]
    for c in candidates:
        if c.exists():
            return c
    which = shutil.which("llama-server")
    return Path(which) if which else None


class LocalSLM:
    """Manages a loopback-only llama-server subprocess for fast, portable, crash-free CPU inference."""

    def __init__(
        self,
        model_path: Path = MODEL_PATH,
        n_ctx: int = N_CTX,
        n_threads: int | None = None,
        port: int = LLAMA_SERVER_PORT,
    ):
        resolved = ensure_model_downloaded(model_path)
        self.model_path = resolved
        self.model_name = resolved.name
        self.n_threads = n_threads or max(2, min(8, (os.cpu_count() or 4) - 2))
        self.base_url = f"http://127.0.0.1:{port}"
        self._proc: subprocess.Popen | None = None
        self._owns_proc = False

        # Reuse already running loopback server if healthy
        if self._is_healthy():
            return

        binary = _find_llama_server()
        if binary is None:
            raise FileNotFoundError(
                "llama-server binary not found in bin/llama/ or PATH. Run setup.ps1 / setup.sh."
            )

        cmd = [
            str(binary),
            "-m", str(resolved),
            "--host", "127.0.0.1",
            "--port", str(port),
            "-c", str(n_ctx),
            "-t", str(self.n_threads),
            "-ngl", "0",
            "--no-webui",
        ]
        creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        self._proc = subprocess.Popen(
            cmd,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            creationflags=creationflags,
        )
        self._owns_proc = True
        atexit.register(self.close)

        deadline = time.time() + 90
        while time.time() < deadline:
            if self._proc.poll() is not None:
                raise RuntimeError(f"llama-server exited early with code {self._proc.returncode}")
            if self._is_healthy():
                return
            time.sleep(0.4)
        self.close()
        raise TimeoutError("llama-server did not become ready within 90s.")

    def _is_healthy(self) -> bool:
        try:
            r = requests.get(f"{self.base_url}/health", timeout=1.5)
            return r.status_code == 200
        except Exception:
            return False

    def memory_rss_mb(self) -> float:
        """Exact combined RSS (MB) of Python caller + local llama-server child process."""
        total = psutil.Process(os.getpid()).memory_info().rss
        if self._proc is not None and self._proc.poll() is None:
            try:
                total += psutil.Process(self._proc.pid).memory_info().rss
            except psutil.Error:
                pass
        else:
            # Find external loopback llama-server process if reused
            for p in psutil.process_iter(["name", "memory_info"]):
                try:
                    if p.info["name"] and "llama-server" in p.info["name"].lower():
                        total += p.info["memory_info"].rss
                        break
                except psutil.Error:
                    continue
        return round(total / (1024 * 1024), 1)

    def close(self) -> None:
        if self._owns_proc and self._proc is not None and self._proc.poll() is None:
            self._proc.terminate()
            try:
                self._proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self._proc.kill()
            self._owns_proc = False

    def answer_from_passages(
        self,
        question: str,
        context_blocks: List[str],
        temperature: float = TEMPERATURE,
        max_tokens: int = MAX_NEW_TOKENS,
    ) -> GenerationResult:
        context_str = "\n\n---\n\n".join(context_blocks)
        user_msg = (
            f"Document Excerpts:\n{context_str}\n\n"
            f"Question: {question}\n\n"
            "Answer concisely using ONLY the excerpts above. Cite exact [Page X] references. "
            "If the answer is not present in the excerpts, say: 'Not found in the provided document.'"
        )

        payload = {
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_msg},
            ],
            "temperature": temperature,
            "max_tokens": max_tokens,
            "top_p": 0.9,
            "repeat_penalty": 1.08,
        }

        t0 = time.perf_counter()
        r = requests.post(f"{self.base_url}/v1/chat/completions", json=payload, timeout=180)
        r.raise_for_status()
        elapsed = time.perf_counter() - t0
        data = r.json()

        answer = (data["choices"][0]["message"]["content"] or "").strip()
        usage = data.get("usage", {})
        timings = data.get("timings", {})
        p_tok = int(usage.get("prompt_tokens", timings.get("prompt_n", 0)))
        c_tok = int(usage.get("completion_tokens", timings.get("predicted_n", 0)))
        tps = round(
            float(timings.get("predicted_per_second", 0.0))
            or (c_tok / elapsed if elapsed > 0 and c_tok > 0 else 0.0),
            2,
        )
        return GenerationResult(
            answer=answer,
            latency_s=round(elapsed, 3),
            prompt_tokens=p_tok,
            completion_tokens=c_tok,
            tokens_per_sec=tps,
        )
