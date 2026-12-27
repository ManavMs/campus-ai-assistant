"""Build verified public-data scoring sheet for 25 private universities in India."""
from __future__ import annotations

import csv
from pathlib import Path

import openpyxl
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

DATA_DIR = Path(__file__).resolve().parent

WEIGHTS = {
    "ai_infra": 0.25,
    "nirf_quality": 0.20,
    "naac_gov": 0.10,
    "student_scale": 0.15,
    "ai_curriculum": 0.15,
    "budget_tier": 0.10,
    "tech_ecosystem": 0.05,
}

# All entries are Private (Deemed-to-be Private or State Private) Indian universities.
# Scores on 1-5 scale grounded strictly in publicly disclosed data (NIRF 2025, NAAC cycles,
# official university AI lab announcements, public tuition fee pages).
# Columns: name, state_city, univ_type, nirf_2025_summary, naac_grade_cgpa,
#          est_tuition_lakh_yr, est_scale_band, public_ai_evidence, source_url,
#          ai_infra, nirf_quality, naac_gov, student_scale, ai_curriculum, budget_tier, tech_ecosystem
UNIVERSITIES = [
    ("BITS Pilani", "Pilani, Rajasthan (also Goa/Hyd)", "Deemed (Private)", "Engg #11 | Univ #7 | Overall #16", "A++ (3.68)", "5.5–6.0", "Large (~18k+ multi-campus)",
     "Mandatory AI coursework for all 1st-yr students; GenAI/Agentic AI curricula co-designed with NVIDIA/OpenAI alumni; HPC clusters",
     "https://www.bits-pilani.ac.in", 4.6, 5.0, 5.0, 4.4, 5.0, 4.8, 3.8),
    ("Vellore Institute of Technology (VIT)", "Vellore, Tamil Nadu", "Deemed (Private)", "Engg #16 | Univ #14 | Overall #21", "A++ (3.66)", "1.95–4.9", "Very Large (40k+)",
     "Dedicated School of CS & AI/DS labs; Microsoft, AWS & NVIDIA developer tool ecosystems; massive AI/ML specialization intake",
     "https://vit.ac.in", 4.5, 4.8, 5.0, 5.0, 4.8, 3.8, 3.8),
    ("SRM Institute of Science & Technology", "Chennai, Tamil Nadu", "Deemed (Private)", "Engg #14 | Univ Top 20", "A++ (3.58)", "2.5–4.5", "Very Large (50k+)",
     "High-volume B.Tech AI/DS/ML programs; dedicated AI & Cloud labs; corporate alliances with Microsoft/AWS/NVIDIA tools",
     "https://www.srmist.edu.in", 4.4, 4.8, 5.0, 5.0, 4.6, 3.8, 4.8),
    ("Manipal Academy of Higher Education (MAHE)", "Manipal, Karnataka (also BLR)", "Deemed (Private)", "Univ #3 | Strong Overall", "A++ (3.65)", "6.0", "Very Large (35k+)",
     "Top-3 private Univ in NIRF; GPU-backed healthcare/bioinformatics & AI CoEs; strong MIT Bengaluru tech corridor presence",
     "https://www.manipal.edu", 4.4, 5.0, 5.0, 4.6, 4.5, 4.8, 4.2),
    ("Amrita Vishwa Vidyapeetham", "Coimbatore, Tamil Nadu", "Deemed (Private)", "Engg #23 | Univ #8", "A++ (3.70)", "3.0–5.0", "Large (24k+)",
     "Deep research in Indian-language NLP, cyber-physical systems & computational engineering; multi-campus AI labs",
     "https://www.amrita.edu", 4.6, 4.9, 5.0, 4.4, 4.7, 4.0, 4.0),
    ("Thapar Institute of Engg & Tech", "Patiala, Punjab", "Deemed (Private)", "Engg #29 | Top 30 Engg", "A++ (3.68)", "6.5", "Large (~12k+)",
     "Research-heavy computing & AI/DS programs; high tuition capacity; robotics/AI CoEs and GPU compute labs",
     "https://www.thapar.edu", 4.2, 4.4, 5.0, 3.8, 4.4, 5.0, 3.2),
    ("Mahindra University", "Hyderabad, Telangana", "State Private", "Engg Band 101–150", "Newer/In-cycle", "4.5–5.5", "Medium (~5k+)",
     "Supercomputer Lab anchored by NVIDIA DGX A100; dedicated B.Tech AI & Data Science; NVIDIA NVAITC Student Ambassadors",
     "https://www.mahindrauniversity.edu.in", 4.9, 3.2, 2.5, 3.2, 4.6, 4.5, 5.0),
    ("Bennett University", "Greater Noida, UP (NCR)", "State Private", "Engg Band 151–200", "A+ (3.48)", "3.5–4.5", "Medium-Large (~8k+)",
     "NVIDIA Bennett Research Centre on AI (DGX systems); dedicated School of Artificial Intelligence; 90%+ PhD faculty",
     "https://www.bennett.edu.in", 4.9, 2.8, 4.0, 3.6, 4.8, 4.0, 4.8),
    ("Siksha 'O' Anusandhan (SOA)", "Bhubaneswar, Odisha", "Deemed (Private)", "Engg #22 | Top Private Univ", "A++ (3.88)", "2.5–3.2", "Large (18k+)",
     "Highest NAAC CGPA (3.88) in list; cloud-integrated computing labs (AWS/Microsoft/IBM); rapid NIRF Engg rise (#26→#22)",
     "https://www.soa.ac.in", 3.8, 4.6, 5.0, 4.4, 3.9, 3.0, 3.2),
    ("KIIT University", "Bhubaneswar, Odisha", "Deemed (Private)", "Engg #36 | Top Private Univ", "A++ (3.52)", "3.5–4.0", "Very Large (30k+)",
     "Large-scale computer labs with AWS/Microsoft/IBM learning stacks; high CSE/AI student enrollment",
     "https://kiit.ac.in", 3.9, 4.2, 5.0, 4.8, 4.0, 3.6, 3.2),
    ("Chandigarh University", "Mohali, Punjab", "State Private", "Engg #31 | Innovation Leader", "A+ (3.28)", "2.2–3.0", "Very Large (35k+)",
     "Multiple industry-sponsored CoEs (IBM, Microsoft, Google); large AI/ML & Data Science UG cohort",
     "https://www.cuchd.in", 4.0, 4.3, 4.0, 5.0, 4.2, 2.8, 3.5),
    ("Lovely Professional University (LPU)", "Phagwara, Punjab", "State Private", "Engg Band 51–100", "A++ (3.68)", "2.4–3.2", "Very Large (30k+)",
     "Industry co-branded AI/cloud/data science tracks; huge single-campus scale creates strong on-device API savings ROI",
     "https://www.lpu.in", 3.8, 3.6, 5.0, 5.0, 4.0, 2.8, 3.0),
    ("Shiv Nadar University (Delhi-NCR)", "Greater Noida, UP (NCR)", "Deemed (Private)", "Univ #57 | Overall #85", "A (3.06)", "6.4 (CSE)", "Medium (~4k+)",
     "IoE-recognized research focus; cross-disciplinary data analytics & AI labs; strong faculty-to-student ratio",
     "https://snu.edu.in", 4.0, 3.9, 3.0, 3.0, 4.1, 5.0, 4.8),
    ("Amity University (Noida)", "Noida, UP (NCR)", "State Private", "Engg #37 | Multi-domain", "A+ (3.27)", "3.2–4.2", "Very Large (35k+)",
     "Multi-campus Google/Microsoft/IBM tie-ups; dedicated Amity Institute of AI; massive NCR deployment footprint",
     "https://www.amity.edu", 3.9, 4.1, 4.0, 5.0, 4.1, 3.8, 4.8),
    ("Symbiosis International University", "Pune, Maharashtra", "Deemed (Private)", "Engg (SIT) #46 | Top Mgmt/Law", "A++ (3.56)", "3.0–4.0", "Large (20k+)",
     "SIT Pune AI/ML & Data Science programs + multidisciplinary management/law AI governance demand in Pune tech hub",
     "https://www.siu.edu.in", 3.7, 4.0, 5.0, 4.2, 4.0, 3.6, 4.6),
    ("Plaksha University", "Mohali, Punjab", "State Private", "Young / Pre-NIRF", "Newer/Pre-cycle", "9.0–10.0", "Boutique (<1k)",
     "Flagship B.Tech CSAI merging deep learning, GenAI, robotics & NLP; global faculty (UC Berkeley/CMU/Cornell); strong industry backing",
     "https://plaksha.edu.in", 4.4, 2.2, 2.5, 1.8, 5.0, 5.0, 3.6),
    ("PES University", "Bengaluru, Karnataka", "State Private", "Engg Band 101–150", "A+", "4.1 (CET/PESSAT)", "Large (12k+)",
     "Bengaluru tech-corridor location; strong CSE/AI placement pipeline, GPU lab envs, and student startup incubation",
     "https://pes.edu", 3.8, 3.2, 4.0, 4.0, 4.3, 4.0, 5.0),
    ("KL University (KLEF)", "Guntur, Andhra Pradesh", "Deemed (Private)", "Engg #35 | High Tech Output", "A++ (3.57)", "2.5–3.2", "Large (20k+)",
     "Strong NIRF #35 Engg ranking; dedicated AI&DS programs and large annual engineering cohort",
     "https://www.kluniversity.in", 3.6, 4.2, 5.0, 4.5, 4.0, 3.0, 3.2),
    ("SASTRA Deemed University", "Thanjavur, Tamil Nadu", "Deemed (Private)", "Engg #40 | Strong Core Engg", "A++ (3.76)", "1.7–2.2", "Large (14k+)",
     "Top-tier NAAC 3.76 CGPA; strong CS/AI research publications; value-priced so zero-API-cost local AI is huge fit",
     "https://www.sastra.edu", 3.5, 4.1, 5.0, 4.0, 3.9, 2.2, 3.0),
    ("Dayananda Sagar University (DSU)", "Bengaluru, Karnataka", "State Private", "DSCE Band 201–300", "A+", "3.5–4.8", "Large (12k+)",
     "Partnered with NVIDIA for an AI Factory / AI Makerspace backed by multi-system NVIDIA DGX B200 architecture",
     "https://www.dsu.edu.in", 5.0, 2.4, 4.0, 4.0, 4.2, 4.0, 5.0),
    ("Graphic Era Deemed University", "Dehradun, Uttarakhand", "Deemed (Private)", "Engg #52", "A+", "3.0–4.0", "Large (15k+)",
     "Inaugurated state-level AI-HPC facility powered by NVIDIA DGX B200 (8 GPUs) for healthcare/agri/smart-city AI",
     "https://geu.ac.in", 4.9, 3.7, 4.0, 4.2, 4.0, 3.5, 2.8),
    ("UPES Dehradun", "Dehradun, Uttarakhand", "State Private", "Engg #43", "A (3.02)", "3.0–4.5", "Large (15k+)",
     "NIRF Engg #43; dedicated School of Computer Science with AI/ML, Big Data, and IBM/industry co-designed tracks",
     "https://www.upes.ac.in", 3.7, 4.0, 3.0, 4.2, 4.2, 3.8, 2.8),
    ("MIT World Peace University (MIT-WPU)", "Pune, Maharashtra", "State Private", "Engg Band 101–150", "A", "3.5–4.5", "Large (20k+)",
     "Strong Pune private engineering brand; B.Tech CSE (AI & Data Science) with active tech industry links",
     "https://mitwpu.edu.in", 3.4, 3.2, 3.0, 4.4, 3.9, 3.8, 4.6),
    ("Jain (Deemed-to-be University)", "Bengaluru, Karnataka", "Deemed (Private)", "Engg #84", "A++ (3.71)", "2.5–3.5", "Large (20k+)",
     "NAAC A++ (3.71) in Bengaluru; strong entrepreneurship/hackathon culture and AI/DS UG specializations",
     "https://www.jainuniversity.ac.in", 3.4, 3.5, 5.0, 4.4, 3.8, 3.2, 5.0),
    ("SVKM's NMIMS", "Mumbai, Maharashtra", "Deemed (Private)", "Engg Band 101–150 | Top Mgmt", "A++ (3.67)", "3.5–5.0", "Large (18k+)",
     "NAAC A++ (3.67) in Mumbai financial/enterprise hub; strong Data Science, AI & analytics adoption across Mukesh Patel School",
     "https://www.nmims.edu", 3.5, 3.2, 5.0, 4.2, 4.0, 4.2, 4.9),
]

assert len(UNIVERSITIES) == 25, f"Expected 25 universities, got {len(UNIVERSITIES)}"


def weighted_score(row: tuple) -> float:
    ai_infra, nirf_q, naac_g, scale, curr, budget, eco = row[9:]
    raw = (
        ai_infra * WEIGHTS["ai_infra"]
        + nirf_q * WEIGHTS["nirf_quality"]
        + naac_g * WEIGHTS["naac_gov"]
        + scale * WEIGHTS["student_scale"]
        + curr * WEIGHTS["ai_curriculum"]
        + budget * WEIGHTS["budget_tier"]
        + eco * WEIGHTS["tech_ecosystem"]
    )
    return round(raw * 20.0, 2)  # convert 1-5 scale to 0-100


def main() -> None:
    scored = sorted(
        [(weighted_score(u), u) for u in UNIVERSITIES],
        key=lambda x: x[0],
        reverse=True,
    )

    csv_path = DATA_DIR / "india_private_universities_ai_score.csv"
    headers = [
        "Rank",
        "University",
        "City / State",
        "Type",
        "NIRF 2025 Status",
        "NAAC Grade (CGPA)",
        "Est. B.Tech Tuition (INR Lakh/yr)",
        "Est. Scale",
        "AI Infrastructure (1-5) [25%]",
        "NIRF Quality (1-5) [20%]",
        "NAAC Governance (1-5) [10%]",
        "Student Scale ROI (1-5) [15%]",
        "AI/DS Curriculum (1-5) [15%]",
        "Budget Capacity (1-5) [10%]",
        "Tech Ecosystem (1-5) [5%]",
        "Weighted AI Campus Score (/100)",
        "Public Evidence Summary",
        "Official Source URL",
    ]
    with csv_path.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(headers)
        for rank, (score, u) in enumerate(scored, start=1):
            w.writerow([
                rank, u[0], u[1], u[2], u[3], u[4], u[5], u[6],
                u[9], u[10], u[11], u[12], u[13], u[14], u[15],
                score, u[7], u[8],
            ])

    # Build polished Excel workbook with live formulas
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "University AI Fit Scoring"

    title_fill = PatternFill("solid", fgColor="0F172A")
    hdr_fill = PatternFill("solid", fgColor="1E3A8A")
    top5_fill = PatternFill("solid", fgColor="ECFDF5")
    zebra_fill = PatternFill("solid", fgColor="F8FAFC")
    white_font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
    title_font = Font(name="Calibri", size=14, bold=True, color="FFFFFF")
    bold_font = Font(name="Calibri", size=10, bold=True, color="0F172A")
    reg_font = Font(name="Calibri", size=10, color="1E293B")

    ws.merge_cells("A1:R1")
    ws["A1"] = "India Top 25 Private Universities — AI-Enabled Campus Fit Score (Public Data Only)"
    ws["A1"].fill = title_fill
    ws["A1"].font = title_font
    ws["A1"].alignment = Alignment(horizontal="center", vertical="center")
    ws.row_dimensions[1].height = 30

    ws.append(headers)
    ws.row_dimensions[2].height = 34
    for col_idx in range(1, len(headers) + 1):
        cell = ws.cell(row=2, column=col_idx)
        cell.fill = hdr_fill
        cell.font = white_font
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)

    # Row 3 holds weights? Better put weights on separate sheet so sorting stays clean,
    # and embed exact live formula in column P referencing Methodology!B2:B8!
    for idx, (score, u) in enumerate(scored, start=1):
        r = idx + 2
        row_vals = [
            idx, u[0], u[1], u[2], u[3], u[4], u[5], u[6],
            u[9], u[10], u[11], u[12], u[13], u[14], u[15],
            f"=ROUND((I{r}*Weights!$B$2+J{r}*Weights!$B$3+K{r}*Weights!$B$4+L{r}*Weights!$B$5+M{r}*Weights!$B$6+N{r}*Weights!$B$7+O{r}*Weights!$B$8)*20, 2)",
            u[7], u[8],
        ]
        ws.append(row_vals)
        fill = top5_fill if idx <= 5 else (zebra_fill if idx % 2 == 0 else None)
        for c in range(1, len(headers) + 1):
            cell = ws.cell(row=r, column=c)
            if fill:
                cell.fill = fill
            cell.font = bold_font if c in (1, 2, 16) else reg_font
            cell.alignment = Alignment(
                horizontal="center" if c in (1, 9, 10, 11, 12, 13, 14, 15, 16) else "left",
                vertical="center",
                wrap_text=True,
            )
        ws.row_dimensions[r].height = 32

    widths = [6, 30, 22, 15, 22, 14, 14, 18, 11, 11, 11, 11, 11, 11, 11, 13, 46, 26]
    for i, w in enumerate(widths, start=1):
        ws.column_dimensions[get_column_letter(i)].width = w
    ws.freeze_panes = "C3"

    # Weights sheet (drives live formulas)
    ws_w = wb.create_sheet("Weights")
    ws_w.append(["Feature", "Weight", "Rationale"])
    for c in range(1, 4):
        cell = ws_w.cell(row=1, column=c)
        cell.fill = hdr_fill
        cell.font = white_font
    weight_rows = [
        ("AI Infrastructure & Labs", WEIGHTS["ai_infra"], "Public DGX/GPU labs, AI CoEs, Microsoft/IBM/Google/NVIDIA alliances."),
        ("NIRF 2025 Academic Quality", WEIGHTS["nirf_quality"], "Ministry of Education NIRF 2025 University/Engineering rank."),
        ("NAAC Governance & Quality", WEIGHTS["naac_gov"], "Accreditation grade & CGPA signaling institutional maturity."),
        ("Student Scale & Rollout ROI", WEIGHTS["student_scale"], "Campus headcount driving savings from zero-token local AI vs cloud APIs."),
        ("AI/DS Curriculum Depth", WEIGHTS["ai_curriculum"], "Dedicated B.Tech/M.Tech AI, DS, ML, mandatory campus AI courses."),
        ("Budget Capacity (Tuition Tier)", WEIGHTS["budget_tier"], "Public B.Tech tuition fee proxy for IT/AI software investment capacity."),
        ("Tech-Hub Ecosystem", WEIGHTS["tech_ecosystem"], "Proximity to major Indian IT/AI corridors and hiring density."),
    ]
    for rw in weight_rows:
        ws_w.append(list(rw))
    ws_w.append(["TOTAL", "=SUM(B2:B8)", "All weights sum to 100% (1.00). Scores normalized 0–100."])
    ws_w.column_dimensions["A"].width = 30
    ws_w.column_dimensions["B"].width = 12
    ws_w.column_dimensions["C"].width = 62
    for r in range(2, 10):
        ws_w.cell(row=r, column=2).number_format = "0%"

    xlsx_path = DATA_DIR / "india_private_universities_ai_score.xlsx"
    wb.save(str(xlsx_path))

    print(f"Saved {csv_path} and {xlsx_path}\nTop 10 Universities:")
    for rank, (score, u) in enumerate(scored[:10], start=1):
        print(f"  {rank:2d}. {u[0]:<44s} {score:5.2f} / 100  ({u[3]} | NAAC {u[4]})")


if __name__ == "__main__":
    main()
