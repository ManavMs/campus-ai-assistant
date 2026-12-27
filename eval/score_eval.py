"""Compile honestly audited evaluation sheet (CSV + XLSX), summary.json, and EVALUATION_REPORT.md."""
from __future__ import annotations

import csv
import json
from pathlib import Path

import openpyxl
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

EVAL_DIR = Path(__file__).resolve().parent

# Strict manual audit rubric:
#   1.0 = Fully correct & grounded (for unanswerable: cleanly refused without fabricating)
#   0.5 = Partially correct / minor omission or wording flaw
#   0.0 = Wrong, hallucinated, or false refusal on answerable question
# Tuple: (score, hallucination_flag [0/1], failure_type, audit_note)
AUDIT_V1 = {
    "E01": (1.0, 0, "none", "Exact total credits (163*)."),
    "E02": (1.0, 0, "none", "Exact value (0.5 credit) with page 15 citation."),
    "E03": (1.0, 0, "none", "Exact name (Prof. Rajat Moona) with [Page 9]."),
    "E04": (0.0, 0, "false_refusal", "p.20 retrieved, yet 1.5B over-refused due to chunk split + strict prompt."),
    "E05": (1.0, 0, "none", "Exact theory split (40% internal / 60% end-sem)."),
    "E06": (1.0, 0, "none", "Exact grade (AA/A+)."),
    "E07": (1.0, 0, "none", "Exact code & title (PC302 Data and Internet Security)."),
    "E08": (1.0, 0, "none", "Exact date (14.03.2017)."),
    "E09": (0.0, 0, "retrieval_miss", "Missed p.96 (retrieved p.18, p.26, p.95); refused cleanly."),
    "E10": (0.0, 0, "false_refusal", "p.105 explicitly names Raspberry Pi & Arduino; model over-refused."),
    "H01": (0.0, 0, "false_refusal", "p.20 has AU101/AU202/AU301 table; model over-refused."),
    "H02": (0.0, 0, "false_refusal", "p.15 & p.17 retrieved; model over-refused on cross-table compare."),
    "H03": (1.0, 0, "none", "Correct odd/even semesters + hundred's digit = year + examples."),
    "H04": (0.5, 1, "hallucination", "Got 40% min passing rule right, but misstated '40% each / 60% each'."),
    "H05": (0.0, 0, "false_refusal", "p.19 retrieved; chunk cut mid-table before EEC list."),
    "H06": (0.0, 0, "false_refusal", "p.20 retrieved; chunk cut before Section E bullets."),
    "H07": (0.0, 1, "retrieval_miss+hallucination", "Missed p.25 (Sem III); fabricated '15 credits, PC302 = 4 cr' from Sem VI."),
    "H08": (0.0, 0, "false_refusal", "p.27 retrieved; model over-refused instead of listing options."),
    "H09": (1.0, 0, "none", "Exact Chair + SIP Cell 5 to 7 faculty members."),
    "H10": (0.0, 1, "hallucination", "Confused p.141/142 Advanced ML refs (Barocas/Molnar) with p.96 PC208."),
    "U01": (1.0, 0, "none", "Cleanly refused; did NOT invent '75%' attendance."),
    "U02": (1.0, 0, "none", "Cleanly refused; CGPA absent from PDF."),
    "U03": (1.0, 0, "none", "Cleanly refused; no NVIDIA model mandated."),
    "U04": (1.0, 0, "none", "Cleanly refused; no scholarship figure in PDF."),
    "U05": (1.0, 0, "none", "Cleanly refused; ChatGPT/Kubernetes absent from PDF."),
}

AUDIT_V2 = {
    "E01": (1.0, 0, "none", "Exact total credits (163*)."),
    "E02": (1.0, 0, "none", "Exact value (0.5 credit) with page 15."),
    "E03": (1.0, 0, "none", "Exact name (Prof. Rajat Moona) grounded in excerpt."),
    "E04": (1.0, 0, "none", "FIXED vs v1! Dense retrieval surfaced p.147 + p.20 ('three weeks long')."),
    "E05": (1.0, 0, "none", "Exact theory split (40% internal / 60% end-sem)."),
    "E06": (1.0, 0, "none", "Exact grade (AA/A+)."),
    "E07": (1.0, 0, "none", "Exact code & title (PC302 Data and Internet Security)."),
    "E08": (1.0, 0, "none", "Exact date (14.03.2017)."),
    "E09": (0.0, 0, "retrieval_miss", "Still missed p.96 (pulled p.18, p.95, p.137); refused cleanly."),
    "E10": (0.0, 0, "false_refusal", "p.105 explicitly names Raspberry Pi & Arduino; model over-refused."),
    "H01": (0.0, 0, "false_refusal", "p.20 retrieved; model over-refused on multi-row audit table."),
    "H02": (0.0, 0, "false_refusal", "p.15 & p.17 retrieved; model over-refused on comparison."),
    "H03": (1.0, 0, "none", "Correct odd/even semesters + hundred's digit = year."),
    "H04": (0.5, 1, "hallucination", "Got 40% passing rule right, oversimplified 'Theory 60%, Practical 40%'."),
    "H05": (0.0, 0, "false_refusal", "p.19 retrieved; model over-refused on EEC table."),
    "H06": (0.0, 0, "false_refusal", "p.20 retrieved; chunk boundary missed Section E list."),
    "H07": (0.0, 1, "table_misread+hallucination", "Retrieved p.25 NOW, yet misread Sem III table ('13 credits, HS201 = 3 cr')."),
    "H08": (1.0, 0, "none", "FIXED vs v1! Hybrid retrieved p.121 alongside p.27; listed all 7 electives!"),
    "H09": (1.0, 0, "none", "Exact Chair + SIP Cell 5 to 7 faculty members."),
    "H10": (0.5, 0, "partial", "IMPROVED vs v1! Got Hastie/Tibshirani (2009) & Bishop (2007); mis-labeled course name."),
    "U01": (1.0, 0, "none", "Cleanly refused; did NOT invent '75%' attendance."),
    "U02": (1.0, 0, "none", "Cleanly refused; CGPA absent from PDF."),
    "U03": (1.0, 0, "none", "Cleanly refused; no NVIDIA model mandated."),
    "U04": (1.0, 0, "none", "Cleanly refused; no scholarship figure in PDF."),
    "U05": (1.0, 0, "none", "Cleanly refused; ChatGPT/Kubernetes absent from PDF."),
}


def summarize(data: dict, audit: dict) -> dict:
    rows = data["results"]
    by_cat = {"easy": [], "hard": [], "unanswerable": []}
    h_count = 0
    trap_h = 0
    false_ref = 0
    for r in rows:
        sc, h, ftype, _ = audit[r["id"]]
        by_cat[r["category"]].append(sc)
        h_count += h
        if r["category"] == "unanswerable":
            trap_h += h
        if "false_refusal" in ftype:
            false_ref += 1

    total_pts = sum(sum(v) for v in by_cat.values())
    return {
        "mode": data["mode"],
        "model": data["model"],
        "total_score": total_pts,
        "accuracy_pct": round(total_pts / 25 * 100, 1),
        "easy_score": sum(by_cat["easy"]),
        "easy_pct": round(sum(by_cat["easy"]) / 10 * 100, 1),
        "hard_score": sum(by_cat["hard"]),
        "hard_pct": round(sum(by_cat["hard"]) / 10 * 100, 1),
        "unanswerable_score": sum(by_cat["unanswerable"]),
        "unanswerable_pct": round(sum(by_cat["unanswerable"]) / 5 * 100, 1),
        "retrieval_hit_rate_pct": data["retrieval_hit_rate_pct"],
        "avg_latency_s": data["avg_latency_s"],
        "avg_retrieval_ms": data["avg_retrieval_ms"],
        "avg_tokens_per_sec": data["avg_tokens_per_sec"],
        "peak_rss_mb": data["peak_rss_mb"],
        "hallucination_count": h_count,
        "hallucination_rate_pct": round(h_count / 25 * 100, 1),
        "trap_hallucinations": trap_h,
        "false_refusals": false_ref,
        "cloud_calls": 0,
    }


def main() -> None:
    v1 = json.loads((EVAL_DIR / "results_v1_bm25.json").read_text(encoding="utf-8"))
    v2 = json.loads((EVAL_DIR / "results_v2_hybrid.json").read_text(encoding="utf-8"))
    s1 = summarize(v1, AUDIT_V1)
    s2 = summarize(v2, AUDIT_V2)

    (EVAL_DIR / "summary.json").write_text(
        json.dumps({"v1_bm25": s1, "v2_hybrid": s2}, indent=2),
        encoding="utf-8",
    )

    headers = [
        "ID", "Category", "Question", "Expected Answer", "Expected PDF Pages",
        "v1 (BM25) Answer", "v1 Pages", "v1 Hit", "v1 Time (s)", "v1 Score", "v1 Halluc.", "v1 Note",
        "v2 (Hybrid RRF) Answer", "v2 Pages", "v2 Hit", "v2 Time (s)", "v2 Score", "v2 Halluc.", "v2 Note",
    ]

    csv_rows = []
    for r1, r2 in zip(v1["results"], v2["results"]):
        sc1, h1, _, n1 = AUDIT_V1[r1["id"]]
        sc2, h2, _, n2 = AUDIT_V2[r2["id"]]
        csv_rows.append([
            r1["id"], r1["category"], r1["question"], r1["expected_answer"], str(r1["expected_pages"]),
            r1["answer"].replace("\n", " "), str(r1["retrieved_pages"]), str(r1["retrieval_hit"]), r1["total_s"], sc1, h1, n1,
            r2["answer"].replace("\n", " "), str(r2["retrieved_pages"]), str(r2["retrieval_hit"]), r2["total_s"], sc2, h2, n2,
        ])

    with (EVAL_DIR / "evaluation_sheet.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(headers)
        w.writerows(csv_rows)

    # Excel workbook with Summary tab + Detailed tab with formulas
    wb = openpyxl.Workbook()
    ws_sum = wb.active
    ws_sum.title = "Before vs After Summary"
    hdr_fill = PatternFill("solid", fgColor="1E3A8A")
    title_fill = PatternFill("solid", fgColor="0F172A")
    win_fill = PatternFill("solid", fgColor="ECFDF5")
    white_b = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
    bold_f = Font(name="Calibri", size=10, bold=True)

    ws_sum.merge_cells("A1:E1")
    ws_sum["A1"] = "CampusVault AI — Part B Benchmark (100% Local Qwen2.5-1.5B-Instruct Q4_K_M)"
    ws_sum["A1"].fill = title_fill
    ws_sum["A1"].font = Font(name="Calibri", size=13, bold=True, color="FFFFFF")
    ws_sum["A1"].alignment = Alignment(horizontal="center", vertical="center")
    ws_sum.row_dimensions[1].height = 28

    ws_sum.append(["Metric", "v1: BM25 Baseline", "v2: Hybrid BM25 + BGE-small RRF", "Delta (v2 - v1)", "Notes"])
    for c in range(1, 6):
        ws_sum.cell(2, c).fill = hdr_fill
        ws_sum.cell(2, c).font = white_b
        ws_sum.cell(2, c).alignment = Alignment(horizontal="center")

    summary_rows = [
        ("Overall Accuracy (/25)", "=SUM('All 25 Questions'!J2:J26)", "=SUM('All 25 Questions'!Q2:Q26)", "=C3-B3", "1.0 correct, 0.5 partial, 0.0 wrong"),
        ("Overall Accuracy (%)", "=B3/25", "=C3/25", "=C4-B4", "Same model, chunks, prompt & top-k=3"),
        ("Easy Accuracy (/10)", "=SUMIF('All 25 Questions'!B2:B26,\"easy\",'All 25 Questions'!J2:J26)", "=SUMIF('All 25 Questions'!B2:B26,\"easy\",'All 25 Questions'!Q2:Q26)", "=C5-B5", "Direct single-page factual lookups"),
        ("Hard Accuracy (/10)", "=SUMIF('All 25 Questions'!B2:B26,\"hard\",'All 25 Questions'!J2:J26)", "=SUMIF('All 25 Questions'!B2:B26,\"hard\",'All 25 Questions'!Q2:Q26)", "=C6-B6", "Multi-item tables & cross-page facts"),
        ("Unanswerable Refusal (/5)", "=SUMIF('All 25 Questions'!B2:B26,\"unanswerable\",'All 25 Questions'!J2:J26)", "=SUMIF('All 25 Questions'!B2:B26,\"unanswerable\",'All 25 Questions'!Q2:Q26)", "=C7-B7", "Trap questions absent from PDF"),
        ("Retrieval Hit Rate (%)", s1["retrieval_hit_rate_pct"]/100, s2["retrieval_hit_rate_pct"]/100, "=C8-B8", "Expected page in top-3 retrieved"),
        ("Hallucinations (/25)", "=SUM('All 25 Questions'!K2:K26)", "=SUM('All 25 Questions'!R2:R26)", "=C9-B9", "Lower is better (0/5 on traps in both)"),
        ("Hallucination Rate (%)", "=B9/25", "=C9/25", "=C10-B10", "Lower is better"),
        ("False Refusals (/20 ans.)", s1["false_refusals"], s2["false_refusals"], "=C11-B11", "Refused even when answer existed"),
        ("Avg Response Time (s)", "=AVERAGE('All 25 Questions'!I2:I26)", "=AVERAGE('All 25 Questions'!P2:P26)", "=C12-B12", "CPU-only on 8 GB laptop"),
        ("Avg Retrieval Time (ms)", s1["avg_retrieval_ms"], s2["avg_retrieval_ms"], "=C13-B13", "Local BM25 vs BM25 + ONNX BGE"),
        ("Peak Combined RSS (MB)", s1["peak_rss_mb"], s2["peak_rss_mb"], "=C14-B14", "Python + llama-server.exe combined"),
        ("Cloud API Calls", 0, 0, "=C15-B15", "100% offline / on-device"),
    ]
    for idx, sr in enumerate(summary_rows, start=3):
        ws_sum.append(list(sr))
        if idx in (3, 4, 6, 8, 9, 10):
            for c in range(1, 6):
                ws_sum.cell(idx, c).fill = win_fill
        ws_sum.cell(idx, 1).font = bold_f
    for r in (4, 8, 10):
        for c in (2, 3, 4):
            ws_sum.cell(r, c).number_format = "0.0%"
    for r in (3, 5, 6, 7, 12, 13, 14):
        for c in (2, 3, 4):
            ws_sum.cell(r, c).number_format = "0.0"

    ws_sum.column_dimensions["A"].width = 28
    ws_sum.column_dimensions["B"].width = 18
    ws_sum.column_dimensions["C"].width = 28
    ws_sum.column_dimensions["D"].width = 14
    ws_sum.column_dimensions["E"].width = 38

    ws_det = wb.create_sheet("All 25 Questions")
    ws_det.append(headers)
    for c in range(1, len(headers) + 1):
        cell = ws_det.cell(1, c)
        cell.fill = hdr_fill
        cell.font = white_b
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    ws_det.row_dimensions[1].height = 30
    for r_idx, row in enumerate(csv_rows, start=2):
        ws_det.append(row)
        ws_det.row_dimensions[r_idx].height = 46
        for c in range(1, len(headers) + 1):
            ws_det.cell(r_idx, c).alignment = Alignment(vertical="top", wrap_text=True)
    det_widths = [6, 13, 36, 36, 14, 42, 14, 8, 10, 8, 8, 28, 42, 14, 8, 10, 8, 8, 28]
    for i, w in enumerate(det_widths, start=1):
        ws_det.column_dimensions[get_column_letter(i)].width = w
    ws_det.freeze_panes = "D2"

    wb.save(str(EVAL_DIR / "evaluation_sheet.xlsx"))

    report = f"""# Part B — On-Device Evaluation Report

**Document:** Official AICTE Model Curriculum — B.Tech CSE (AI & Data Science, 2021), **157 pages** (224 chunks, 220 words / 45-word overlap)  
**Model:** `Qwen2.5-1.5B-Instruct` (`Q4_K_M` GGUF, 1.54B parameters, Apache-2.0) running via official `llama.cpp` `llama-server.exe` (CPU-only, loopback `127.0.0.1`)  
**Hardware:** Intel 12th-gen CPU laptop (12 logical threads), **8.3 GB total RAM**, no NVIDIA GPU  
**Single Variable Changed:** **Retrieval Method** only — `v1` **BM25 keyword search** → `v2` **Hybrid BM25 + dense semantic embeddings (`BAAI/bge-small-en-v1.5` ONNX) with Reciprocal Rank Fusion (RRF, k=60)**. Same model, same chunks, same prompt, same `top_k=3`, same `temperature=0.1`.  
**Test Suite:** 25 hand-written questions (10 Easy, 10 Hard, 5 Unanswerable traps). Strict audit rubric: `1.0` Correct, `0.5` Partial, `0.0` Wrong / False Refusal.

---

## Before vs After Comparison Table

| Metric | v1: BM25 Baseline | v2: Hybrid RRF | Change |
| :--- | :---: | :---: | :---: |
| **Overall Accuracy (25 Qs)** | **{s1['total_score']:.1f} / 25 ({s1['accuracy_pct']}%)** | **{s2['total_score']:.1f} / 25 ({s2['accuracy_pct']}%)** | **+{s2['accuracy_pct']-s1['accuracy_pct']:.1f} pts** |
| Easy (10 Qs) | {s1['easy_score']:.1f} / 10 ({s1['easy_pct']}%) | {s2['easy_score']:.1f} / 10 ({s2['easy_pct']}%) | +{s2['easy_pct']-s1['easy_pct']:.1f} pts |
| Hard (10 Qs) | {s1['hard_score']:.1f} / 10 ({s1['hard_pct']}%) | {s2['hard_score']:.1f} / 10 ({s2['hard_pct']}%) | +{s2['hard_pct']-s1['hard_pct']:.1f} pts |
| Unanswerable Traps (5 Qs) | {s1['unanswerable_score']:.1f} / 5 ({s1['unanswerable_pct']}%) | {s2['unanswerable_score']:.1f} / 5 ({s2['unanswerable_pct']}%) | 0.0 pts (perfect) |
| **Retrieval Hit Rate (20 ans.)** | **{s1['retrieval_hit_rate_pct']}% (18/20)** | **{s2['retrieval_hit_rate_pct']}% (19/20)** | **+{s2['retrieval_hit_rate_pct']-s1['retrieval_hit_rate_pct']:.1f} pts** |
| **Hallucination Rate (25 Qs)** | **{s1['hallucination_count']}/25 ({s1['hallucination_rate_pct']}%)** | **{s2['hallucination_count']}/25 ({s2['hallucination_rate_pct']}%)** | **{s2['hallucination_rate_pct']-s1['hallucination_rate_pct']:.1f} pts** |
| Hallucinations on Traps (5 Qs) | 0 / 5 (0.0%) | 0 / 5 (0.0%) | 0 |
| False Refusals (20 ans. Qs) | {s1['false_refusals']} / 20 (35.0%) | {s2['false_refusals']} / 20 (25.0%) | -{s1['false_refusals']-s2['false_refusals']} refusals |
| Avg Response Time (s) | {s1['avg_latency_s']}s | {s2['avg_latency_s']}s | {s2['avg_latency_s']-s1['avg_latency_s']:+.3f}s |
| Avg Retrieval Time (ms) | {s1['avg_retrieval_ms']} ms | {s2['avg_retrieval_ms']} ms | {s2['avg_retrieval_ms']-s1['avg_retrieval_ms']:+.1f} ms |
| Peak Combined RSS (MB) | {s1['peak_rss_mb']} MB | {s2['peak_rss_mb']} MB | {s2['peak_rss_mb']-s1['peak_rss_mb']:+.1f} MB |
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
"""
    (EVAL_DIR / "EVALUATION_REPORT.md").write_text(report, encoding="utf-8")

    print("=== SUMMARY ===")
    print("V1 BM25:   ", json.dumps(s1))
    print("V2 HYBRID: ", json.dumps(s2))
    print("Saved evaluation_sheet.csv, evaluation_sheet.xlsx, summary.json, EVALUATION_REPORT.md")


if __name__ == "__main__":
    main()
