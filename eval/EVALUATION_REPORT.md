# Part B — On-Device Evaluation Report

**Document:** Official AICTE Model Curriculum — B.Tech CSE (AI & Data Science, 2021), **157 pages** (224 chunks, 220 words / 45-word overlap)  
**Model:** `Qwen2.5-1.5B-Instruct` (`Q4_K_M` GGUF, 1.54B parameters, Apache-2.0) running via official `llama.cpp` `llama-server.exe` (CPU-only, loopback `127.0.0.1`)  
**Hardware:** Intel 12th-gen CPU laptop (12 logical threads), **8.3 GB total RAM**, no NVIDIA GPU  
**Single Variable Changed:** **Retrieval Method** only — `v1` **BM25 keyword search** → `v2` **Hybrid BM25 + dense semantic embeddings (`BAAI/bge-small-en-v1.5` ONNX) with Reciprocal Rank Fusion (RRF, k=60)**. Same model, same chunks, same prompt, same `top_k=3`, same `temperature=0.1`.  
**Test Suite:** 25 hand-written questions (10 Easy, 10 Hard, 5 Unanswerable traps). Strict audit rubric: `1.0` Correct, `0.5` Partial, `0.0` Wrong / False Refusal.

---

## Before vs After Comparison Table

| Metric | v1: BM25 Baseline | v2: Hybrid RRF | Change |
| :--- | :---: | :---: | :---: |
| **Overall Accuracy (25 Qs)** | **14.5 / 25 (58.0%)** | **17.0 / 25 (68.0%)** | **+10.0 pts** |
| Easy (10 Qs) | 7.0 / 10 (70.0%) | 8.0 / 10 (80.0%) | +10.0 pts |
| Hard (10 Qs) | 2.5 / 10 (25.0%) | 4.0 / 10 (40.0%) | +15.0 pts |
| Unanswerable Traps (5 Qs) | 5.0 / 5 (100.0%) | 5.0 / 5 (100.0%) | 0.0 pts (perfect) |
| **Retrieval Hit Rate (20 ans.)** | **90.0% (18/20)** | **95.0% (19/20)** | **+5.0 pts** |
| **Hallucination Rate (25 Qs)** | **3/25 (12.0%)** | **2/25 (8.0%)** | **-4.0 pts** |
| Hallucinations on Traps (5 Qs) | 0 / 5 (0.0%) | 0 / 5 (0.0%) | 0 |
| False Refusals (20 ans. Qs) | 7 / 20 (35.0%) | 5 / 20 (25.0%) | -2 refusals |
| Avg Response Time (s) | 7.21s | 6.895s | -0.315s |
| Avg Retrieval Time (ms) | 1.3 ms | 72.5 ms | +71.2 ms |
| Peak Combined RSS (MB) | 2032.6 MB | 2276.7 MB | +244.1 MB |
| Cloud API Calls | 0 | 0 | 0 |

**Key takeaway:** Switching strictly from BM25 to Hybrid RRF lifted retrieval hit rate from **90% → 95%**, lifted overall accuracy by **+10.0 percentage points (58% → 68%)**, cut hallucinations from **12% → 8%**, and turned **E04** (induction duration), **H08** (PE-III/PE-IV options), and **H10** (Hastie & Bishop refs) into wins — all for **+244 MB RAM** and **+71 ms retrieval overhead**.

---

## Three Worst Failures & What We Would Fix Next

### 1. H07 — Multi-Column Table Misread & Hallucination (Critical)
- **Question:** *"How many total credits are in Semester III and which course in Semester III has the highest credits?"*
- **Expected:** `27.5 total credits`; highest-credit course is `BS201 Mathematics-III (4 credits)` (PDF p.25).
- **v1 BM25:** Missed p.25 entirely and fabricated *"15 total credits, PC302 Data and Internet Security = 4 credits."*
- **v2 Hybrid RRF:** Successfully retrieved **PDF p.25**, yet still misread the flattened whitespace table as *"13 total credits, HS201 Effective Technical Communication = 3 credits."*
- **Fix Next:** Switch PDF ingestion from plain `get_text("text")` to **table-aware Markdown extraction** (`pymupdf4llm` or `pdfplumber` row/column preservation) so every row stays aligned with column headers (`Credits`, `L-T-P`, `Semester`) before chunking.

### 2. H01 / H05 / H06 — Systematic Over-Refusal on Valid Retrieved Tables
- **Questions:** List Audit Courses (`H01`, p.20), list EEC courses (`H05`, p.19), list Section E industry activities (`H06`, p.20).
- **Expected:** Direct multi-item lists already present on the retrieved pages.
- **Actual (both v1 & v2):** *"Not found in the provided document."* — accounting for **5 of the remaining 8 misses** in v2!
- **Root Cause:** Two compounding issues: (a) we repeated the strict refusal instruction in **both** the system prompt and user message, making a 1.5B model overly timid when summarizing multi-row tables; and (b) 220-word fixed chunking sliced right across the middle of page 19–20 summary tables.
- **Fix Next:** (1) Chunk by **semantic page/section boundary** (never split tables mid-row) and increase `CHUNK_WORDS` to ~400 or preserve full-table blocks; (2) calibrate the prompt so the model *extracts partial facts if present* and reserves refusal strictly for absent topics; (3) test **Qwen2.5-3B-Instruct (Q4_K_M)** on 16 GB laptops.

### 3. E09 — Cross-Page Retrieval Miss (Machine Learning PC208 Textbooks)
- **Question:** *"Name the two textbooks listed for Machine Learning (PC208)."*
- **Expected:** Kevin Murphy (2012) & Jeeva Jose (2020) — located on **PDF p.96**, while the course header `PC208` is at the bottom of **PDF p.95**.
- **Actual (both v1 & v2):** Retrieved `p.95` (course title/syllabus) but missed `p.96` (Text Books list), so the model honestly refused.
- **Fix Next:** Add **neighbor-chunk expansion** (when chunk `k` scores top-1, automatically append chunk `k+1` from the following page if its header continues) AND prepend parent course-code metadata (`[Course: PC208 Machine Learning]`) onto every continuation chunk during indexing.

---

## Files Generated
- [evaluation_sheet.xlsx](evaluation_sheet.xlsx) — Interactive Excel workbook with live formulas (`Before vs After Summary` + `All 25 Questions`)
- [evaluation_sheet.csv](evaluation_sheet.csv) — Flat CSV of all 25 questions, outputs, timings, and audit scores
- [results_v1_bm25.json](results_v1_bm25.json) & [results_v2_hybrid.json](results_v2_hybrid.json) — Raw unmodified run logs
