# CampusVault AI — 100% On-Device Campus Document Assistant

An open-source, fully local **document QA assistant** powered by a **1.54B-parameter small language model** (`Qwen2.5-1.5B-Instruct`, `Q4_K_M` GGUF, Apache-2.0) running on a standard **8 GB CPU-only laptop** — **zero paid APIs, zero cloud calls, and verifiable PDF page citations for every answer**.

Built, honestly benchmarked over a **157-page official AICTE B.Tech CSE (AI & Data Science) curriculum PDF**, paired with a **public-data scoring model of 25 private Indian universities**, and pitched in a **3-minute Vice Chancellor demo video**.

---

## Run It Locally in Under 10 Minutes

### Prerequisites
- Python 3.12+ (or [`uv`](https://docs.astral.sh/uv/))
- ~2 GB free disk space & ~2.5 GB available RAM
- Internet only **once** during setup to download the open-source GGUF & ONNX embedding models (zero internet needed at runtime!)

### Windows (PowerShell)
```powershell
git clone <your-repo-url>
cd campus-ai-assistant
.\setup.ps1
.\.venv\Scripts\uvicorn.exe src.server:app --host 127.0.0.1 --port 8000
```
Open **http://127.0.0.1:8000** in your browser.

### macOS / Linux
```bash
git clone <your-repo-url>
cd campus-ai-assistant
chmod +x setup.sh && ./setup.sh
./.venv/bin/uvicorn src.server:app --host 127.0.0.1 --port 8000
```
Open **http://127.0.0.1:8000** in your browser.

### CLI Mode (No Browser)
```bash
./.venv/Scripts/python.exe -m src.cli --mode hybrid --question "How many total credits are proposed for B.Tech AI and Data Science?"
```

---

## Part A — Architecture (100% On-Device)

```
AICTE 157-page PDF
   │
   ▼  PyMuPDF page-preserving extraction + 220-word chunking (45-word overlap)
224 Indexed Chunks  (cached on disk; 0.02s reload)
   │
   ├──► BM25Okapi keyword index          (v1 baseline)
   └──► BAAI/bge-small-en-v1.5 ONNX      (v2 hybrid via Reciprocal Rank Fusion, k=60)
   │
   ▼  Top-3 passages with [PDF Page X] + verbatim excerpts
Local llama.cpp llama-server.exe (127.0.0.1:8089, CPU-only)
   │  Qwen2.5-1.5B-Instruct Q4_K_M GGUF (1.54B params, Apache-2.0)
   ▼
Answer + [Page X] Citation Pills + Latency / RSS RAM / Cloud Calls: 0
```

- **Document:** [docs/aicte_aids_curriculum.pdf](docs/aicte_aids_curriculum.pdf) — Official **2021 AICTE Model Curriculum for UG Degree Course in CSE (Artificial Intelligence & Data Science)**, **157 pages**.
- **Privacy:** `llama-server` binds strictly to loopback (`127.0.0.1`). Zero external requests are made during QA.

---

## Part B — Honest Evaluation & Single-Variable Ablation

25 hand-written test questions (**10 Easy**, **10 Hard**, **5 Unanswerable traps**), evaluated strictly on the same 8 GB CPU-only laptop (`Intel 12th-gen, no GPU`). **Only one variable changed:** retrieval method (`BM25` → `Hybrid BM25 + BGE-small RRF`).

| Metric | v1: BM25 Baseline | v2: Hybrid RRF | Change |
| :--- | :---: | :---: | :---: |
| **Overall Accuracy (25 Qs)** | **14.5 / 25 (58.0%)** | **17.0 / 25 (68.0%)** | **+10.0 pts** |
| Easy (10 Qs) | 7.0 / 10 (70.0%) | 8.0 / 10 (80.0%) | +10.0 pts |
| Hard (10 Qs) | 2.5 / 10 (25.0%) | 4.0 / 10 (40.0%) | +15.0 pts |
| Unanswerable Refusal (5 Qs) | 5.0 / 5 (100.0%) | 5.0 / 5 (100.0%) | 0.0 pts |
| **Retrieval Hit Rate (20 ans.)** | **90.0% (18/20)** | **95.0% (19/20)** | **+5.0 pts** |
| **Hallucination Rate (25 Qs)** | **12.0% (3/25)** | **8.0% (2/25)** | **−4.0 pts** |
| Hallucinations on Traps (5 Qs) | 0 / 5 (0.0%) | 0 / 5 (0.0%) | 0 |
| False Refusals (20 ans.) | 7 / 20 (35.0%) | 5 / 20 (25.0%) | −2 refusals |
| Avg Response Time | 7.21 s | 6.90 s | −0.31 s |
| Avg Retrieval Time | 1.3 ms | 72.5 ms | +71.2 ms |
| Peak Combined RSS (Python + SLM) | 2,032.6 MB | 2,276.7 MB | +244.1 MB |
| Cloud API Calls | 0 | 0 | 0 |

**Full evaluation artifacts:**
- [eval/evaluation_sheet.xlsx](eval/evaluation_sheet.xlsx) — Interactive workbook with live formulas (`Before vs After Summary` + all 25 Q&As)
- [eval/evaluation_sheet.csv](eval/evaluation_sheet.csv) — Flat CSV export
- [eval/EVALUATION_REPORT.md](eval/EVALUATION_REPORT.md) — Full analysis + **3 worst failures & next fixes**

Reproduce the full benchmark anytime:
```bash
./.venv/Scripts/python.exe eval/run_eval.py --modes bm25 hybrid
./.venv/Scripts/python.exe eval/score_eval.py
```

---

## Part C — Top 25 Private Universities in India (AI-Enabled Campus Fit)

Scored strictly from **public data** (NIRF 2025, NAAC cycles, published tuition fees, and official AI/NVIDIA DGX lab announcements).

**Top 5 Enterprise Fit:**
1. **BITS Pilani** — `94.60 / 100` (NIRF 2025 Engg #11, Univ #7, NAAC A++ 3.68, mandatory 1st-year AI coursework)
2. **Manipal Academy of Higher Education (MAHE)** — `93.10 / 100` (NIRF 2025 Univ #3, NAAC A++ 3.65, clinical + AI scale)
3. **Vellore Institute of Technology (VIT)** — `92.50 / 100` (NIRF 2025 Engg #16, Univ #14, NAAC A++ 3.66, 40k+ scale)
4. **SRM Institute of Science & Technology** — `92.40 / 100` (NIRF 2025 Engg #14, NAAC A++ 3.58, 50k+ scale, Chennai hub)
5. **Amrita Vishwa Vidyapeetham** — `91.90 / 100` (NIRF 2025 Univ #8, Engg #23, NAAC A++ 3.70, Indian-language NLP research)

**Fast-Pilot DGX Wedge:** **Bennett University (#10)**, **Mahindra University**, **Dayananda Sagar University (DSU)**, and **Graphic Era** already operate public NVIDIA DGX labs — ideal for fast 4-week proof-of-value pilots.

- [data/india_private_universities_ai_score.xlsx](data/india_private_universities_ai_score.xlsx) (live formula-driven workbook)
- [data/india_private_universities_ai_score.csv](data/india_private_universities_ai_score.csv)
- [data/SCORING_METHODOLOGY.md](data/SCORING_METHODOLOGY.md)

---

## Part D — 3-Minute Vice Chancellor Pitch Video

- [pitch/demo_pitch_3min.mp4](pitch/demo_pitch_3min.mp4) — ~3-minute narrated pitch with live-captured assistant screens, real benchmark charts, and Top-8 university scorecard (100% locally generated via Kokoro-82M TTS + headless Chrome + FFmpeg).
- [pitch/PITCH_SCRIPT.md](pitch/PITCH_SCRIPT.md) — Clean standalone script.

---

## One-Page Note

See [ONE_PAGE_NOTE.md](ONE_PAGE_NOTE.md) for tools used, time spent, and the Week 1 roadmap.
