# AI Durable Skills Tracker — G&A SI-OS Build Journey

Aligned to **Grok University's AI Durable Skills Framework** (2 Families · 7 Domains · 28 Durable Skills) and **5 AI Adoption Maturity Levels**.  
Every phase of building G&A's SI-OS deliberately practices specific skills on real work using the **3-step JTBD loop**:
1. Pick 1 *AI Thinking* skill + 1 *AI Fluency* skill
2. Write a Task Statement (`Verb + Object + Context`)
3. Verify the deliverable on real work

---

## Day 1 Completed — Phase 1 Locked & Phase 2 v1 Ontology Foundation

### Skills Practiced Today (6 of 28)

| Family | Domain | Skill | How You Practiced It Today | Verification Artifact |
| :--- | :--- | :--- | :--- | :--- |
| **AI Thinking** | Critical Reasoning | **Frame the problem** | Scoped the SI-OS to a 12-pax Excel-driven distributor, anchored on RFQ-to-Quote + principal cost protection, and clarified sandbox-to-pitch intent | `ontology/00_company_operating_skeleton.md` |
| **AI Thinking** | Critical Reasoning | **Map system-wide effects** | Connected strategic business rejuvenation (DC cooling, green fuels, Carbon MRV, NEA nucleonics) into the Ontology so AI doesn't just automate a shrinking box-moving workflow | `ontology/01_entities_and_relationships.yaml` (Layer 1) |
| **AI Thinking** | Judgment & Accountability | **Form independent judgments** | Corrected AI's initial assumptions with real ground truth (25% GP threshold, large-project GM tech sign-off, 3 real quoting pain points) instead of deferring by default | `ontology/02_governance_and_rules.yaml` |
| **AI Fluency** | Instruction & Context | **Supply relevant context** | Supplied exact org structure, real Excel workbooks (`RFQ-Reg.xlsx`, `Costing_Customer_YYYYMMDD.xlsx`, `Siemens-PL-2026.xlsx`, `Quotation-List_2026.xlsx`), and strategic context | `ontology/01_entities_and_relationships.yaml` (Layers 2–3) |
| **AI Fluency** | Output Verification | **Check sources and facts** | Fact-checked all 4 G&A moats against first-hand internal knowledge (`verified_internal`) while tagging external 2026 regulatory stats as `hypothesis_to_verify` until primary-source checked | `ontology/01_entities_and_relationships.yaml` (`verification_status`) |
| **AI Fluency** | Agent & Workflow Ops | **Protect data and privacy** | Defined 3-tier access rules (isolating Tier 2 standard costs from LLMs/customers and Tier 3 special discounts to GM/Lead) + anonymized public social posts | `ontology/02_governance_and_rules.yaml` (`data_tiers`) |

### Today's Upgraded JTBD Task Statement (Day 1)
> *"Map G&A's 6-function operating model, Excel handoffs, verified strategic moats, and RFQ-to-Quote governance rules into a machine-readable v1 Ontology so AI agents solve context-blind over-specification while protecting principal cost data."*

---

## Day 2 Completed — Ontology Wired Into Code + Data Isolation & Physics Guardrails

### Day 2 JTBD Task Statement (User-Authored)
> *"Integrate v1 Ontology into the quotation process and enforce data isolation, contextualize the task so that cross and upselling to the customer are possible, and also for special project / discounts, the approval should come from the GM."*

#### Additional Skills Practiced on Day 2 (+7 New → 13 of 28 Total)

| Family | Domain | Skill | How You Practiced It on Day 2 | Verification Artifact |
| :--- | :--- | :--- | :--- | :--- |
| **AI Fluency** | Delegation | **Break work into tasks** | Split the quotation pipeline into Human (Outdoor Sales / Systems / GM), Deterministic Python (local costing, routing, physics gates), and Tier-1-only LLM steps | `agents/orchestrator.py` |
| **AI Fluency** | Delegation | **Judge what to delegate** | Added real Systems/Projects department routing (`>= 50% GP` floor vs `>= 25%` Standard) and GM approval for special project discounts | `ontology/02_governance_and_rules.yaml`, `app/services/ontology_engine.py` |
| **AI Thinking** | Critical Reasoning | **Think critically** | Supplied a real-world engineering trap RFQ (Google Jurong Island DC low-conductivity viscous coolant upstream of pump) to stress-test the system | `tests/test_ontology_day2.py` |
| **AI Thinking** | Critical Reasoning | **Detect bias in AI output** | Caught naive RAG/LLM "coolant -> Magflow" and "viscous -> Turbine" bias plus pre-pump NPSH cavitation risk using deterministic physics guardrails | `app/services/ontology_engine.py` (`evaluate_engineering_physics`) |
| **AI Fluency** | Output Verification | **Evaluate AI output** | Audited the live verbatim Outdoor Sales Brief Card & Engineering Clarifications against real Singapore EPC/DC sales practice and spotted 7 missing high-value questions | `app/services/ontology_engine.py` |
| **AI Fluency** | Instruction & Context | **Refine output through feedback** | Upgraded Context Gate via targeted feedback: added project sales history (channel-conflict check), end-user AVL, EPC vs package supplier, BCA Green Mark, yearly calibration/AMC, BMS protocol, and required accuracy | `ontology/02_governance_and_rules.yaml`, `tests/test_ontology_day2.py` |
| **AI Thinking** | Adaptive Learning | **Share effective AI practices** | Published anonymized daily build-in-public insights (LinkedIn & X) translating industrial ontology & AI skills into reusable patterns | Day 1 & Day 2 posts |

---

## Full 28-Skill Mastery Map (24 of 28 Practiced)

### Family 1: AI Thinking (12 Skills)
- **Critical Reasoning**
  - [x] Frame the problem *(Day 1)*
  - [x] Think critically *(Day 2–4: Audited all 5 Gemini RFQs and identified 5 real industrial quotation holes)*
  - [x] Map system-wide effects *(Day 1)*
  - [x] Detect bias in AI output *(Day 2–4: Caught Magflow bias, level-probe/flyer pollution, and radioactive solids meter in basic RAG)*
- **Judgment & Accountability**
  - [x] Calibrate trust in AI *(Day 3–4: Enforced materiality-first evaluation, G&A sizing authority, and healthy skepticism on BTU/ammonia assumptions)*
  - [x] Form independent judgments *(Day 1–4: Systems >=50% GP floor, G&A sizing policy, Option C pragmatic AI disclosure, deferring prose polish while building foundation)*
  - [ ] Weigh ethical impact *(Day 5: Governance, safety liability, fair commercial use)*
  - [x] Own AI-assisted outcomes *(Day 3–4: Persistent CSV audit trail + GM sign-off + Excel costing formula workbooks)*
  - [x] Disclose AI use *(Day 4: Encoded Option C pragmatic policy — internal log always, conditional customer footer only when tender/NDA requires, set by GM/Outdoor Sales)*
- **Adaptive Learning**
  - [ ] Adapt to new AI capabilities *(Day 5: Model/tool evolution & drift review)*
  - [x] Experiment with AI approaches *(Day 4: Controlled live 3-approach experiment — Zero-Shot vs. Basic RAG vs. Full SI-OS Ontology on Gemini 2.5 Flash)*
  - [x] Share effective AI practices *(Day 1–4: Anonymized LinkedIn/X build-in-public)*

### Family 2: AI Fluency (16 Skills)
- **Delegation**
  - [x] Break work into tasks *(Day 2)*
  - [x] Judge what to delegate *(Day 2–4)*
  - [x] Select AI tools and models *(Day 3–4: Wired live Google Gemini 2.5 Flash alongside deterministic Python & openpyxl)*
  - [x] Define acceptance criteria *(Day 3–4: Executable `VER-01`..`VER-05` scorecard + 16 automated unit tests)*
- **Instruction & Context**
  - [x] Write effective prompts *(Day 4: Senior Singapore instrumentation engineer prompts + Tier-1 BOM curator + anti-price-out & MVT option framing)*
  - [x] Supply relevant context *(Day 1–4)*
  - [x] Refine output through feedback *(Day 2–4: Upgraded dual PDFs, LaTeX cleanup, and live Tailwind cockpit)*
  - [x] Standardize reusable instructions *(Day 4: Packaged deep domain & governance rules into portable `skills/ga-rfq-governance/SKILL.md` and `skills/ga-instrumentation-physics/SKILL.md`)*
- **Output Verification**
  - [x] Evaluate AI output *(Day 2–4)*
  - [x] Check sources and facts *(Day 1–4)*
  - [x] Review AI reasoning *(Day 3–4)*
  - [x] Diagnose AI errors *(Day 3–4: Caught Phase A0 leak, same-second PDF filename collision, and Basic RAG radioactive bulk-solids mismatch)*
- **Agent & Workflow Operations**
  - [ ] Orchestrate multiple agents *(Day 5: Multi-department handoff: Sales -> Systems -> Service -> Finance)*
  - [x] Integrate AI into workflows *(Day 4: Automated local `RFQ-Reg.xlsx`, formula-driven `Costing_Customer_YYYYMMDD.xlsx`, `Quotation-List_2026.xlsx`, and live `/cockpit` UI)*
  - [ ] Intervene on agent drift *(Day 5: Weekly exception & drift review loop)*
  - [x] Protect data and privacy *(Day 1–4: Proven zero Tier-3 leak even in live Gemini 2.5 Flash experiment!)*

---

## Day 4 Completed — Excel Integration, Portable Agent Skills, Live Tailwind Cockpit & 3-Approach Experiment

### Day 4 Upgraded JTBD Task Statement
> *"Test 3 distinct AI architectures (Zero-Shot, Basic RAG, and Full SI-OS) on messy real-world RFQs to quantify trade-offs, integrate local Tier-2/3 Excel workbooks and a live Tailwind cockpit into G&A's workflow, and codify deep process instrumentation knowledge into portable Agent Skills."*

### Shipped in Code
- [x] **Known Gaps Backlog & Option C Disclosure:** Logged all 5 real-world quotation holes into [`ontology/04_known_gaps_backlog.md`](04_known_gaps_backlog.md), encoded Option C pragmatic AI disclosure in [`ontology/02_governance_and_rules.yaml`](02_governance_and_rules.yaml), fixed same-second PDF filename collisions, and stripped stray Gemini LaTeX tokens in [`app/services/pdf_proposal.py`](../app/services/pdf_proposal.py).
- [x] **Local Excel Workflow Integration:** Built [`app/services/excel_workflows.py`](../app/services/excel_workflows.py) generating formula-driven Tier-2/3 `Costing_Customer_YYYYMMDD.xlsx` workbooks (`List -> Discount -> Net Cost -> Sell -> GP% + GM_APPROVAL_CHECK`) and auto-updating `RFQ-Reg.xlsx` & `Quotation-List_2026.xlsx`.
- [x] **Portable Domain Agent Skills:** Packaged G&A governance & deep process instrumentation field knowledge into [`skills/ga-rfq-governance/SKILL.md`](../skills/ga-rfq-governance/SKILL.md) and [`skills/ga-instrumentation-physics/SKILL.md`](../skills/ga-instrumentation-physics/SKILL.md) + [`app/services/skills_loader.py`](../app/services/skills_loader.py).
- [x] **Live Dark-Mode Tailwind Cockpit:** Built [`app/static/cockpit.html`](../app/static/cockpit.html) served directly by FastAPI at `/cockpit` with 5 preset RFQs, Option C disclosure toggle, dual PDF + Excel Costing downloads, Agent Skills viewer, Excel Registers panel, and GM Sign-Off recorder.
- [x] **Controlled 3-Approach AI Experiment:** Ran [`scripts/run_ai_approaches_experiment.py`](../scripts/run_ai_approaches_experiment.py) live on `gemini-2.5-flash` (results saved in [`benchmarks/day4_ai_approaches_experiment.json`](../benchmarks/day4_ai_approaches_experiment.json)); 16/16 unit tests passing.

### Final Milestone: Day 5 — Multi-Department Orchestration, Drift Review & Executive Pitch Deck (`24 -> 28 of 28`)
1. Multi-department handoff workflow (**Sales → Systems → Service → Finance**) + Weekly Agent Drift & Exception Review loop.
2. Ethical & safety-liability governance checklist (`Weigh ethical impact` + `Adapt to new AI capabilities`).
3. Leadership pitch package (ready for your future discussion with Sinsang & Mingxiu).
