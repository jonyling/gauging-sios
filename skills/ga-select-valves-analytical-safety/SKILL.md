---
name: ga-select-valves-analytical-safety
description: Textbook-grounded Control Valve Sizing, Process Analytical & Sample Conditioning, Hazardous Area (IECEx/ATEX), SIL 2/3 (IEC 61511), API 2350, and NEA Nucleonic Safety Skill based on Lipták Vol. 1 & 2, McMillan & Considine, Fisher Control Valve Handbook, and ISA standards.
version: 1.0.0
owner: Gauging & Automation SI-OS
---

# Control Valves, Process Analytical & Safety/Ex Compliance Skill

*Primary Textbook Sources: Lipták Instrument Engineers' Handbook Vol. 1 (Ch. 8: Analytical) & Vol. 2 (Ch. 6: Control Valves, Safety); McMillan & Considine Process/Industrial Instruments and Controls Handbook; Emerson Fisher Control Valve Handbook (5th Ed.) & IEC 60534 / IEC 61511 / IEC 60079.*

---

## PART A — CONTROL VALVE & ACTUATOR SELECTION (Lipták Vol. 2 · Fisher Handbook · IEC 60534)

### 1. Valve Body Selection Matrix
| Valve Type | Best Application | Rangeability | Pressure Recovery ($F_L$) | Limitations |
| :--- | :--- | :--- | :--- | :--- |
| **Globe Valve (Cage / Contoured Plug)** | Precision throttling, high $\Delta P$, cavitation/noise trim, clean liquids/steam/gas | 30:1 – 50:1 | **High ($F_L \approx 0.85–0.95$)** — resists cavitation! | Higher cost & weight above DN150; lower $C_v$ per pipe size. |
| **Segmented Ball / Eccentric Rotary Plug** | High capacity throttling, slurries, viscous coolants/fibers, tight shutoff | 50:1 – 100:1 | Medium ($F_L \approx 0.65–0.80$) | Lower cavitation resistance than multi-stage globe trim. |
| **High-Performance Butterfly** | Large lines (`>= DN150`), low $\Delta P$ chilled water / cooling water / air | 20:1 – 30:1 | **Low ($F_L \approx 0.55–0.65$)** — cavitates easily! | Poor control below 15° or above 65° opening; avoid on high $\Delta P$ throttling. |

### 2. Mandatory IEC 60534 Sizing & Trim Checks
1. **Flow Coefficient ($C_v$):** Size at **Min, Normal, and Max** flow — target **20%–80% valve travel** (never throttle continuously below 10–15% open → seat wire-drawing!).
   - Liquid non-choked basic check: $C_v = Q_{\text{gpm}} \sqrt{\frac{G_f}{\Delta P_{\text{psi}}}}$ (correct for viscosity factor $F_R$ when viscous coolant $Re_v < 10,000$!).
2. **Cavitation & Flashing Check ($F_L$):**
   - If downstream pressure $P_2 \le P_v$ → **Flashing** (two-phase erosion — requires hardened trim/angle body; anti-cavitation trim cannot stop flashing!).
   - If vena contracta pressure $P_{vc} < P_v < P_2$ ($\Delta P \ge F_L^2 (P_1 - F_F P_v)$) → **Choked Cavitation** (destructive bubble collapse — specify multi-stage anti-cavitation trim or increase backpressure!).
3. **Inherent Flow Characteristic:**
   - **Equal Percentage:** Standard choice for most process loops where system $\Delta P$ drops as flow increases (pumped chilled-water & chemical loops) to yield a near-linear installed characteristic.
   - **Linear:** Used where $\Delta P$ across the valve stays nearly constant (e.g., level control with constant head).
4. **Actuator, Fail-Safe & Smart Positioner:**
   - Always confirm **Fail-Safe Action** (`Fail-Close / FC`, `Fail-Open / FO`, or `Fail-Last / FL`) per P&ID / HAZOP!
   - Pair pneumatic spring-return actuators with a **smart digital valve positioner** (e.g., **Siemens SIPART PS2** or **Fisher DVC6200**) with HART diagnostics, partial-stroke testing (for ESD/SIL), and verified instrument-air supply (`4–6 barg` clean dry air).

---

## PART B — PROCESS ANALYTICAL & SAMPLE CONDITIONING (Lipták Vol. 1 Ch. 8)

> **Golden Textbook Rule of Process Analyzers (Lipták):** *Over 75% of field analytical failures are caused by poor Sample Conditioning Systems (SCS), NOT the analyzer sensor itself!*

### 1. Core Liquid Analytical Selection Matrix (DC Coolants, Water, Petrochem)
| Parameter | Typical Sensor | Key Engineering & Maintenance Realities |
| :--- | :--- | :--- |
| **pH / ORP** | Glass combination electrode (double-junction / PTFE reference for dirty media) | High-impedance signal — keep cable short or use digital **Memosens / smart pre-amp**; temperature compensation mandatory; clean/calibrate every 1–3 months (**AMC cross-sell!**). |
| **Electrical Conductivity ($\sigma$)** | **Contacting** (2/4-electrode: ultra-pure & low-$\sigma$ coolants `< 1,000 µS/cm`) vs. **Toroidal / Inductive** (fouling, acids, high-$\sigma$ cooling towers) | Essential for **Data Centre coolant health monitoring** (inhibitor depletion & dielectric breakdown!) and boiler blowdown. |
| **Dissolved Oxygen / Turbidity / Oil-in-Water** | Optical luminescence (DO), Nephelometric 90° (Turbidity), UV Fluorescence / Microwave (**Leakwise** Oil-on-Water) | Optical sensors avoid membrane/electrolyte drift; oil-on-water floating probes (`MOAT-JI-SIL2`) detect hydrocarbon sheen on separators & cooling sumps. |
| **Coolant Chemical Analysis (AI Data Centres)** | Inline pH + Conductivity + Glycol Concentration (Refractometer/Coriolis Density) + Corrosion/Inhibitor + Grab-Sample Cooler | Always verify **Sample Conditioning**: filtration (`5–20 µm`), pressure reduction, constant flow rotameter, sample cooling (`< 45–50 °C`), and zero/span calibration ports! |

---

## PART C — HAZARDOUS AREA (Ex), FUNCTIONAL SAFETY (SIL) & STATUTORY COMPLIANCE

### 1. Hazardous Area Classification (IEC 60079 — IECEx / ATEX)
- **Zones (Gas):** **Zone 0** (continuous — requires `Ex ia` Ga only), **Zone 1** (likely in normal operation — `Ex d`, `Ex ia/ib`, `Ex e`, `Ex p` Gb), **Zone 2** (abnormal/rare — `Ex nA/ec`, `Ex ic`, or Zone 1 certified Gc).
- **Gas Groups & Temp Class:** Verify **IIC** for Hydrogen ($H_2$) & Acetylene (critical on Jurong Island green-fuel plants!), **IIB** for Ethylene, **IIA** for Propane/Ammonia; verify **T-Class** (`T1` 450 °C down to `T6` 85 °C) sits strictly below fluid auto-ignition temperature!
- **Wiring & Service Rule:** Never open an **Ex d (Flameproof)** cover energized in a hazardous area without a hot-work/gas-free permit; **Ex ia (Intrinsically Safe)** allows live maintenance with matched certified IS barriers/isolators (verify entity parameters: $U_i \ge U_o, I_i \ge I_o, P_i \ge P_o, C_i + C_{\text{cable}} \le C_o, L_i + L_{\text{cable}} \le L_o$).

### 2. Functional Safety (IEC 61511 — SIL 2 / SIL 3) & API 2350 Tank Overfill
- **True SIL Loop = Sensor + Logic Solver + Final Element:** A "SIL 2 certified transmitter" alone does NOT make a SIL 2 Safety Instrumented Function (SIF)! Verify PFDavg across the entire loop, architectural constraints (`1oo1`, `1oo2`, `2oo3`), proof-test interval, and failure-mode direction (`NAMUR NE 43` upscale `>21 mA` / downscale `<3.6 mA`).
- **API 2350 Overfill Protection (`MOAT-JI-SIL2`):** Category 3 tanks require an **Automated Overfill Prevention System (AOPS)** with an **Independent High-High Level Alarm (IHLA)** physically separate in sensor, wiring, and power from the primary ATG (Automatic Tank Gauge).

### 3. NEA Radioactive / Nucleonic Compliance (`MOAT-NEA-RAD`)
- Any gamma-ray level or density gauge (**Berthold**, Ohmart/VEGA, Endress+Hauser Gammapilot) in Singapore falls under **NEA Radiation Protection and Nuclear Science Group (RPNSG)** licensing.
- Mandatory checklist across Sales, Service, and Projects:
  1. Valid NEA Import / Possession / Use license & named **Radiation Safety Officer (RSO)**;
  2. Source wipe/leak test certificate & dose-rate survey at commissioning;
  3. Lockable shutter verification & radiation warning signage;
  4. **End-of-life source repatriation / disposal clause** (quote as a recurring **Nucleonic Lifecycle & Decommissioning Retainer**!).
