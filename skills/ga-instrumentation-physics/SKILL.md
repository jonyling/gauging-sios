---
name: ga-instrumentation-physics
description: Deep Singapore Process Instrumentation & Metrology Domain Skill encoding specialized engineering rules that generic LLMs miss — anti-price-out fluid selection, true embedded-sensor MVT vs. standalone P+T, pre-pump NPSHa, MPA Singapore bunkering nuances (SS 648 vs. TR 148 ammonia), and healthy skepticism on standards updates.
version: 1.0.0
owner: Gauging & Automation SI-OS
---

# G&A Process Instrumentation Physics & Metrology Skill

Generic LLMs lack deep field instrumentation judgment and often make costly mistakes (quoting wrong measurement disciplines, recommending ultra-expensive Coriolis meters prematurely, or blindly assuming a standards update is just a firmware tweak). Apply these verified domain rules before finalizing any BOM or technical proposal.

## 1. Measurement Discipline Isolation (Never Mix Disciplines)
* Never quote a **Guided-Wave Radar Level Probe** (e.g., `SITRANS LG240/LG250/LG270`) on a Pressure + Temperature transmitter RFQ.
* Never quote a **Valve Positioner** (`SIPART PS2`), chart recorder, marketing flyer, or case study in a BTU audit or Tank Gauging BOM.
* Never quote a standalone **Panel Indicator** (`ProVu` / `ProtEX`) as a primary flowmeter or tank gauging system.

## 2. Unconfirmed Fluid Properties — Anti-Price-Out Rule (Day 4 Rule)
* **Physics Floor:** Low-conductivity fluids (`< 5 µS/cm`, synthetic/dielectric/glycol coolants) strictly exclude **Electromagnetic (Magflow)** meters; high viscosity warns against **Turbine/Vortex/Orifice**.
* **Commercial Trap (DO NOT Price Yourself Out!):** When process medium properties (exact cP, density, conductivity, operating P/T, required accuracy) are **unconfirmed**, **do NOT immediately lock into a binding Coriolis Mass Flow quote** — Coriolis can easily be 3–5× the budget and disqualify G&A on price!
* **Correct Engineering Action:** Issue a crisp Technical Clarification Request for the fluid MSDS & hydraulic profile first, and only present comparative options (e.g., Oval Wheel PD vs. Coriolis vs. Ultrasonic depending on confirmed medium) once Outdoor Sales confirms commercial posture and budget.

## 3. Pre-Pump Suction Installation (Hydraulic Cavitation Redline)
* Installing high-pressure-drop meters (Coriolis or Positive Displacement) upstream of a pumping station on a viscous liquid can starve pump `NPSHa` and trigger cavitation.
* Always request suction pressure, fluid vapor pressure, available `NPSHa`, and max allowable `ΔP` — and proactively ask whether the meter can relocate to the **pump DISCHARGE side**.

## 4. True Multi-Variable Transmitter (MVT) vs. Standalone P + T
* **What an MVT actually is:** A single-body **pressure transmitter with an embedded temperature sensor** (and optionally DP for compensated mass flow), such as the **Emerson Rosemount 3051SMV**.
* **Avoid False Equivalence:** A standard pressure transmitter (`SITRANS P320/P420`) measures process pressure (its internal sensor temperature is for compensation/diagnostics, NOT a true process-wetted MVT!).
* **Action:** Verify whether the requested principal (e.g., Siemens vs. Emerson Rosemount) actually offers a true embedded-sensor MVT; if only standalone P + T units are in stock, transparently offer **Option A (Standalone Pressure + Dedicated Temperature Transmitter)** vs. **Option B (Factory-Sourced True MVT such as Rosemount 3051SMV)**.

## 5. Singapore MPA Bunkering & Variable Ammonia Custody Transfer
* **Regulatory Distinction:** MPA Singapore mandates **Coriolis Mass Flow Meters (SS 648)** for conventional marine fuel oil bunkering — **do NOT blindly assume the exact same single-technology mandate applies to Anhydrous Ammonia bunkering (`TR 148`)**.
* Depending on vapor-return, flashing pressure, and terminal custody design, ammonia metering may involve **Coriolis Mass Flow OR Differential Pressure (DP) metering with live density/temperature compensation**.
* **Variable Supply Quality Risk:** Trace water/oxygen shifts in anhydrous ammonia alter density, vapor pressure (flashing), radar dielectric constant, and **Stress-Corrosion Cracking (SCC)** wetted-part metallurgy. Always flag for direct technical research, stakeholder verification, and Principal Engineering Confirmation before binding commitment.

## 6. Industry Standards Changes (BTU / Thermal Verification Audits)
* **Healthy Engineering Skepticism:** When a client mentions that an industry standards organization changed how BTU / thermal energy is calculated (e.g., SS 715 / ASHRAE / EN 1434), **do NOT assume it is merely a drop-in firmware formula swap** on a Contrec 212/415!
* **Action:** Pause and research the full regulatory & metrological context first — confirm whether the revision changes RTD sensor-pair matching, uncertainty budgets, calibration traceability intervals, flow-element placement, or Green Mark audit sign-off procedures before issuing a binding scope.
