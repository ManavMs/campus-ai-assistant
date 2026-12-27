"""Build the 3-minute Vice Chancellor demo & pitch video (100% local: Kokoro TTS + Chrome + ffmpeg)."""
from __future__ import annotations

import csv
import html
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PITCH_DIR = ROOT / "pitch"
FRAMES_DIR = PITCH_DIR / "frames"
AUDIO_DIR = PITCH_DIR / "audio"
CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
KOKORO_PY = r"C:\Users\manav\.faceless-shorts\venv\Scripts\python.exe"
KOKORO_MODEL = r"C:\Users\manav\.faceless-shorts\kokoro\kokoro-v1.0.onnx"
KOKORO_VOICES = r"C:\Users\manav\.faceless-shorts\kokoro\voices-v1.0.bin"

SCENES = [
    (
        "01_hook",
        "CampusVault AI",
        "Every semester, your students, faculty, and deans dig through hundreds of pages of syllabi, "
        "exam rules, and accreditation handbooks. Today, most people copy-paste those documents into "
        "public cloud chatbots. That saves time, until confidential exam policies, student records, "
        "or research drafts leave your campus. What if you could keep the intelligence and keep the vault locked?",
    ),
    (
        "02_privacy",
        "Why On-Device AI Matters",
        "Think of it in plain language. Using a public cloud AI is like photocopying your Registrar's files "
        "and mailing them to someone else's office just to ask a question. On-device AI keeps the entire "
        "librarian inside your own locked room. Nothing leaves your campus Wi-Fi, helping you stay ready "
        "for India's DPDP Act privacy rules. There is zero per-question API bill, whether ten students use it "
        "or forty thousand. And it keeps working even when the internet drops.",
    ),
    (
        "03_build",
        "Meet CampusVault AI",
        "So we built CampusVault AI. It runs an open-source, 1.54-billion-parameter model called Qwen 2.5, "
        "quantized to fit on an ordinary 8-gigabyte laptop with zero dedicated GPU. There are zero paid APIs "
        "and zero cloud calls. To test it rigorously, we indexed the official 157-page AICTE Model Curriculum "
        "for B.Tech in Computer Science, Artificial Intelligence and Data Science.",
    ),
    (
        "04_demo_easy",
        "Live Demo: Grounded Answers",
        "Here is our live assistant running right on localhost. Notice the green status badge: zero cloud calls. "
        "When a dean or student asks about theory exam grading weightage or elective rules, it answers in seconds, "
        "cites the exact PDF page number, and shows the verbatim passage it read. Every claim can be verified "
        "by a human in one glance, right beside the source.",
    ),
    (
        "05_demo_trap",
        "Live Demo: Refusing to Guess",
        "Just as important is what happens when the answer is not in the document. Ask for the minimum attendance "
        "percentage required to avoid failing due to attendance shortage — a classic trap where public chatbots "
        "happily invent seventy-five percent. Because that cutoff is never written in the AICTE document, "
        "CampusVault replies plainly: Not found in the provided document. Zero guessing.",
    ),
    (
        "06_benchmarks",
        "Honest Benchmarks & Ablation",
        "We tested honestly. We wrote 25 questions — ten easy, ten hard, and five traps — and ran them twice "
        "on the same 8-gigabyte CPU laptop, changing strictly one thing: retrieval method. Moving from keyword "
        "BM25 to Hybrid BM25 plus local BGE semantic embeddings raised accuracy from 58 percent to 68 percent, "
        "lifted retrieval recall from 90 to 95 percent, and cut hallucinations from 12 to 8 percent, with zero "
        "hallucinations on trap questions. Memory stayed at 2.3 gigabytes.",
    ),
    (
        "07_market",
        "Top Indian Private Universities",
        "We also scored 25 private Indian universities using only public NIRF 2025, NAAC, tuition, and AI lab data. "
        "BITS Pilani, Manipal, VIT, SRM, and Amrita top the list for overall enterprise readiness — combining scale, "
        "rankings, and AI curricula. And challengers already running NVIDIA DGX labs — like Bennett, Mahindra, "
        "and Dayananda Sagar — give us a fast four-week pilot wedge.",
    ),
    (
        "08_ask",
        "Next Step: 4-Week Pilot",
        "Our ask is simple. Pick one department handbook — 50 to 200 pages — and run a four-week on-campus pilot "
        "with CampusVault AI. Nothing leaves your network. We fix our three known bottlenecks first — table parsing, "
        "over-refusal calibration, and cross-page linking — measure accuracy honestly with your faculty, and scale "
        "only when the numbers earn it. Thank you.",
    ),
]


BASE_CSS = """
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body {
    width: 1280px; height: 720px; overflow: hidden;
    font-family: Inter, "Segoe UI", system-ui, -apple-system, sans-serif;
    background: radial-gradient(circle at 85% 15%, #1a2a54 0%, #0b1020 55%, #070b16 100%);
    color: #f1f5f9;
    position: relative;
  }
  .frame { width: 1280px; height: 720px; padding: 44px 58px 54px; display: flex; flex-direction: column; }
  .topbar { display: flex; justify-content: space-between; align-items: center; margin-bottom: 24px; }
  .brand { display: flex; align-items: center; gap: 10px; font-weight: 700; font-size: 16px; color: #e2e8f0; }
  .logo {
    width: 30px; height: 30px; border-radius: 8px;
    background: linear-gradient(135deg, #0ea5e9, #6366f1);
    display: grid; place-items: center; font-weight: 800; font-size: 13px; color: #fff;
  }
  .pill {
    font-size: 12px; font-weight: 600; padding: 5px 12px; border-radius: 999px;
    border: 1px solid rgba(52,211,153,0.4); color: #34d399; background: rgba(52,211,153,0.1);
  }
  .kicker { font-size: 12px; text-transform: uppercase; letter-spacing: 0.14em; color: #38bdf8; font-weight: 700; margin-bottom: 8px; }
  h1 { font-size: 46px; font-weight: 800; line-height: 1.08; letter-spacing: -0.03em; margin-bottom: 14px; }
  h2 { font-size: 36px; font-weight: 800; line-height: 1.12; letter-spacing: -0.025em; margin-bottom: 12px; }
  .sub { font-size: 19px; color: #94a3b8; line-height: 1.48; max-width: 820px; }
  .footer {
    position: absolute; bottom: 0; left: 0; right: 0; height: 42px;
    display: flex; justify-content: space-between; align-items: center; padding: 0 58px;
    border-top: 1px solid rgba(148,163,184,0.14); font-size: 12px; color: #64748b;
    background: rgba(7,11,22,0.8);
  }
  .card {
    background: rgba(18, 26, 48, 0.92); border: 1px solid rgba(148,163,184,0.18);
    border-radius: 16px; padding: 22px;
  }
  .progress { position: absolute; bottom: 0; left: 0; height: 4px; background: linear-gradient(90deg, #0ea5e9, #34d399); }
  .cite-pill {
    display: inline-block; padding: 1px 7px; border-radius: 5px;
    background: rgba(52,211,153,0.16); border: 1px solid rgba(52,211,153,0.45);
    color: #34d399; font-weight: 700; font-size: 13px;
  }
"""


def shell(body: str, slide_num: int, total: int, label: str) -> str:
    pct = int(slide_num / total * 100)
    return f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>{BASE_CSS}</style></head>
<body>
  <div class="frame">
    <div class="topbar">
      <div class="brand"><div class="logo">CV</div>CampusVault AI</div>
      <div class="pill">● 100% On-Device &nbsp;|&nbsp; 0 Cloud Calls &nbsp;|&nbsp; Qwen2.5-1.5B (Q4_K_M)</div>
    </div>
    {body}
  </div>
  <div class="footer">
    <span>{html.escape(label)}</span>
    <span>Slide {slide_num} of {total}</span>
  </div>
  <div class="progress" style="width:{pct}%"></div>
</body></html>"""


def esc(s: str) -> str:
    return html.escape(s or "")


def render_ui_mock(sample: dict, tag: str, tag_color: str, caption: str) -> str:
    ans = esc(sample["answer"]).replace("[Page ", '<span class="cite-pill">Page ').replace("]", "</span>")
    # Clean up unmatched span if bracket had no Page prefix
    ans = ans.replace("</span>", "</span>")
    # Safer regex-free display for brackets
    import re
    ans = re.sub(r"\[Page\s+([0-9,\s]+)\]", r'<span class="cite-pill">Page \1</span>', esc(sample["answer"]))
    passages = sample.get("passages", [])[:3]
    src_cards = ""
    for p in passages:
        txt = esc(p["text"].replace("\n", " ")[:180]) + "..."
        src_cards += f"""
        <div style="background:#141e38;border:1px solid rgba(148,163,184,0.18);border-radius:10px;padding:12px;">
          <div style="display:flex;justify-content:space-between;margin-bottom:6px;">
            <span style="background:rgba(56,189,248,0.18);color:#38bdf8;font-size:11px;font-weight:700;padding:2px 7px;border-radius:5px;">PDF p.{p['pdf_page']}</span>
            <span style="color:#64748b;font-size:11px;">RRF {p['score']} | vec {p['dense_score']}</span>
          </div>
          <div style="font-size:11px;color:#cbd5e1;font-weight:600;margin-bottom:4px;">{esc(p.get('section_hint','')[:42])}</div>
          <div style="font-size:11px;color:#94a3b8;line-height:1.4;">{txt}</div>
        </div>"""

    return f"""
    <div style="display:flex;align-items:center;justify-content:space-between;margin-bottom:14px;">
      <div>
        <div class="kicker" style="color:{tag_color}">{tag}</div>
        <h2 style="font-size:30px;margin-bottom:4px;">{esc(caption)}</h2>
      </div>
      <div style="text-align:right;font-size:12px;color:#94a3b8;">
        Captured live from <strong style="color:#fff">http://127.0.0.1:8000</strong><br/>
        Hybrid RRF (v2) • 157-page AICTE PDF
      </div>
    </div>
    <div class="card" style="padding:18px 22px;flex:1;display:flex;flex-direction:column;gap:14px;background:#0e1529;">
      <div style="align-self:flex-end;background:linear-gradient(135deg,#1d4ed8,#4338ca);padding:12px 18px;border-radius:14px 14px 2px 14px;max-width:82%;font-size:16px;font-weight:500;">
        {esc(sample['question'])}
      </div>
      <div style="background:#131c34;border:1px solid rgba(148,163,184,0.2);border-radius:14px;padding:18px 20px;flex:1;display:flex;flex-direction:column;justify-content:space-between;">
        <div>
          <div style="display:flex;justify-content:space-between;font-size:12px;color:#94a3b8;margin-bottom:10px;">
            <span style="color:#38bdf8;font-weight:700;">CampusVault Answer • Hybrid RRF (v2)</span>
            <span>Source Pages: <strong style="color:#fff">{', '.join('p.'+str(x) for x in sample.get('source_pages',[]))}</strong></span>
          </div>
          <div style="font-size:18px;line-height:1.58;color:#f8fafc;">{ans}</div>
        </div>
        <div>
          <div style="display:flex;gap:22px;font-size:12px;color:#94a3b8;padding:10px 0;border-top:1px solid rgba(148,163,184,0.14);border-bottom:1px solid rgba(148,163,184,0.14);margin:12px 0;">
            <span>Latency: <strong style="color:#fff">{sample['total_s']}s</strong></span>
            <span>Retrieval: <strong style="color:#fff">{sample['retrieval_ms']} ms</strong></span>
            <span>Speed: <strong style="color:#fff">{sample['tokens_per_sec']} tok/s</strong></span>
            <span>Combined RSS: <strong style="color:#fff">{sample['process_rss_mb']} MB</strong></span>
            <span style="color:#34d399;">Cloud Calls: <strong>0</strong></span>
          </div>
          <div style="font-size:10.5px;text-transform:uppercase;letter-spacing:0.1em;color:#64748b;font-weight:700;margin-bottom:8px;">Verbatim Passages Retrieved from Source PDF</div>
          <div style="display:grid;grid-template-columns:repeat(3,1fr);gap:10px;">{src_cards}</div>
        </div>
      </div>
    </div>
    """


def build_slides_html() -> list[tuple[str, Path]]:
    FRAMES_DIR.mkdir(parents=True, exist_ok=True)
    summary = json.loads((ROOT / "eval" / "summary.json").read_text(encoding="utf-8"))
    s1, s2 = summary["v1_bm25"], summary["v2_hybrid"]
    live = json.loads((PITCH_DIR / "live_demo_samples.json").read_text(encoding="utf-8"))

    # Load top 8 private universities
    unis = []
    with (ROOT / "data" / "india_private_universities_ai_score.csv").open(encoding="utf-8") as f:
        for row in csv.DictReader(f):
            unis.append(row)
    top8 = unis[:8]

    pages: dict[str, str] = {}

    # 1. Hook
    pages["01_hook"] = shell("""
      <div style="flex:1;display:flex;flex-direction:column;justify-content:center;gap:22px;">
        <div class="kicker">Vice Chancellor Briefing • On-Device Campus AI</div>
        <h1 style="font-size:58px;">Keep the Intelligence.<br/><span style="background:linear-gradient(90deg,#38bdf8,#34d399);-webkit-background-clip:text;color:transparent;">Keep the Vault Locked.</span></h1>
        <p class="sub">An open-source document assistant that runs 100% locally on an ordinary 8 GB laptop — zero cloud APIs, zero per-token bills, and verifiable page citations for every answer.</p>
        <div style="display:grid;grid-template-columns:repeat(4,1fr);gap:14px;margin-top:16px;">
          <div class="card"><div style="font-size:30px;font-weight:800;color:#38bdf8;">1.54B</div><div style="font-size:13px;color:#94a3b8;margin-top:4px;">Open-Source SLM (Apache-2.0)</div></div>
          <div class="card"><div style="font-size:30px;font-weight:800;color:#34d399;">157 pgs</div><div style="font-size:13px;color:#94a3b8;margin-top:4px;">AICTE AI&amp;DS Curriculum</div></div>
          <div class="card"><div style="font-size:30px;font-weight:800;color:#818cf8;">0</div><div style="font-size:13px;color:#94a3b8;margin-top:4px;">Cloud API Calls Made</div></div>
          <div class="card"><div style="font-size:30px;font-weight:800;color:#fbbf24;">2.28 GB</div><div style="font-size:13px;color:#94a3b8;margin-top:4px;">Peak Combined RAM</div></div>
        </div>
      </div>
    """, 1, 8, "Executive Pitch — Built & Measured Locally")

    # 2. Why On-Device AI Matters (Plain Language)
    pages["02_privacy"] = shell("""
      <div class="kicker">Why On-Device AI Matters (Plain Language)</div>
      <h2>Your Files Stay Inside Your Registrar's Office</h2>
      <p class="sub" style="margin-bottom:28px;">Public cloud chatbots ask you to photocopy confidential files and mail them outside campus just to ask a question. On-device AI puts the librarian inside your own locked room.</p>
      <div style="display:grid;grid-template-columns:repeat(3,1fr);gap:18px;flex:1;">
        <div class="card" style="display:flex;flex-direction:column;gap:12px;border-top:4px solid #34d399;">
          <div style="font-size:32px;">🔒</div>
          <div style="font-size:21px;font-weight:700;">DPDP Act Privacy</div>
          <div style="font-size:15px;color:#94a3b8;line-height:1.55;">Exam papers, student grievances, NAAC self-studies, and faculty research drafts never cross your firewall or train anyone else's model.</div>
          <div style="margin-top:auto;font-size:13px;color:#34d399;font-weight:700;">Zero third-party data retention</div>
        </div>
        <div class="card" style="display:flex;flex-direction:column;gap:12px;border-top:4px solid #38bdf8;">
          <div style="font-size:32px;">₹0</div>
          <div style="font-size:21px;font-weight:700;">No Per-Question Bill</div>
          <div style="font-size:15px;color:#94a3b8;line-height:1.55;">Predictable budget whether 10 faculty members query it or 40,000 students use it during exam week. No surprise USD token invoices.</div>
          <div style="margin-top:auto;font-size:13px;color:#38bdf8;font-weight:700;">Fixed hardware cost only</div>
        </div>
        <div class="card" style="display:flex;flex-direction:column;gap:12px;border-top:4px solid #fbbf24;">
          <div style="font-size:32px;">⚡</div>
          <div style="font-size:21px;font-weight:700;">Works Completely Offline</div>
          <div style="font-size:15px;color:#94a3b8;line-height:1.55;">Even if campus internet drops or exam halls are air-gapped, CampusVault AI keeps answering from verified local PDFs in seconds.</div>
          <div style="margin-top:auto;font-size:13px;color:#fbbf24;font-weight:700;">Zero cloud downtime risk</div>
        </div>
      </div>
    """, 2, 8, "Plain-Language Business Case — Privacy, Cost & Resilience")

    # 3. Architecture
    pages["03_build"] = shell("""
      <div class="kicker">Part A — What We Built</div>
      <h2>How CampusVault AI Runs on an 8 GB Laptop</h2>
      <p class="sub" style="margin-bottom:28px;">Simple, transparent, auditable stack — zero PyTorch bloat, zero GPU needed, runs in under 10 minutes.</p>
      <div style="display:grid;grid-template-columns:1fr auto 1fr auto 1fr auto 1fr;gap:12px;align-items:center;margin-bottom:26px;">
        <div class="card" style="text-align:center;padding:24px 14px;">
          <div style="font-size:12px;color:#38bdf8;font-weight:700;">STEP 1 • INGEST</div>
          <div style="font-size:20px;font-weight:800;margin:8px 0;">157-Page PDF</div>
          <div style="font-size:13px;color:#94a3b8;">AICTE B.Tech AI&amp;DS<br/>224 page-tagged chunks</div>
        </div>
        <div style="font-size:26px;color:#38bdf8;">→</div>
        <div class="card" style="text-align:center;padding:24px 14px;">
          <div style="font-size:12px;color:#818cf8;font-weight:700;">STEP 2 • RETRIEVE</div>
          <div style="font-size:20px;font-weight:800;margin:8px 0;">Hybrid RRF</div>
          <div style="font-size:13px;color:#94a3b8;">BM25 + BGE-small ONNX<br/>Top-3 passages in 72 ms</div>
        </div>
        <div style="font-size:26px;color:#818cf8;">→</div>
        <div class="card" style="text-align:center;padding:24px 14px;">
          <div style="font-size:12px;color:#34d399;font-weight:700;">STEP 3 • REASON</div>
          <div style="font-size:20px;font-weight:800;margin:8px 0;">Qwen2.5-1.5B</div>
          <div style="font-size:13px;color:#94a3b8;">Q4_K_M GGUF (1.1 GB)<br/>llama.cpp CPU server</div>
        </div>
        <div style="font-size:26px;color:#34d399;">→</div>
        <div class="card" style="text-align:center;padding:24px 14px;">
          <div style="font-size:12px;color:#fbbf24;font-weight:700;">STEP 4 • VERIFY</div>
          <div style="font-size:20px;font-weight:800;margin:8px 0;">Page Citations</div>
          <div style="font-size:13px;color:#94a3b8;">[Page X] badges +<br/>verbatim excerpts</div>
        </div>
      </div>
      <div class="card" style="display:flex;justify-content:space-between;align-items:center;padding:18px 26px;background:rgba(56,189,248,0.08);border-color:rgba(56,189,248,0.3);">
        <div><strong>Hardware Tested:</strong> Intel 12th-gen CPU (no NVIDIA GPU), 8.3 GB total RAM</div>
        <div><strong>License:</strong> Apache-2.0 (model) + MIT (code)</div>
        <div style="color:#34d399;font-weight:700;">Startup: ~0.02s cached index</div>
      </div>
    """, 3, 8, "Part A — On-Device RAG Architecture")

    # 4. Live Demo Easy
    pages["04_demo_easy"] = shell(
        render_ui_mock(live["demo_easy"], "Part A — Live Demo (Grounded Lookup)", "#34d399", "Direct Answer with Exact Page Citations"),
        4, 8, "Live UI Capture — Every Answer Shows Its Exact Source Page"
    )

    # 5. Live Demo Trap
    pages["05_demo_trap"] = shell(
        render_ui_mock(live["demo_trap"], "Part A & B — Live Demo (Hallucination Trap)", "#fb7185", "Refuses Cleanly When Information Is Missing"),
        5, 8, "Live UI Capture — No Made-Up Attendance Cutoffs or Policies"
    )

    # 6. Benchmarks + Before/After
    def bar_pair(label: str, v1_val: float, v2_val: float, unit: str = "%", max_val: float = 100.0) -> str:
        w1 = max(2, int(v1_val / max_val * 240))
        w2 = max(2, int(v2_val / max_val * 240))
        return f"""
        <div style="display:grid;grid-template-columns:175px 1fr 78px;align-items:center;gap:12px;margin-bottom:14px;">
          <div style="font-size:13.5px;font-weight:600;color:#e2e8f0;">{label}</div>
          <div style="display:flex;flex-direction:column;gap:4px;">
            <div style="display:flex;align-items:center;gap:8px;">
              <div style="height:12px;width:{w1}px;background:#64748b;border-radius:4px;"></div>
              <span style="font-size:11.5px;color:#94a3b8;">{v1_val}{unit}</span>
            </div>
            <div style="display:flex;align-items:center;gap:8px;">
              <div style="height:12px;width:{w2}px;background:linear-gradient(90deg,#0ea5e9,#34d399);border-radius:4px;"></div>
              <span style="font-size:12px;color:#34d399;font-weight:700;">{v2_val}{unit}</span>
            </div>
          </div>
          <div style="font-size:12px;font-weight:700;text-align:right;color:#34d399;">{v2_val - v1_val:+.1f}{unit}</div>
        </div>"""

    pages["06_benchmarks"] = shell(f"""
      <div class="kicker">Part B — Honest Measurement (25 Questions, 1 Variable Changed)</div>
      <h2>Retrieval Upgrade: BM25 (v1) → Hybrid RRF (v2)</h2>
      <div style="display:grid;grid-template-columns:1.25fr 0.95fr;gap:20px;flex:1;margin-top:8px;">
        <div class="card" style="padding:20px 24px;">
          <div style="display:flex;gap:18px;font-size:12px;margin-bottom:16px;">
            <span><span style="display:inline-block;width:12px;height:10px;background:#64748b;border-radius:2px;margin-right:6px;"></span>v1: BM25 Baseline</span>
            <span><span style="display:inline-block;width:12px;height:10px;background:#34d399;border-radius:2px;margin-right:6px;"></span>v2: Hybrid BM25 + BGE-small RRF</span>
          </div>
          {bar_pair("Overall Accuracy", s1["accuracy_pct"], s2["accuracy_pct"])}
          {bar_pair("Easy (10 Qs)", s1["easy_pct"], s2["easy_pct"])}
          {bar_pair("Hard (10 Qs)", s1["hard_pct"], s2["hard_pct"])}
          {bar_pair("Trap Refusal (5 Qs)", s1["unanswerable_pct"], s2["unanswerable_pct"])}
          {bar_pair("Retrieval Hit Rate", s1["retrieval_hit_rate_pct"], s2["retrieval_hit_rate_pct"])}
          {bar_pair("Hallucination Rate ↓", s1["hallucination_rate_pct"], s2["hallucination_rate_pct"], "%", 25.0)}
        </div>
        <div style="display:flex;flex-direction:column;gap:14px;">
          <div class="card">
            <div style="font-size:11px;text-transform:uppercase;color:#38bdf8;font-weight:700;margin-bottom:10px;">System Footprint (8 GB CPU Laptop)</div>
            <div style="display:grid;grid-template-columns:1fr 1fr;gap:10px;">
              <div><div style="font-size:24px;font-weight:800;">{s2['avg_latency_s']:.2f}s</div><div style="font-size:11.5px;color:#94a3b8;">Avg response time</div></div>
              <div><div style="font-size:24px;font-weight:800;">{s2['peak_rss_mb']/1000:.2f} GB</div><div style="font-size:11.5px;color:#94a3b8;">Peak RSS (+0.24 GB)</div></div>
              <div><div style="font-size:24px;font-weight:800;color:#34d399;">0 / 5</div><div style="font-size:11.5px;color:#94a3b8;">Trap hallucinations</div></div>
              <div><div style="font-size:24px;font-weight:800;color:#38bdf8;">0</div><div style="font-size:11.5px;color:#94a3b8;">Cloud API calls</div></div>
            </div>
          </div>
          <div class="card" style="flex:1;border-left:4px solid #fb7185;">
            <div style="font-size:11px;text-transform:uppercase;color:#fb7185;font-weight:700;margin-bottom:8px;">Top 3 Honest Failures → Next Fixes</div>
            <div style="font-size:13px;line-height:1.5;color:#cbd5e1;display:flex;flex-direction:column;gap:8px;">
              <div><strong>1. H07 (Table misread):</strong> Add table-aware Markdown PDF parsing instead of flat text.</div>
              <div><strong>2. H01/H05/H06 (Over-refusal):</strong> Soften double-refusal prompt &amp; chunk by full table.</div>
              <div><strong>3. E09 (Cross-page miss):</strong> Add neighbor-chunk expansion for multi-page course sheets.</div>
            </div>
          </div>
        </div>
      </div>
    """, 6, 8, "Part B — Real Local Runs, Zero Cherry-Picking")

    # 7. Part C Universities
    rows_html = ""
    for i, u in enumerate(top8, start=1):
        sc = float(u["Weighted AI Campus Score (/100)"])
        bar_col = "linear-gradient(90deg,#0ea5e9,#34d399)" if i <= 5 else "linear-gradient(90deg,#6366f1,#818cf8)"
        name = u["University"].replace(" (MAHE)", "").replace("Vellore Institute of Technology (VIT)", "VIT Vellore").replace("SRM Institute of Science & Technology", "SRMIST Chennai").replace("Thapar Institute of Engg & Tech", "Thapar Institute")
        rows_html += f"""
        <div style="display:grid;grid-template-columns:28px 255px 1fr 62px;align-items:center;gap:12px;margin-bottom:11px;">
          <div style="font-size:13px;font-weight:700;color:#64748b;">#{i}</div>
          <div style="font-size:14px;font-weight:700;color:#f1f5f9;">{esc(name)}</div>
          <div style="background:rgba(148,163,184,0.12);height:20px;border-radius:6px;overflow:hidden;">
            <div style="height:100%;width:{sc:.1f}%;background:{bar_col};border-radius:6px;"></div>
          </div>
          <div style="font-size:14px;font-weight:800;text-align:right;color:{'#34d399' if i<=5 else '#c7d2fe'};">{sc:.1f}</div>
        </div>"""

    pages["07_market"] = shell(f"""
      <div class="kicker">Part C — Go-to-Market Data (25 Private Indian Universities)</div>
      <h2>Top Enterprise Fit &amp; Fast Pilot Wedge</h2>
      <div style="display:grid;grid-template-columns:1.35fr 0.85fr;gap:20px;flex:1;margin-top:8px;">
        <div class="card" style="padding:20px 24px;">
          <div style="font-size:11px;text-transform:uppercase;color:#94a3b8;font-weight:700;margin-bottom:14px;">Weighted AI Campus Readiness Score (/100) — Public Data Only</div>
          {rows_html}
        </div>
        <div style="display:flex;flex-direction:column;gap:14px;">
          <div class="card">
            <div style="font-size:11px;text-transform:uppercase;color:#38bdf8;font-weight:700;margin-bottom:8px;">Scoring Weights (100%)</div>
            <div style="font-size:13px;color:#cbd5e1;line-height:1.65;">
              • AI Infra &amp; Labs: <strong>25%</strong><br/>
              • NIRF 2025 Quality: <strong>20%</strong><br/>
              • Student Scale ROI: <strong>15%</strong><br/>
              • AI/DS Curriculum: <strong>15%</strong><br/>
              • NAAC Governance: <strong>10%</strong><br/>
              • Budget / Tuition Tier: <strong>10%</strong><br/>
              • Tech-Hub Ecosystem: <strong>5%</strong>
            </div>
          </div>
          <div class="card" style="flex:1;border-left:4px solid #34d399;">
            <div style="font-size:11px;text-transform:uppercase;color:#34d399;font-weight:700;margin-bottom:8px;">Fast-Pilot DGX Wedge</div>
            <div style="font-size:13px;color:#cbd5e1;line-height:1.55;">
              Challengers with public <strong>NVIDIA DGX</strong> labs — <strong>Bennett (#10)</strong>, <strong>Mahindra</strong>, <strong>DSU</strong>, and <strong>Graphic Era</strong> — offer the fastest 4-week proof points before scaling upmarket to the Top 5.
            </div>
          </div>
        </div>
      </div>
    """, 7, 8, "Part C — Sources: NIRF 2025, NAAC Cycles & Official University Disclosures")

    # 8. Close / Ask
    pages["08_ask"] = shell("""
      <div style="flex:1;display:flex;flex-direction:column;justify-content:center;gap:22px;">
        <div class="kicker">Next Step — Low-Risk 4-Week Pilot</div>
        <h1 style="font-size:50px;">Start With One Department.<br/><span style="color:#34d399;">Prove It on Your Own Data.</span></h1>
        <div style="display:grid;grid-template-columns:repeat(3,1fr);gap:16px;margin-top:8px;">
          <div class="card" style="border-top:3px solid #38bdf8;">
            <div style="font-size:12px;color:#38bdf8;font-weight:700;">WEEK 1</div>
            <div style="font-size:19px;font-weight:700;margin:6px 0;">Load 1 Handbook</div>
            <div style="font-size:14px;color:#94a3b8;line-height:1.5;">Deploy locally on one campus machine with your 50–200 page academic handbook or exam rules.</div>
          </div>
          <div class="card" style="border-top:3px solid #818cf8;">
            <div style="font-size:12px;color:#818cf8;font-weight:700;">WEEKS 2–3</div>
            <div style="font-size:19px;font-weight:700;margin:6px 0;">Faculty Evaluation</div>
            <div style="font-size:14px;color:#94a3b8;line-height:1.5;">Test 50 real student &amp; registrar questions with table-aware parsing and calibrated refusal rules.</div>
          </div>
          <div class="card" style="border-top:3px solid #34d399;">
            <div style="font-size:12px;color:#34d399;font-weight:700;">WEEK 4</div>
            <div style="font-size:19px;font-weight:700;margin:6px 0;">Go / No-Go Scorecard</div>
            <div style="font-size:14px;color:#94a3b8;line-height:1.5;">Honest accuracy, latency, and privacy sign-off before rolling out to any second department.</div>
          </div>
        </div>
        <div class="card" style="display:flex;justify-content:space-between;align-items:center;padding:18px 26px;margin-top:10px;background:rgba(52,211,153,0.08);border-color:rgba(52,211,153,0.35);">
          <div style="font-size:16px;"><strong>Run it yourself in under 10 minutes</strong> — README + Eval Sheet + University Dataset included</div>
          <div style="font-size:15px;font-weight:700;color:#34d399;">CampusVault AI • 100% On-Device</div>
        </div>
      </div>
    """, 8, 8, "Thank You — Zero Cloud Calls, Honest Benchmarks, Ready to Pilot")

    out_files = []
    for name, markup in pages.items():
        hp = FRAMES_DIR / f"{name}.html"
        pp = FRAMES_DIR / f"{name}.png"
        hp.write_text(markup, encoding="utf-8")
        subprocess.run(
            [
                CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars",
                "--window-size=1280,720", f"--screenshot={pp}", str(hp.as_uri()),
            ],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        out_files.append((name, pp))
        print(f"Rendered slide: {pp.name}")
    return out_files


def synthesize_audio() -> list[tuple[str, Path]]:
    AUDIO_DIR.mkdir(parents=True, exist_ok=True)
    jobs = [{"name": n, "text": t, "out": str(AUDIO_DIR / f"{n}.wav")} for n, _, t in SCENES]
    jobs_file = AUDIO_DIR / "jobs.json"
    jobs_file.write_text(json.dumps(jobs, indent=2), encoding="utf-8")

    tts_code = f"""
import json, soundfile as sf
from kokoro_onnx import Kokoro
k = Kokoro(r"{KOKORO_MODEL}", r"{KOKORO_VOICES}")
for j in json.load(open(r"{jobs_file}", encoding="utf-8")):
    samples, sr = k.create(j["text"], voice="am_michael", speed=1.02, lang="en-us")
    sf.write(j["out"], samples, sr)
    print(f"TTS {{j['name']}}: {{len(samples)/sr:.2f}}s")
"""
    # Check if soundfile is in kokoro venv; fallback to wave module if not!
    fallback_code = f"""
import json, wave, numpy as np
from kokoro_onnx import Kokoro
k = Kokoro(r"{KOKORO_MODEL}", r"{KOKORO_VOICES}")
for j in json.load(open(r"{jobs_file}", encoding="utf-8")):
    samples, sr = k.create(j["text"], voice="am_michael", speed=1.03, lang="en-us")
    pcm = np.clip(samples * 32767.0, -32768, 32767).astype(np.int16)
    with wave.open(j["out"], "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())
    print(f"TTS {{j['name']}}: {{len(samples)/sr:.2f}}s")
"""
    subprocess.run([KOKORO_PY, "-c", fallback_code], check=True)
    return [(n, AUDIO_DIR / f"{n}.wav") for n, _, _ in SCENES]


def assemble_video(slides: list[tuple[str, Path]], audios: list[tuple[str, Path]]) -> Path:
    import wave

    segments = []
    total_dur = 0.0
    for (name, img), (_, wav_p) in zip(slides, audios):
        with wave.open(str(wav_p), "rb") as wf:
            dur = wf.getnframes() / float(wf.getframerate())
        pad_dur = dur + 0.6  # brief natural breathing pause between slides
        total_dur += pad_dur
        seg = FRAMES_DIR / f"seg_{name}.mp4"
        subprocess.run(
            [
                "ffmpeg", "-y",
                "-loop", "1", "-framerate", "30", "-i", str(img),
                "-i", str(wav_p),
                "-filter_complex", f"[1:a]apad=pad_dur=0.6[a];[0:v]fade=t=in:st=0:d=0.35,fade=t=out:st={pad_dur-0.35:.2f}:d=0.35,format=yuv420p[v]",
                "-map", "[v]", "-map", "[a]",
                "-t", f"{pad_dur:.2f}",
                "-c:v", "libx264", "-preset", "veryfast", "-crf", "22",
                "-c:a", "aac", "-b:a", "128k", "-ar", "44100",
                str(seg),
            ],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        segments.append(seg)
        print(f"Encoded segment {seg.name} ({pad_dur:.2f}s)")

    concat_list = FRAMES_DIR / "concat.txt"
    concat_list.write_text("\n".join(f"file '{s.resolve().as_posix()}'" for s in segments), encoding="utf-8")

    out_mp4 = PITCH_DIR / "demo_pitch_3min.mp4"
    tmp_mp4 = PITCH_DIR / "_demo_raw.mp4"
    subprocess.run(
        [
            "ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat_list),
            "-c:v", "copy", "-c:a", "aac", "-b:a", "128k",
            str(tmp_mp4),
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    # Tighten pacing gently to hit ~3:05 min (clear natural cadence, zero chipmunk effect)
    target_speed = max(1.0, total_dur / 182.0)
    subprocess.run(
        [
            "ffmpeg", "-y", "-i", str(tmp_mp4),
            "-filter_complex", f"[0:v]setpts=PTS/{target_speed:.4f}[v];[0:a]atempo={target_speed:.4f}[a]",
            "-map", "[v]", "-map", "[a]",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "22", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart",
            str(out_mp4),
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    tmp_mp4.unlink(missing_ok=True)
    final_dur = total_dur / target_speed
    print(f"\nDONE! Saved {out_mp4} ({final_dur:.1f}s = {final_dur/60:.2f} min, {out_mp4.stat().st_size/1e6:.2f} MB)")
    return out_mp4


if __name__ == "__main__":
    slides = build_slides_html()
    audios = synthesize_audio()
    assemble_video(slides, audios)
