---
name: ga-instrumentation-physics
description: Master textbook-grounded Process Instrumentation Selection Framework synthesizing Lipták's Instrument Engineers' Handbook, McMillan & Considine's Process/Industrial Instruments and Controls Handbook, and ISA's Measurement and Control Basics (plus Kuphaldt) — paired with G&A Singapore field guardrails across Sales, Service, and Projects.
version: 2.0.0
owner: Gauging & Automation SI-OS
---

# Master Textbook-Grounded Instrument Selection Framework

This master skill replaces ad-hoc physics heuristics with a systematic, standards-aligned selection methodology grounded in the **top 3 authoritative process instrumentation & automation textbooks**:

1. **Béla G. Lipták — *Instrument Engineers' Handbook* (CRC Press, Vol. 1: *Process Measurement and Analysis*; Vol. 2: *Process Control and Optimization*)** — definitive comparative selection tables, accuracy/turndown envelopes, wetted metallurgy, and failure-mode engineering across every primary variable.
2. **Gregory K. McMillan & Douglas M. Considine — *Process/Industrial Instruments and Controls Handbook* (McGraw-Hill)** *(paired with William C. Dunn's Fundamentals of Industrial Instrumentation and Process Control)* — practical process dynamics, control-valve sizing ($C_v$, $F_L$, cavitation/flashing), multivariable compensation, and closed-loop control tuning.
3. **Thomas A. Hughes — *Measurement and Control Basics* (ISA)** *(paired with David W. Spitzer's ISA Industrial Flow Measurement and Tony R. Kuphaldt's open-access Lessons in Industrial Instrumentation)* — sensor physics, Reynolds number & flow profiling, calibration/uncertainty traceability, hazardous-area protection (IECEx/ATEX), and field loop troubleshooting.

---

## 1. The 8-Gate Universal Screening Protocol (Apply Before Picking Any SKU)

Never jump straight from a keyword in an RFQ or service ticket to a catalog SKU. Run every application through these **8 textbook screening gates** in strict order:

| Gate | Engineering Dimension | Mandatory Data Needed | Immediate Disqualification / Action Rule |
| :---: | :--- | :--- | :--- |
| **G1** | **Measurement Discipline & Objective** | Primary variable (Flow / Level / P / T / Analytical / Control Valve / Safety) + purpose (Indication, Regulatory Control, Custody Transfer, SIL Safety). | **Zero cross-discipline leakage:** Never quote GWR level probes (`LG240/250/270`) for P+T, valve positioners (`PS2`) for BTU/tank gauging, or panel indicators (`ProVu`/`ProtEX`) as primary sensors. |
| **G2** | **Fluid Phase & Composition** | Liquid, gas, steam, slurry, two-phase/flashing, corrosive/toxic/cryogenic, suspended solids, entrained air/bubbles. | Entrained gas (>1–2% void fraction) breaks ultrasonic & degrades Coriolis; flashing liquid demands pressure-recovery check ($P_v$ vs. $P_2$); corrosive/toxic media mandate wetted metallurgy & fugitive-emission seals. |
| **G3** | **Physical & Electrical Properties** | Density ($\rho$), Dynamic Viscosity ($\mu$, cP), Electrical Conductivity ($\sigma$, $\mu$S/cm), Dielectric Constant ($\varepsilon_r$), Vapor Pressure ($P_v$). | Conductivity `< 5 µS/cm` **hard-excludes Magflow**; low $\varepsilon_r$ (`< 1.8`) challenges non-contact radar unless stilling well/GWR/nucleonic is used; high viscosity (`> 100 cP`) degrades Turbine/Vortex/Orifice. |
| **G4** | **Operating & Design Envelope** | Min / Normal / Max flow, P, T + Design P/T (MAWP/MAWT) + Line size & schedule + required Turndown (Rangeability). | Verify both **minimum** and **maximum** conditions! Sizing only at Normal flow causes under-range dropout (DP/Vortex) or excessive $\Delta P$/erosion at Max. |
| **G5** | **Hydraulics, Installation & Straight Runs** | Upstream/downstream pipe geometry, pump suction vs. discharge (`NPSHa`), orientation, ambient T/humidity, vibration. | Pre-pump suction installation + viscous fluid = **cavitation redline** (`NPSHa` vs. meter $\Delta P$). Always check if meter can move to **pump discharge**; verify straight-run diameters ($D$) per ISO 5167 / manufacturer. |
| **G6** | **Accuracy, Repeatability & Traceability** | % of Rate vs. % of Full Scale (URL/Span), custody/fiscal standard (MPA SS 648, TR 148, EN 1434, SS 715), carbon-tax MRV uncertainty budget. | Custody transfer & carbon-tax MRV require **% of Rate** accuracy and documented calibration traceability (ISO/IEC 17025 / SAC-SINGLAS), not generic "% of span" catalog claims. |
| **G7** | **Hazardous Area, Safety & Statutory Compliance** | IECEx / ATEX Zone 0/1/2, Gas Group (IIA/IIB/IIC), Temp Class (T1–T6), SIL 2/3 (IEC 61511), API 2350 Overfill, NEA Radioactive License. | Never quote non-Ex instruments for Jurong Island / Zone 1–2; never mix BPCS and SIS (independent SIL 2 IHLA required under API 2350); nucleonic gauges require **NEA RSO licensing & disposal plan**. |
| **G8** | **Commercial Posture & Lifecycle Fit** | Target budget, End-User AVL (Approved Vendor List), EPC vs. package vendor, existing 15-year installed base, calibration/AMC lifecycle. | **Anti-Price-Out Rule:** When G2–G4 fluid data are unconfirmed, do **NOT** lock into an expensive default (e.g., Coriolis at 3–5× budget). Issue targeted clarifications and consult Outdoor Sales + past project archives first. |

---

## 2. Routing to Specialized Discipline Skills

Once Gate G1 identifies the primary discipline(s), immediately invoke the matching specialized textbook skill:

- **Flow, Custody Transfer & Thermal/BTU Metering** → `skills/ga-select-flow/SKILL.md`
- **Level, Tank Gauging, Pressure, True MVT (e.g., Rosemount 3051SMV) & Temperature** → `skills/ga-select-level-pressure-temp/SKILL.md`
- **Control Valves, Process Analytical, Ex/SIL Safety & Compliance** → `skills/ga-select-valves-analytical-safety/SKILL.md`
- **Commercial Routing, 7+10 Context Gate, Tier 2/3 Isolation & GM Escalation** → `skills/ga-rfq-governance/SKILL.md`

---

## 3. Cross-Departmental Usage (Sales · Service · Projects)

- **Sales / Estimation:** Use Gates G1–G8 to catch impossible physics before costing, avoid quoting uncompetitive over-spec hardware, and attach relevant strategic cross-sells (BTU/clamp-on audits, annual calibration AMCs, NEA RSO retainers, edge IIoT kits).
- **Field Service:** Use the discipline skills alongside OEM Operating Manuals in `data/datasheets/` to diagnose drift, cavitation, impulse-line plugging, RTD/TC open-loop errors, grounding/shielding noise (Magflow), and calibration-interval non-conformances.
- **Projects / Systems:** Use the discipline skills to verify Balance-of-System completeness (primary element + impulse/manifold/thermowell + control valve + flow computer + analyzer sample conditioning + Ex barriers + FAT/SAT certificates).
