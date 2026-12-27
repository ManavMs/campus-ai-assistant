# One-Page Note — Tools Used, Time Spent & Week 1 Plan

**Project:** CampusVault AI (100% On-Device Campus Document Assistant)  
**Target:** Build, measure honestly, size the Indian private university market, and pitch to a Vice Chancellor.

---

## 1. Tools & Stack Used

| Layer | Choice | Why |
| :--- | :--- | :--- |
| **Local SLM (<4B)** | `Qwen2.5-1.5B-Instruct` (`Q4_K_M` GGUF, 1.54B params, Apache-2.0) | Runs smoothly on an 8 GB CPU-only laptop (~1.8–2.3 GB total RSS); strong instruction-following for its size. |
| **Inference Runtime** | Official `llama.cpp` `llama-server.exe` (`b13731`, Windows CPU x64) | Prebuilt `llama-cpp-python` 0.3.38 wheel threw `0xc000001d` (illegal instruction / AVX-512 mismatch on Intel 12th-gen). Switching to official multi-ISA `llama-server` fixed it immediately with zero compilation. |
| **PDF & Chunking** | `PyMuPDF` (`pymupdf`) | Fast, clean page-by-page extraction across 157 pages with running-header cleanup and printed-page tracking. |
| **Retrieval (v1 vs v2)** | `rank-bm25` (`BM25Okapi`) vs Hybrid + `fastembed` (`BAAI/bge-small-en-v1.5` ONNX) | Zero PyTorch bloat (~130 MB ONNX model, +244 MB RSS, 72 ms avg retrieval). |
| **Backend & UI** | `FastAPI` + `uvicorn` + single-file HTML/CSS/JS | Lightweight (<50 MB overhead), instant reload, interactive retrieval toggle, highlighted `[Page X]` pills, live RSS & latency badges. |
| **Eval & Data** | Python, `psutil`, `openpyxl` (live Excel formulas), `csv` | Exact combined RSS (Python + `llama-server.exe`), reproducible logs, interactive Excel sheets. |
| **Pitch Video** | `Kokoro-82M` (local neural TTS) + headless Google Chrome + `FFmpeg` | 100% local production of a crisp 1280×720 3-minute narrated MP4 with live captured answers and data charts. |
| **AI Assistance** | Antigravity agent (coding, web verification, benchmark automation) | Accelerated scaffolding, public data lookup, and video pipeline; every benchmark number comes from real local runs. |

---

## 2. Honest Time Breakdown (~6–7 Hours Equivalent Engineering Effort)

- **Environment, PDF sourcing & local SLM runtime fix** (incl. diagnosing `0xc000001d` & switching to `llama-server.exe`): **~1.2 hrs**
- **RAG assistant, indexing pipeline, CLI & FastAPI web UI**: **~1.5 hrs**
- **25-question test suite, 50 real local CPU generations & manual answer auditing**: **~1.5 hrs**
- **Part C public-data research & live-formula Excel scoring of 25 Indian private universities**: **~1.0 hr**
- **Part D pitch script, live UI capture, Kokoro voiceover & FFmpeg MP4 assembly**: **~1.0 hr**
- **Documentation (`README.md`, reports, packaging)**: **~0.5 hr**

---

## 3. What I Would Build in Week 1 With You

1. **Days 1–2 — Fix the Top 3 Measured Failures (Accuracy 68% → 85%+):**
   - Replace flat `get_text("text")` with **table-aware Markdown PDF extraction** so multi-column credit tables (`H07`) stay row-aligned.
   - Calibrate the **double-refusal prompt** and use **section/table-boundary chunking** so the model stops over-refusing valid tables (`H01`, `H05`, `H06`, `E10`).
   - Add **neighbor-chunk expansion + course-code metadata prefixes** to solve cross-page lookups (`E09`).
2. **Day 3 — Multi-Document & Zero-Trust Campus Controls:**
   - Upload/switch multiple PDFs (exam rules, NAAC SSR, syllabus, fee handbook) with per-department collections and automatic document versioning.
   - Add an automated **"Network Off" self-test** button in the UI so IT Security can verify zero egress during demos.
3. **Day 4 — Expand Eval Harness & Model Ladder:**
   - Grow the eval set to **100 real questions** (including Hinglish / paraphrased student queries) and benchmark **Qwen2.5-3B-Instruct** & **Llama-3.2-3B-Instruct** on 16 GB lab PCs / single-GPU DGX nodes for customers with more headroom.
4. **Day 5 — First Pilot Outreach (DGX Wedge):**
   - Package a clean 1-click installer + 1-page pilot charter and send personalized demos using our **Part C** shortlist — starting with **Bennett University**, **Mahindra University**, and **Dayananda Sagar University** (all already running NVIDIA DGX labs) alongside outreach to **Top 5** targets (**BITS Pilani, MAHE, VIT, SRM, Amrita**).
