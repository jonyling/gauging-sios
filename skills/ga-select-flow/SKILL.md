---
name: ga-select-flow
description: Textbook-grounded Flow Measurement & Thermal/BTU Metering Selection Skill based on Lipták Vol. 1 Ch. 2, ISA Industrial Flow Measurement (Spitzer/Hughes), and McMillan & Considine — covering Coriolis, Magflow, Oval Wheel PD, Ultrasonic, Vortex, DP, Thermal Mass, Pre-Pump NPSHa, and Singapore MPA/SS 715 rules.
version: 1.0.0
owner: Gauging & Automation SI-OS
---

# Flow & Thermal Energy (BTU) Instrument Selection Skill

*Primary Textbook Sources: Lipták Instrument Engineers' Handbook Vol. 1 (Ch. 2: Flow Measurement); ISA Measurement and Control Basics (Hughes) & Industrial Flow Measurement (Spitzer); McMillan & Considine Process/Industrial Instruments and Controls Handbook.*

---

## 1. Master Comparative Selection Matrix (Lipták Vol. 1 Synthesis)

| Flow Technology | Fluid Suitability | Conductivity / Viscosity Constraint | Typical Accuracy | Turndown | Pressure Drop ($\Delta P$) | Straight Run (Up / Down) | Relative Cost & Primary Pitfalls |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Coriolis Mass** | Clean liquids, high-viscosity, slurries, dense gases, custody transfer | Conductivity independent; handles very high viscosity (`> 1,000 cP` subject to $\Delta P$ limit) | ±0.10–0.20% of rate (liquid), ±0.35–0.5% (gas) | 20:1 – 100:1 | **Moderate to High** (check $\Delta P$ on viscous/suction lines!) | 0D / 0D | **Highest CapEx (3–5×)**; sensitive to entrained gas (>2–5% void) & pipe stress/vibration; large lines (>DN150) very expensive/heavy. |
| **Electromagnetic (Magflow)** | Conductive liquids, water, chilled water, wastewater, acids, slurries | **HARD FLOOR: $\sigma \ge 5\,\mu\text{S/cm}$** (20 $\mu$S/cm for demin); handles moderate viscosity | ±0.20–0.50% of rate | 30:1 – 100:1 | **Zero** (full-bore) | 5D / 2D | **Completely blind on hydrocarbons, dielectric coolants, oils, gases, steam.** Requires grounding rings on lined/plastic pipes and full pipe! |
| **Positive Displacement (Oval Wheel / Rotary)** | Clean viscous liquids, oils, fuels, non-conductive coolants, batching | Conductivity independent; **excels at high viscosity** (viscosity reduces internal slip!) | ±0.10–0.50% of rate | 10:1 – 30:1 | **Moderate** (verify $\Delta P$ vs. NPSHa!) | 0D / 0D | **Requires upstream strainer** (solids jam rotors); moving parts wear on low-lubricity fluids; gas slugs can overspeed & damage gears. |
| **Ultrasonic — Transit-Time (Inline / Clamp-On)** | Clean liquids (chilled water, oils, coolants, hydrocarbons) & clean gases | Conductivity independent; works best at low-to-medium viscosity ($Re$ transition affects profile factor) | ±0.5–1.0% (inline multi-path), ±1–2% (clamp-on) | 20:1 – 50:1 | **Zero** | 10–20D / 5D | Bubbles or >2–5% solids attenuate transit-time signal (use Doppler only for dirty slurries at ±2–5%). Ideal for non-intrusive **BTU/flow audits**. |
| **Vortex Shedding** | Saturated/superheated steam, clean gases, low-viscosity liquids | **Requires $Re > 20,000$** (loses linearity below $Re \approx 10,000$); low viscosity (`< 10–30 cP`) | ±0.75–1.0% of rate | 10:1 – 20:1 | Low to Moderate | 15–20D / 5D | **Fails at low flow / viscous fluids** (low-flow cutoff); sensitive to pipe vibration; requires external P+T or multivariable compensation for mass flow. |
| **Differential Pressure (Orifice, Venturi, Averaging Pitot, V-Cone)** | Steam, gases, high-T/high-P liquids, large pipes (>DN200) | $Re > 10,000$ (standard orifice); Quadrant-edge/V-Cone needed for viscous fluids | ±1.0–2.0% of rate (system) | **3:1 – 4:1** (square-root law!) | **High** (Orifice) / Low (Venturi, Pitot) | 10–30D / 5D (V-Cone: 3D/1D) | Narrow turndown unless dual-range DP or multivariable transmitter (`3051SMV`) used; impulse lines plug/freeze; square-root error amplifies at low flow. |
| **Thermal Mass** | Clean dry gases (compressed air, natural gas, biogas, flare, aeration) | Gas only; sensitive to **condensing moisture** & changing gas composition! | ±1.0–2.0% of rate | 50:1 – 100:1 | Very Low | 10–15D / 5D | Direct mass flow without P+T compensation; **unusable on wet/condensing gas** (droplets cause massive positive spikes) or liquids. |

---

## 2. Step-by-Step Sizing & Elimination Workflow

1. **Compute Reynolds Number ($Re$) First** (Lipták Vol. 1 & Spitzer):
   $$Re = \frac{\rho \cdot v \cdot D}{\mu} = \frac{354 \cdot Q_{m^3/h} \cdot \rho_{kg/m^3}}{D_{mm} \cdot \mu_{cP}}$$
   - **Laminar ($Re < 2,100$)** or **Transitional ($2,100 \le Re \le 4,000$):** Exclude Vortex, standard Turbine, and standard concentric Orifice! Shortlist **Oval Wheel PD** (e.g., Bopp & Reuther Flowal Plus / OI) or **Coriolis** (e.g., Siemens SITRANS FC).
   - **Turbulent ($Re > 10,000$):** Standard Magflow (if conductive), Ultrasonic, Vortex, DP, or Coriolis all enter consideration depending on fluid & budget.
2. **Conductivity Hard Gate:**
   - If fluid is hydrocarbon, dielectric coolant, glycol/silicone oil, deionized water (`< 5 µS/cm`), or gas/steam → **eliminate Magflow immediately**.
3. **Pre-Pump Suction / Cavitation Redline (Hydraulic Gate):**
   - Never size Coriolis or Oval Wheel PD on a **pump suction line** without verifying:
     $$P_{\text{suction}} - \Delta P_{\text{meter}} - \Delta P_{\text{strainer}} > P_{\text{vapor}} + \text{NPSH}_r + \text{Safety Margin}$$
   - **Mandatory Clarification:** Request suction pressure, vapor pressure ($P_v$), available `NPSHa`, and maximum allowable $\Delta P$; proactively propose relocating the meter to the **pump DISCHARGE side**.
4. **Anti-Price-Out Commercial Rule:**
   - When fluid properties (exact viscosity cP, density, conductivity, operating P/T, required accuracy) are **unconfirmed**, **NEVER bind the quote to a Coriolis Mass Flow meter by default**. Issue a technical clarification for the fluid MSDS & hydraulic sheet, and align with Outdoor Sales before offering tiered options (e.g., **Oval Wheel PD vs. Ultrasonic vs. Coriolis**).

---

## 3. Singapore Regulatory & Growth-Pillar Flow Rules

### A. Marine Bunkering & Green Fuels (MPA SS 648 vs. TR 148 Ammonia)
- **Conventional Marine Fuel Oil Bunkering:** MPA Singapore mandates **Coriolis Mass Flow Metering Systems (MFMS)** under **SS 648** (tamper-evident seals, zero-stability verification, mass flow computer).
- **Anhydrous Ammonia Bunkering (`TR 148`, Oct 2026):** Do **NOT** blindly assume Coriolis is the sole permitted technology! Depending on terminal custody architecture, flashing margins, and vapor-return loop design, evaluate **both Coriolis Mass Flow AND DP Metering with live density/temperature compensation**.
- **Variable Ammonia Supply Quality:** Trace water/oxygen changes shift density, vapor pressure (two-phase flashing risk), and **Stress-Corrosion Cracking (SCC)** metallurgy — escalate for engineering research & Principal confirmation before binding commitment.

### B. Data Centre Liquid Cooling & Chilled-Water BTU Audits (IMDA SS 715:2025 / EN 1434 / PUB)
- **Thermal Energy (BTU) Equation:** $\dot{Q}_{\text{BTU}} = \dot{m} \cdot c_p(T) \cdot (T_{\text{return}} - T_{\text{supply}}) = \rho(T) \cdot \dot{V} \cdot c_p(T) \cdot \Delta T$.
- **Critical Accuracy Driver:** In chilled-water & liquid-cooling loops with small $\Delta T$ (`3–6 °C`), a mere `0.1 °C` uncalibrated offset between supply and return RTDs injects **2–3% thermal error**! Always specify **matched 4-wire Class AA / 1/10 DIN Pt100 RTD pairs** paired with a verified BTU calculator (e.g., **Contrec 212 / 415**).
- **Standards-Change Skepticism:** If a client cites an industry standards update to BTU calculation methodology, **do NOT treat it as a simple firmware tweak** — verify impacts on enthalpy/specific-heat tables (especially glycol/dielectric coolants vs. pure water), RTD pair matching, uncertainty budgets, and Green Mark audit sign-off.
- **Cross-Sell Trigger:** Lead with a fixed-fee **Portable Clamp-On Ultrasonic Flow & Contrec BTU Verification Audit** (`MOAT-BTU-CLAMP`) to uncover drifted meters, then convert to retrofit packages + annual calibration AMCs.

### C. Carbon Tax MRV Metering Uncertainty (S$45 → S$50–80/tCO2e)
- For fuel-gas, boiler, and flare metering on taxable Singapore facilities (`>= 25,000 tCO2e/yr`), a `1–2%` calibration drift directly inflates statutory tax liability or fails third-party MRV audit.
- Specify traceable mass/compensated-volume metering (Coriolis, Multivariable DP, or calibrated Ultrasonic/Thermal Mass) with documented uncertainty budgets and annual verification retainers.
