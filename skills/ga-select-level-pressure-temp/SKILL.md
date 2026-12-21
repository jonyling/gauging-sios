---
name: ga-select-level-pressure-temp
description: Textbook-grounded Level, Tank Gauging, Pressure, True Multi-Variable Transmitter (MVT), and Temperature Selection Skill based on Lipták Vol. 1 (Ch. 3, 4, 5), McMillan & Considine, and ISA Measurement and Control Basics / Kuphaldt.
version: 1.0.0
owner: Gauging & Automation SI-OS
---

# Level, Tank Gauging, Pressure (incl. MVT) & Temperature Selection Skill

*Primary Textbook Sources: Lipták Instrument Engineers' Handbook Vol. 1 (Ch. 3: Level, Ch. 4: Temperature, Ch. 5: Pressure); McMillan & Considine Process/Industrial Instruments and Controls Handbook; ISA Measurement and Control Basics (Hughes) & Kuphaldt Lessons in Industrial Instrumentation.*

---

## PART A — LEVEL & TANK GAUGING SELECTION (Lipták Vol. 1 Ch. 3)

### 1. Continuous Level & Inventory Matrix
| Technology | Operating Principle | Best Applications | Key Limits & Failure Modes |
| :--- | :--- | :--- | :--- |
| **Non-Contact FMCW Radar (26 / 80 GHz)** | High-frequency microwave reflection off surface | Storage tanks, custody tank gauging (**Rosemount 5900S**), corrosive/toxic chemicals, agitated vessels | Low dielectric ($\varepsilon_r < 1.8$ hydrocarbons) needs stilling well / parabolic antenna or 80 GHz narrow beam; heavy conductive foam absorbs signal. |
| **Guided-Wave Radar (GWR)** | TDR pulse traveling along probe/cable | Narrow bridles/chambers, interface (oil/water), low $\varepsilon_r$ liquids (`>= 1.4`), steam drums | **Wetted probe** — sticky/viscous buildup bridges coaxial probes (use single rod/cable); heavy agitators bend probes; **NEVER quote for Pressure/Temp RFQs!** |
| **Radiometric / Nucleonic (Gamma)** | Cs-137 / Co-60 attenuation through vessel wall (non-intrusive) | Extreme P/T, lethal/toxic reactors, heavy slurries, coke drums, MRT tunnel slurry density (**Berthold LB 480 / LB 470**) | Requires **NEA Radioactive License & RSO governance (`MOAT-NEA-RAD`)** for import, installation, leak tests, and end-of-life source disposal/repatriation! |
| **Hydrostatic / DP Level** | $P = \rho \cdot g \cdot h$ (open tank: gauge; pressurized vessel: DP with wet/dry leg or remote seals) | Simple water/chemical tanks, pressurized drums (with remote diaphragm seals) | **Density ($\rho$) variations directly create level error!** Ambient temperature shifts drift oil-filled capillary remote seals; wet-leg evaporation drifts zero. |
| **Ultrasonic (Non-Contact)** | Acoustic pulse time-of-flight in air | Open sumps, water/wastewater tanks, non-pressurized atmospheric basins | **Fails in vacuum, high pressure, heavy vapor/steam, foam, or changing headspace gas composition** (speed of sound varies with T and gas MW!). |
| **Point Level Switches (Tuning Fork / Capacitive / Magnetic Float / Oil-on-Water)** | Local discrete alarm/trip | High-High overfill trip (**SIL 2 IHLA**), pump dry-run protection, separator oil-on-water (**Leakwise / Labkotec idOil**) | Tuning fork resists foam/density shifts; float switches jam in sticky/dirty fluids. Under **API 2350**, SIL 2 IHLA must be physically **independent** of the primary tank gauge! |

### 2. Brownfield Tank Farm & Terminal Expansions (Installed-Base Rule)
- On legacy Singapore terminals (e.g., Jurong Island / Banyan / Universal Terminal), **check 15-year past project archives FIRST** before proposing a brand switch:
  - What tank radar protocol / fieldbus is installed (e.g., Rosemount **TankRadar Rex / 5900S + 2410 Tank Hub + TankMaster** via TRL/2, Modbus, Foundation Fieldbus)?
  - Has terminal ownership or End-User AVL changed? Mixing incompatible tank-gauging protocols into an existing TankMaster / SCADA host creates hidden integration and commissioning risk.

---

## PART B — PRESSURE & TRUE MULTI-VARIABLE TRANSMITTER (MVT) SELECTION (Lipták Vol. 1 Ch. 5)

### 1. Pressure Transmitter Selection Rules
- **Gauge vs. Absolute vs. Differential:**
  - Use **Absolute** when measuring near/below atmospheric pressure (vacuum towers, low-pressure vapor lines) so barometric pressure swings (`±30 mbar`) do not corrupt the reading.
  - Use **Gauge** for standard process pressures (`> 1–2 barg`); **Differential Pressure (DP)** for orifice/Venturi flow, closed-tank hydrostatic level, and filter/strainer $\Delta P$.
- **Range & Turndown Discipline (Lipták / ISA):**
  - Select Upper Range Limit (**URL**) so normal operating pressure sits between **40% and 75% of span** and turndown (`URL / Calibrated Span`) stays `<= 10:1` (high turndowns degrade reference accuracy and temperature stability!).
- **Process Isolation & Wetted Metallurgy:**
  - **Steam (`> 100 °C`):** Always specify siphon / impulse cooling loop so transmitter diaphragm stays below `85–120 °C`.
  - **Corrosive, viscous, crystallizing, or hygienic fluids:** Specify **flush diaphragm seals** (Hastelloy C-276, Monel 400, Tantalum, or PTFE-coated) with matched fill fluid (Silicone DC200, Syltherm, Neobee food-grade, Halocarbon for O₂/Cl₂!).
  - **Hydrogen permeation (`H₂` / sour gas):** Specify **gold-plated diaphragms** to prevent hydrogen diffusion and zero drift.
  - **Oxygen service:** Mandatory **oil-free / degreased cleaning** and inert halocarbon/fluorolube fill fluid (explosive reaction with silicone oil!).

### 2. True Multi-Variable Transmitter (MVT) vs. Standalone P + T (Critical Domain Rule)
- **Textbook Definition:** A true **Multi-Variable Transmitter (MVT)** measures **multiple process variables inside one integrated transmitter body** — typically **Differential Pressure (DP) + Static Pressure (P) + Process Temperature (T via direct-wired RTD input)** with onboard dynamic mass/energy flow compensation (classic benchmark: **Emerson Rosemount 3051SMV**; also ABB 266MV / Honeywell SMV800 / Yokogawa EJX910A).
- **Avoid False Equivalence:** A standard smart pressure transmitter (e.g., **Siemens SITRANS P320/P420**) has an internal capsule temperature sensor strictly for *internal thermal compensation & diagnostics* — **it is NOT a process-wetted MVT!**
- **Standard G&A Action on MVT RFQs:**
  1. Confirm whether the client needs **DP + Static P + RTD Mass-Flow MVT** (e.g., steam/gas orifice compensation) or simply **Pressure + Temperature monitoring at one tap**.
  2. Verify whether the requested principal manufactures a true MVT.
  3. Present transparent engineering options: **Option A — Factory-Sourced True MVT (e.g., Rosemount 3051SMV)** vs. **Option B — Standalone Pressure Transmitter (`SITRANS P320/P420`) + Dedicated Temperature Transmitter (`SITRANS TH320/TH420`)** with clear cost, lead-time, and tap-count trade-offs.

---

## PART C — TEMPERATURE MEASUREMENT SELECTION (Lipták Vol. 1 Ch. 4)

### 1. RTD vs. Thermocouple Decision Matrix
| Criterion | RTD (Pt100 / Pt1000, IEC 60751) | Thermocouple (Type K, J, N, E, T, S/R/B) |
| :--- | :--- | :--- |
| **Practical Range** | `-200 °C` to `+600 °C` (best stability `< 450 °C`) | `-200 °C` to `+1,700 °C` (Type K up to ~`1,100 °C`; Type N better drift resistance) |
| **Accuracy & Repeatability** | **Superior:** Class A (`±0.15 + 0.002|T| °C`), Class AA / 1/10 DIN for BTU pairs | Moderate (`±1.5 °C` or `±0.4%` Class 1) |
| **Wiring Rule (Kuphaldt / ISA)** | **Always specify 3-wire or 4-wire** (4-wire mandatory for BTU $\Delta T$ pairs to cancel lead-wire resistance!) | Requires matching **extension-grade TC cable** all the way to cold-junction compensation (CJC) at transmitter/marshalling. |
| **Vibration & Response** | Wire-wound fragile under high vibration (use thin-film/mineral-insulated) | Rugged, faster thermal response, self-powered (mV). |
| **Best Fit** | Chilled water / DC liquid cooling BTU pairs, custody transfer temperature, chemical reactors (`< 450 °C`) | Fired heaters, furnaces, exhaust gas, high-T steam (`> 500 °C`), high-vibration compressors. |

### 2. Thermowell & Installation Engineering (ASME PTC 19.3 TW)
- Never insert a bare sensor into pressurized process piping — specify a **bar-stock drilled thermowell** (flanged or welded; avoid threaded thermowells on toxic/high-P Jurong Island lines!).
- **Wake Frequency Calculation (ASME PTC 19.3 TW):** Mandatory on high-velocity gas/steam lines or long insertion lengths (`> 150–200 mm`) to prevent vortex-induced fatigue snap-off!
- **Immersion Depth Rule:** Minimum immersion `>= 10×` sheath diameter (or into the center third of pipe) to eliminate stem conduction errors; for small pipes (`< DN50`), mount in an **elbow facing upstream** or expanded spool piece.
- **Head-Mounted 4–20 mA / HART Transmitter:** Preferred over long raw mV/RTD home-run cables to eliminate EMI noise, lead resistance drift, and expensive TC extension cable runs.
