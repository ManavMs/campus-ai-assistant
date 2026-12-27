# CampusVault AI — 3-Minute Pitch Script (University Vice Chancellor)

**Target length:** ~3:00 minutes (~440 words at ~145 wpm)
**Audience:** University Vice Chancellor (non-technical executive)
**Tone:** Calm, credible, honest, plain-language

---

### Slide 1 — Opening Hook (0:00–0:20)
Every semester, your students, faculty, and deans dig through hundreds of pages of syllabi, exam rules, and accreditation handbooks. Today, most people copy-paste those documents into public cloud chatbots. That saves time — until confidential exam policies, student records, or research drafts leave your campus.

### Slide 2 — Why On-Device AI Matters (Plain Language) (0:20–0:55)
Think of it this way. Using a public cloud AI is like photocopying your Registrar's files and mailing them to someone else's office just to ask a question. On-device AI keeps the entire librarian inside your own locked room. Nothing leaves your campus Wi-Fi — helping you stay ahead of India's DPDP Act privacy rules. There is zero per-question API bill, whether ten students use it or forty thousand. And it keeps working even when the internet drops.

### Slide 3 — What We Built (0:55–1:15)
Meet CampusVault AI. It runs an open-source, 1.54-billion-parameter model — Qwen 2.5 — completely offline on an ordinary 8-gigabyte laptop with no dedicated GPU. To test it honestly, we loaded the official 157-page AICTE Model Curriculum for B.Tech in AI and Data Science.

### Slide 4 — Live Demo: Grounded Answers & Citations (1:15–1:40)
Here is the live assistant running right on localhost. Notice the green badge: zero cloud calls. When a dean or student asks about theory versus practical grading or credit rules, it answers in seconds, cites the exact PDF page number, and shows the verbatim passage it read — so any human can verify the source in one glance.

### Slide 5 — Live Demo: Refusing to Guess (1:40–1:58)
Just as important is what happens when the answer is not in the document. Ask for a minimum attendance percentage — a question where normal chatbots happily invent "seventy-five percent" — and CampusVault says plainly: "Not found in the provided document."

### Slide 6 — Honest Measurement & Ablation (1:58–2:25)
We did not stop at a demo. We wrote 25 test questions — ten easy, ten hard, and five traps — and ran them twice on this same laptop, changing one variable at a time. On the screen are the real numbers: accuracy, latency, memory used, and hallucination rate — plus the exact before-and-after impact of our improvement, and the three worst failures we will fix next.

### Slide 7 — Who Should Adopt First (Part C) (2:25–2:45)
We also scored 25 private Indian universities using only public NIRF, NAAC, tuition, and lab data. BITS Pilani, Manipal, VIT, SRM, and Amrita lead on overall enterprise fit — while DGX-ready campuses like Bennett, Mahindra, and Dayananda Sagar make ideal four-week pilot partners.

### Slide 8 — Close & Pilot Offer (2:45–3:00)
Here is our ask: pick one department handbook — 50 to 200 pages — and run a four-week on-campus pilot. We measure accuracy honestly with your faculty, keep 100 percent of your data inside your building, and only scale when the numbers earn it. Thank you.
