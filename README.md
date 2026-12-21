# Gauging SI-OS — Company-Wide Super Intelligence Operating System

An **Ontology-governed, multi-agent Super Intelligence Operating System (SI-OS)** for **Gauging & Automation Pte Ltd (Singapore)** — built step by step on **Grok University's AI Durable Skills Framework**.

> **Strategic Intent:** Process instrumentation is not a sunset industry — **box-moving hardware distribution is**. Gauging SI-OS is not a standalone quotation script; it is a **company-wide operating system** designed to transition a ~12-person Singapore process instrumentation distributor & systems integrator from shrinking catalog margins into a **high-margin compliance, engineering, and recurring-service business model** — leveraging its existing licenses, installed base, and cross-selling across every department.

---

## 1. Strategic Foundation: 4 Verified Moats × 4 Growth Pillars

Every workflow in Gauging SI-OS — from Sales RFQs to Service dispatches and Project handovers — actively surfaces opportunities tied to G&A's verified, hard-to-replicate assets:

### Verified Organizational Moats (`ontology/01_entities_and_relationships.yaml`)
| Moat ID | Verified Asset | Why Competitors Cannot Easily Replicate It |
| :--- | :--- | :--- |
| **`MOAT-NEA-RAD`** | **NEA Radioactive License** | Licensed to import, transport, commission, consult (RSO), and repatriate/dispose of spent gamma-ray nucleonic sources for LTA MRT tunnelling and petrochemical plants. |
| **`MOAT-BCA-ISO`** | **BCA Contractor Status + ISO 9001 / 45001** | Qualified for million-dollar turnkey engineering packages with audited quality & HSE governance. |
| **`MOAT-BTU-CLAMP`** | **Contrec BTU & Portable Clamp-On Flow Gear + Field Service** | Low-friction on-site verification audits that open doors to retrofits and recurring Annual Maintenance Contracts (AMCs). |
| **`MOAT-JI-SIL2`** | **35+ Years Jurong Island Access + SIL 2 / Tank Gauging Track Record** | Deep brownfield installed base and HSE credentials for high-hazard custody transfer and API 2350 overfill protection. |

### 4 Strategic Growth Pillars & Cross-Sell Engine
1. **Data Centre Liquid Cooling & Thermal/Water Audits** — IMDA PUE 1.25–1.30 / SS 715:2025 / PUB Water Efficiency sub-metering → fixed-fee chilled-water & CDU verification audits converting into retrofit packages and annual AMCs.
2. **Green Fuels, Ammonia Bunkering & Tank Safety** — Jurong Island tank repurposing (ammonia, hydrogen blends, SAF, methanol), MPA SS 648 / TR 148 custody transfer, SIL 2 Independent High Level Alarm (IHLA), and toxic gas detection.
3. **Carbon Tax MRV & NEA Nucleonic Lifecycle Desk** — Annual metering uncertainty health checks for Singapore's S$45 → S$50–80/tCO2e carbon tax regime, plus turnkey NEA radioactive source compliance & decommissioning retainers.
4. **Brownfield IIoT & Instrument-as-a-Service** — Low-risk HART/Modbus-to-MQTT/LoRaWAN edge retrofits for legacy 4–20 mA assets plus pre-calibrated rental skids (clamp-on ultrasonic, oil-on-water, nucleonic density) for shutdowns and tunnelling.

---

## 2. Company-Wide Workflow Roadmap (Build One by One)

We state the full organizational blueprint first, then harden each departmental workflow incrementally on top of the same shared Ontology, Skills library, and verified Datasheet/Manual corpus:

| # | Department / Workflow | Core SI-OS Capabilities & Perspective | Status |
| :---: | :--- | :--- | :--- |
| **1** | **Sales & Commercial** *(Indoor + Outdoor Sales / BD)* | Ontology-governed RFQ-to-Quote, 7+10 Outdoor/Engineering Context Gate, Cross-Sell & Upsell engine (audits, AMCs, spares, NEA RSO), Dual PDFs (Customer Draft + Internal Governance Review), formula-driven local Excel costing & registers (`Costing_*.xlsx`, `RFQ-Reg.xlsx`, `Quotation-List_2026.xlsx`). | **Live (v0.5)** |
| **2** | **Executive Governance** *(General Manager)* | Hard Tier 2/3 commercial data isolation (zero margin/cost/discount leakage to external LLMs or customer PDFs), automatic GM escalations (Standard GP < 25%, Systems GP < 50%, Special Project Discounts), `VER-01..05` materiality scorecard, persistent sign-off audit log (`data/quote_audit_log.csv`). | **Live (v0.5)** |
| **3** | **Project Management & Systems** *(Systems / Projects Dept)* | Systems routing (`>=50% GP`), multi-discipline Balance-of-System BOM curation (meters, control valves, flow computers, chemical analysis). *Next:* 15-year installed-base & past-project archive lookup (e.g., terminal expansions), engineering submittals, sizing records, FAT/SAT & handover packs. | **Foundation Live · Expanding** |
| **4** | **Service Team** *(Field Service & Calibration)* | *Next Wave:* Service job briefs, instant retrieval of latest OEM operating manuals / wiring / fault-code guides from the RSI corpus, RAMS & calibration certificate drafting, NEA RSO checklists, and field-to-sales retrofit/AMC cross-sell capture. | **Planned** |
| **5** | **Procurement & Principal Relations** | *Next Wave:* Special Price Request (SPR) & principal co-funding workflow (e.g., sharing discount loads with Emerson/Siemens), supplier POs, AVL compliance checks, and lead-time tracking. | **Planned** |
| **6** | **Finance & Administration** | *Next Wave:* Delivery-to-invoicing workflows, BCA milestone progress claims, AMC renewal radar, and quoted-vs-actual GP reconciliation. | **Planned** |

---

## 3. System Architecture (Current Live Stack)

```
┌───────────────────────────────────────────────────────────────────────────┐
│  Live Dark-Mode Tailwind SI-OS Cockpit  (GET /cockpit)                     │
│  • RFQ Runner & Context Gate   • Dual PDF Downloads   • GM Sign-Off Audit │
│  • Local Excel Register Viewer • Portable Agent Skills Inspector          │
└────────────────────────────────────┬──────────────────────────────────────┘
                                     │ FastAPI (app/main.py)
┌────────────────────────────────────▼──────────────────────────────────────┐
│  Multi-Agent QuoteOrchestrator  (agents/orchestrator.py)                  │
│  Phase A0 : Tier-3 Pre-Intake Commercial Redaction → Requirements Intake  │
│  Phase A1 : Pre-RAG Physics & System-Component Query Expansion → RAG      │
│  Phase A2 : Layer 1 Discipline Gate + Layer 2 LLM BOM Curator (Gemini)    │
│  Phase B  : OntologyEngine (Routing, Physics Guardrails, 7+10 Gate,       │
│             Cross-Sell Pillars, Pre-Pricing Quarantine)                   │
│  Phase C  : Tier-1 Sanitized Technical Narrative (Gemini 3.5 Flash-Lite)  │
│  Phase D  : Local Deterministic Tier-2/3 Pricing & GP Escalation Check    │
│  Phase E  : Dual PDF Split + Local Excel Costing/Registers + VER-01..05   │
└────────────────────────────────────┬──────────────────────────────────────┘
                                     │
     ┌───────────────────────────────┼───────────────────────────────┐
     ▼                               ▼                               ▼
┌────────────────────┐    ┌──────────────────────┐    ┌──────────────────────┐
│ Ontology & Rules   │    │ Textbook-Grounded    │    │ RSI Datasheet &      │
│ ontology/*.yaml    │    │ Portable Skills      │    │ Manual Corpus (1000+)│
│ • Entities & Moats │    │ skills/*/SKILL.md    │    │ scripts/rsi_datasheet│
│ • Governance Gates │    │ • Governance         │    │ _harness.py          │
│ • Backlog & Skills │    │ • Flow / Level / P&T │    │ • Sales Datasheets   │
│   Tracker          │    │ • Valves / Analytical│    │ • Service Manuals    │
└────────────────────┘    │ • Ex / SIL / Safety  │    │ • Project Eng Guides │
                          └──────────────────────┘    └──────────────────────┘
```

### Portable Textbook-Grounded Agent Skills (`skills/`)
All instrument-selection skills are grounded in the **top 3 authoritative process instrumentation & automation textbooks** (Lipták's *Instrument Engineers' Handbook*, McMillan & Considine's *Process/Industrial Instruments and Controls Handbook*, and ISA's *Measurement and Control Basics* / Kuphaldt's *Lessons in Industrial Instrumentation*) and exposed live via `GET /api/skills`:
- `skills/ga-rfq-governance/SKILL.md` — Routing, Tier 2/3 data isolation, 7+10 Context Gate, GM escalations, pragmatic AI disclosure.
- `skills/ga-instrumentation-physics/SKILL.md` — Master textbook-grounded screening framework, universal elimination rules, and commercial anti-price-out guardrails.
- `skills/ga-select-flow/SKILL.md` — Flow measurement selection (Coriolis, Magflow, Oval Wheel PD, Ultrasonic, Vortex, DP, Thermal Mass, MPA SS 648 / TR 148).
- `skills/ga-select-level-pressure-temp/SKILL.md` — Level (FMCW Radar, GWR, Radiometric Nucleonic, Hydrostatic, Switches), Pressure & True Embedded-Sensor MVT, and Temperature (RTD/TC/Thermowell wake frequency).
- `skills/ga-select-valves-analytical-safety/SKILL.md` — Control valves ($C_v$, $F_L$, cavitation/flashing, IEC 60534), Analytical & sampling conditioning, Hazardous Area (IECEx/ATEX), SIL 2/3 (IEC 61511), API 2350, and NEA Nucleonic RSO.

### RSI (Recursive Self-Improvement) Datasheet & Manual Harness (`scripts/rsi_datasheet_harness.py`)
Maintains a verified corpus of **1,000+ clean process instrumentation datasheets, service manuals, and project engineering guides** under `data/datasheets/` (gitignored binary PDFs, tracked quality audit in `benchmarks/rsi_corpus_report.json`):
1. **Audit & Score:** Validates PDF magic bytes, `.txt` extract quality, instrumentation discipline coverage, and Sales / Service / Projects workflow balance.
2. **Diagnose & Self-Refine:** Identifies weakest disciplines/workflows and automatically updates learned failure/blocklist rules (`data/rsi_harvest_state.json`) so broken links, HTTP 403 portals, and marketing flyers are skipped on future passes.
3. **Polite Fetch & Verify:** Rate-limited downloads of verified public datasheets/manuals with instant `pdftotext` extraction and quality gating before admission.
4. **Re-Score Loop:** Repeats until the corpus meets target size (`>= 1,000` clean verified documents) and discipline/workflow quality thresholds.

---

## 4. Clean Repository Structure

```text
gauging-sios/
├── app/
│   ├── main.py                      # FastAPI entry point & /cockpit route
│   ├── api/routes/quote.py          # /api/health, /api/quote/*, /api/excel/*, /api/skills, /api/products/*
│   ├── core/                        # Settings (Gemini 3.5 Flash-Lite default) & DI
│   ├── models/schemas.py            # Strict Pydantic contracts (Quote, Governance, VER Scorecard)
│   ├── services/                    # OntologyEngine, RAGService, PricingService, LLM, PDF, Excel, AuditLog, SkillsLoader, Verification
│   └── static/cockpit.html          # Sleek dark-mode Tailwind SI-OS Cockpit UI
├── agents/                          # Multi-agent pipeline (Orchestrator, Intake, Matching, SolutionDesign, Pricing, Proposal)
├── ontology/                        # Organizational skeleton, entities/moats, governance rules, durable skills tracker, gap backlog
├── skills/                          # Portable textbook-grounded SKILL.md library (loaded via /api/skills)
├── config/datasheet_sources.yaml    # Curated public datasheet & manual URL registry across principals & disciplines
├── scripts/
│   ├── rsi_datasheet_harness.py     # RSI closed-loop datasheet & manual audit / hunt / quality harness
│   ├── crawl_ga_home_datasheets.py  # Polite resumable crawler for gauging.com.sg
│   ├── build_product_catalog.py     # Catalog builder from verified datasheets
│   ├── generate_pseudo_prices.py    # Sandbox Tier-2/3 pseudo price book generator
│   ├── run_golden_benchmarks.py     # 5 Golden Benchmark RFQ live runner
│   └── run_ai_approaches_experiment.py # 3-Approach AI architecture benchmark
├── benchmarks/                      # Tracked benchmark PDFs, sample Excel workbooks, experiment & RSI corpus reports
├── tests/                           # Automated unittest suite (Ontology, Verification, Excel/Skills, RSI Harness)
└── data/                            # Local datasheets (1,000+ PDFs/.txt, gitignored), Excel workflows, proposals, audit CSV
```

---

## 5. Quick Start

```bash
# 1. Install dependencies (Python 3.11+)
pip install -r requirements.txt

# 2. Configure environment (Google Gemini 3.5 Flash-Lite default)
cp .env.example .env
# Edit .env and set GEMINI_API_KEY=... (or run offline with deterministic fallback)

# 3. Run the FastAPI backend & live Tailwind Cockpit
uvicorn app.main:app --host 127.0.0.1 --port 8000
# Open http://127.0.0.1:8000/cockpit  (API docs at /docs)

# 4. Run the full automated test suite
python3 -m unittest discover -s tests -v

# 5. Audit or expand the 1,000+ datasheet/manual corpus via the RSI Harness
python3 scripts/rsi_datasheet_harness.py --audit-only
python3 scripts/rsi_datasheet_harness.py --iterations 2
```

---

## 6. Key API Endpoints

| Endpoint | Purpose |
| :--- | :--- |
| `GET /cockpit` | Live dark-mode Tailwind SI-OS Cockpit UI |
| `GET /api/health` | LLM provider/model status, verified datasheet count, RAG index health |
| `POST /api/quote/draft` | Run full Ontology-governed RFQ-to-Quote pipeline (Dual PDFs + Excel + `VER-01..05`) |
| `POST /api/quote/signoff` | Record GM / Project Lead sign-off decision into persistent audit CSV |
| `GET /api/quote/audit-log` | Retrieve recent quotation governance & sign-off records |
| `GET /api/skills` | Inspect all portable textbook-grounded Agent Skills (`skills/*/SKILL.md`) |
| `GET /api/excel/registers` | Live status of `RFQ-Reg.xlsx`, `Quotation-List_2026.xlsx`, and `Costing_*.xlsx` |
| `GET /api/products/search?q=...` | Search the verified datasheet & manual knowledge base |

---

## 7. Governance & Data-Privacy Principles

- **Zero Tier-3 Leakage:** Principal costs, discount tiers, gross-profit floors, and special commercial negotiations are redacted *before* any LLM intake call and stripped from Customer-Ready Draft PDFs.
- **Physics Before Pricing:** Missing critical process parameters (fluid conductivity, viscosity, NPSH, hazardous zone, media compatibility) quarantine commercial pricing and trigger the 7+10 Context Gate instead of guessing.
- **Verify Every Output:** Automated `VER-01..05` materiality checks + human-in-the-loop GM sign-off for Systems (`>=50% GP`), low-margin (`<25% GP`), or Special Project Discount deals.
