---
name: ga-rfq-governance
description: Portable SI-OS RFQ-to-Quote Governance Skill for Gauging & Automation Pte. Ltd. Enforces department routing, two-tier GP floors, Tier 1/2/3 data isolation, brownfield account history & M&A checks, principal co-funding escalation, Option C AI disclosure, and VER-01..VER-05 verification.
version: 1.0.0
owner: Gauging & Automation SI-OS
---

# G&A RFQ-to-Quote Governance Skill

Use this skill whenever processing an incoming customer RFQ, reviewing a quotation draft, or auditing commercial/technical governance before customer release.

## 1. Department Routing & GP Floors
* **Systems / Projects (`Project Management / Systems`):** Any integrated flowmetering, dosing, tank gauging, de-watering, skid, sampling, or overfill system.
  * Mandatory GP Floor: **`>= 50.0%`**
  * Mandatory Human Gate: **GM Technical Sign-Off (`GATE-TECH-LARGE-SYS`)** + **GM Commercial Margin Check (`GATE-COMM-SYS-GP50`)**.
* **Standard Instrumentation Supply (`Indoor Sales`):** Catalog transmitters, switches, gauges, spares, and standalone verification audits.
  * Mandatory GP Floor: **`>= 25.0%`**
  * Mandatory Human Gate: **GM Commercial Margin Check (`GATE-COMM-GP25`)** ONLY when GP `< 25.0%`.

## 2. Hard Data Classification & Pre-Intake Isolation
* **Tier 1 (Customer-Safe):** Datasheets, sell prices, technical clarifications, Customer-Ready Draft PDF.
* **Tier 2 (Internal Operational):** `RFQ-Reg.xlsx`, `Quotation-List_2026.xlsx`, standard `Costing_Customer_YYYYMMDD.xlsx`, standard principal price books (`Siemens-PL-2026.xlsx`). **NEVER enters external LLM prompts or Customer PDFs.**
* **Tier 3 (Restricted Executive):** Special project discounts, negotiated net buy rates, urgent principal load-sharing negotiations (e.g., GM calling Emerson to share an extra 5% discount when GP is already 10%).
  * **CRITICAL RULE:** Strip internal GP%, discount, and principal co-funding text **BEFORE Phase A0 (Intake LLM)** as well as before downstream proposal LLMs.

## 3. Outdoor Sales Commercial Handshake & Brownfield Account Check
Never quote blindly on standard pricing without confirming:
1. Project stage (Budgetary vs. Active Tender vs. Urgent Replacement).
2. Price-sensitive competitive bid vs. Spec-driven.
3. Known competitors or target budget.
4. Strategic cross-sell/upsell path (DC Verification Audit, Green Fuels Tank Safety, Carbon MRV, NEA Nucleonic Desk, Brownfield IIoT).
5. **Project History & Channel-Conflict Check:** Have we sold to this project before?
6. **Brownfield Installed-Base & M&A Ownership Check (Day 4 Rule):** For legacy terminals/plants (e.g., 10–15+ year old tank farms), check G&A's **historical project files** to verify installed equipment compatibility, AND verify whether **site ownership changed hands** (new owners often change AVLs and brand preferences!).
7. **End-User AVL & Value-Chain Role:** Is the buyer the main EPC or a package/skid supplier?

## 4. Calibrated Sizing Authority
* **Default (`GA_Engineering_Sizing`):** G&A engineers are trained to size standard instrumentation in-house. Do NOT introduce unnecessary principal sizing delays.
* **Escalate (`Principal_Confirmation_Recommended`) ONLY on Low Confidence:** Novel uncharacterized fluids, drifting chemical supply quality/metallurgy, pre-pump NPSHa cavitation boundaries, updated regulatory/industry calculation standards, or missing catalog coverage.

## 5. Pragmatic AI Disclosure Policy (Option C)
* **Internal (Always):** Log active LLM model, `VER-01`..`VER-05` scorecard, and GM/engineer sign-off in the Internal Governance Review Sheet and `data/quote_audit_log.csv`.
* **Customer (Conditional):** Do NOT add unsolicited AI disclaimers to routine quotes — G&A engineers own and sign off all engineering & commercial terms. Include the concise disclosure footer ONLY when GM or Outdoor Sales flags `requires_customer_ai_disclosure=true` per client tender/NDA rules.

## 6. Dual-Output & Automated Eval-Audit Loop (`VER-01`..`VER-05`)
Always emit **two cleanly separated PDFs** (Customer-Ready Draft PDF vs. Internal Governance Review Sheet) plus a local Tier-2/3 **Excel Costing Workbook** (`Costing_Customer_YYYYMMDD.xlsx`), and verify:
* `VER-01` (HIGH): Every SKU cites a real datasheet; zero physics-excluded or off-discipline SKUs in BOM.
* `VER-02` (HIGH): Zero Tier 2/3 cost, GP%, MOAT IDs, or internal notes in LLM prompts or Customer PDF.
* `VER-03` (HIGH): All mandatory GM gates block release until signed off.
* `VER-04` (MEDIUM): Missing commercial/technical context explicitly flagged with actionable questions.
* `VER-05` (MEDIUM): Cited moats match verified registry & sizing authority obeys G&A policy.
