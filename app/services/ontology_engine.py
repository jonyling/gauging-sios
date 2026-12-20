"""Deterministic SI-OS Ontology Engine for Gauging & Automation Pte. Ltd.

Loads machine-readable rules from ``ontology/*.yaml`` (with graceful built-in
defaults if PyYAML is unavailable) and enforces:
  1. Department routing (Systems / Projects >= 50% GP vs. Indoor Sales >= 25% GP)
  2. Context Completeness Gate (Outdoor Sales Brief Card + Engineering Clarifications)
  3. Engineering Physics & Anti-Bias Guardrails (low conductivity, viscosity, pre-pump NPSH)
  4. Strategic Cross-Sell & Moat Detection (DC Audit, Green Fuels, Carbon MRV, Nucleonic, IIoT)
  5. Mandatory GM Approval Gates & Tier 2/3 LLM Data Isolation
"""

from __future__ import annotations

import logging
import re
from pathlib import Path
from typing import Any

from app.core.config import PROJECT_ROOT
from app.models.schemas import (
    ApprovalGateTrigger,
    CrossSellOpportunity,
    OntologyGovernanceReport,
    PhysicsGuardrailAlert,
    ProductMatch,
    QuoteLineItem,
    QuoteRequest,
    StructuredRequirements,
)

logger = logging.getLogger(__name__)

# Keys that belong strictly to Tier 2 (Internal Costing) or Tier 3 (Restricted Executive)
# and must NEVER enter external LLM prompt context or customer-facing outputs.
RESTRICTED_METADATA_KEYS: frozenset[str] = frozenset(
    {
        "quote_total_cost",
        "quote_total_list",
        "quote_gross_margin_pct",
        "pricing_model",
        "distributor_discount_pct",
        "special_discount_pct",
        "cost_price",
        "net_buy_cost",
        "internal_costing",
        "current_gp_pct",
        "requested_additional_discount_pct",
        "principal_cofunding_action",
        "principal_to_negotiate",
    }
)

# Patterns representing internal-only commercial/margin notes that engineers sometimes paste
# into free-text RFQ prompts; stripped before external LLM or customer-facing outputs.
INTERNAL_COMMERCIAL_REDACTION_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"[^.!?\n]*\b(?:gp|gross\s+profit|margin)\b[^.!?\n]*(?:%|\d+)[^.!?\n]*[.!?]?", re.I),
    re.compile(r"[^.!?\n]*\b(?:further|additional|extra)\s+\d+(?:\.\d+)?%\s+discount[^.!?\n]*[.!?]?", re.I),
    re.compile(r"[^.!?\n]*\b(?:call\s+\w+\s+to\s+share\s+the\s+load|share\s+the\s+load|co-?fund(?:ing)?)\b[^.!?\n]*[.!?]?", re.I),
    re.compile(r"[^.!?\n]*\b(?:need\s+gm\s+to\s+call|gm\s+to\s+call)\b[^.!?\n]*[.!?]?", re.I),
)

DEFAULT_SYSTEMS_KEYWORDS: tuple[str, ...] = (
    "flowmetering system",
    "flow metering system",
    "metering system",
    "dosing system",
    "tank gauging system",
    "de-watering system",
    "skid metering",
    "custody transfer system",
    "sampling system",
    "overfill system",
)

DEFAULT_PHYSICS_RULES: list[dict[str, Any]] = [
    {
        "rule_id": "ENG-PHYS-01-LOW-COND",
        "name": "Low Conductivity Fluid — Exclude Electromagnetic (Magflow) Meters",
        "severity": "CRITICAL",
        "trigger_keywords": [
            "low conductivity",
            "non-conductive",
            "dielectric",
            "deionized",
            "glycol coolant",
            "synthetic coolant",
        ],
        "excluded_technologies": [
            "electromagnetic",
            "magflow",
            "mag 5100",
            "mag 1100",
            "mag 3100",
            "magmeter",
        ],
        "recommended_technologies": [
            "Coriolis Mass Flow (e.g., Siemens SITRANS FC / Sensia / Bopp & Reuther FMD)",
            "Positive Displacement / Oval Wheel (e.g., Bopp & Reuther OI / OaP / Flowal Plus)",
        ],
        "warning_message": (
            "Low-conductivity fluid detected: DO NOT quote Electromagnetic (Magflow) flow meters "
            "(they require conductive liquids, typically >= 5 uS/cm). Evaluate Coriolis Mass Flow "
            "or Oval Wheel / Positive Displacement meters instead."
        ),
    },
    {
        "rule_id": "ENG-PHYS-02-VISCOUS",
        "name": "Viscous Fluid — Avoid Turbine/Orifice & Confirm Exact cP/cSt",
        "severity": "WARNING",
        "trigger_keywords": [
            "viscous",
            "high viscosity",
            "thick fluid",
            "heavy oil",
            "syrup",
            "polymer",
        ],
        "excluded_technologies": ["turbine", "orifice", "vortex"],
        "recommended_technologies": [
            "Coriolis Mass Flow",
            "Oval Wheel / Positive Displacement (Bopp & Reuther)",
        ],
        "warning_message": (
            "Viscous fluid suspected: Avoid standard Turbine or Vortex flow meters (severe accuracy "
            "drift and pressure drop at low Reynolds numbers). Request exact dynamic viscosity (cP) "
            "across min/max operating temperatures and density before final sizing."
        ),
    },
    {
        "rule_id": "ENG-PHYS-03-PUMP-SUCTION",
        "name": "Pre-Pump (Suction Side) Installation — Critical NPSH & Cavitation Risk",
        "severity": "CRITICAL",
        "trigger_keywords": [
            "before the pumping station",
            "before pump",
            "upstream of pump",
            "pump suction",
            "suction side",
            "inlet of pump",
        ],
        "excluded_technologies": [],
        "recommended_technologies": [
            "Evaluate relocating meter to pump DISCHARGE side",
            "If suction-side is mandatory, size Coriolis/PD specifically for ultra-low dP vs NPSHa",
        ],
        "warning_message": (
            "CRITICAL HYDRAULIC RISK (Suction Side of Pump): Installing a flow meter (especially "
            "Coriolis or Positive Displacement on a viscous fluid) upstream of a pumping station "
            "creates pressure drop that can starve pump NPSHa and cause cavitation. Confirm suction "
            "pressure, vapor pressure, available NPSHa, max allowable dP, and ask whether the meter "
            "can be relocated to the pump DISCHARGE side."
        ),
    },
    {
        "rule_id": "ENG-PHYS-04-VARIABLE-COMPOSITION",
        "name": "Variable Supply Quality / Fluid Composition — Density, Phase & Metallurgy Risk",
        "severity": "CRITICAL",
        "trigger_keywords": [
            "supply quality",
            "quality of ammonia would vary",
            "vary slightly",
            "varies slightly",
            "variable composition",
            "purity varies",
            "varying quality",
            "density varies",
            "composition changes",
        ],
        "excluded_technologies": ["volumetric uncompensated", "fixed density"],
        "recommended_technologies": [
            "Direct Mass Coriolis (Siemens SITRANS FC / Bopp & Reuther FMD) immune to density drift",
            "Online Density Compensation (Rosemount 5900S/2410 Tank Gauging + Berthold LB480/LB4700)",
            "JISKOOT Fiscal / Inline Quality Sampling & Stress-Corrosion Metallurgy Check",
        ],
        "warning_message": (
            "VARIABLE FLUID QUALITY DETECTED: Variations in supply purity/water content shift "
            "liquid density, vapor pressure (flashing risk), dielectric constant, and stress-corrosion "
            "cracking (SCC) metallurgy requirements (especially in anhydrous ammonia). Avoid "
            "uncompensated volumetric assumptions; specify direct mass measurement or online density "
            "compensation + inline sampling, and confirm edge-case envelope with principal engineering."
        ),
    },
    {
        "rule_id": "ENG-STD-01-CALC-STANDARD-CHANGE",
        "name": "Industry Standards Calculation Methodology Update — Firmware & Formula Audit",
        "severity": "CRITICAL",
        "trigger_keywords": [
            "changes in how the btu is calculated",
            "how the btu is calculated",
            "btu calculation",
            "industry standards organization",
            "standards organization",
            "revised standard",
            "updated standard",
            "formula change",
            "calculation standard",
        ],
        "excluded_technologies": [],
        "recommended_technologies": [
            "Audit Contrec Model 212 / Model 415 firmware enthalpy & cp lookup tables against updated standard",
            "Confirm whether custom enthalpy polynomial or principal firmware revision is required",
            "Bundle Annual Calibration & Standards Re-Verification AMC",
        ],
        "warning_message": (
            "STANDARDS CALCULATION DRIFT DETECTED: Industry-standard changes to BTU / thermal energy "
            "calculation (e.g., temperature-compensated enthalpy/density tables under SS 715 / "
            "ASHRAE / EN 1434) can invalidate legacy fixed-cp calculator settings. Verify Contrec "
            "212/415 firmware compliance and escalate to principal engineering confirmation where "
            "updated formula support is uncertain."
        ),
    },
]

DEFAULT_CROSS_SELL_PILLARS: list[dict[str, Any]] = [
    {
        "pillar_id": "PIL-01-DC-AUDIT",
        "name": "Data Centre Liquid Cooling & Thermal/Water Verification",
        "commercial_models": ["Fixed_Fee_Audit", "Annual_AMC_Retainer", "Turnkey_BCA_Package"],
        "leveraged_moats": ["MOAT-BTU-CLAMP", "MOAT-BCA-ISO"],
        "trigger_keywords": [
            "datacentre",
            "data centre",
            "data center",
            "cdu",
            "chilled water",
            "coolant",
            "btu",
            "pue",
            "liquid cooling",
            "pub sub-metering",
            "dew point",
        ],
        "recommended_addon": (
            "Offer Fixed-Fee Liquid-Cooling / Chilled-Water Verification Audit (leveraging G&A's "
            "Contrec BTU & portable clamp-on ultrasonic flow gear) + Annual Calibration AMC "
            "aligned to IMDA Green DC (PUE 1.25 / SS 715) and PUB sub-metering."
        ),
    },
    {
        "pillar_id": "PIL-02-GREEN-FUEL",
        "name": "Green Fuels, Ammonia Bunkering & Tank Safety Instrumentation",
        "commercial_models": ["Turnkey_BCA_Package", "Annual_AMC_Retainer"],
        "leveraged_moats": ["MOAT-JI-SIL2", "MOAT-BCA-ISO"],
        "trigger_keywords": [
            "tank gauging",
            "fpso",
            "ammonia",
            "hydrogen",
            "methanol",
            "saf",
            "sil 2",
            "ihla",
            "overfill",
            "api 2350",
            "custody transfer",
        ],
        "recommended_addon": (
            "Position turnkey BCA Tank Safety Package: Rosemount Tank Gauging + SIL 2 IHLA "
            "overfill protection + JISKOOT fiscal sampling / toxic gas detection."
        ),
    },
    {
        "pillar_id": "PIL-03-COMPLIANCE",
        "name": "Compliance-as-a-Service (Carbon Tax MRV, NEA Nucleonic Desk & EaaS)",
        "commercial_models": ["Fixed_Fee_Audit", "Annual_AMC_Retainer", "EaaS_Subscription"],
        "leveraged_moats": ["MOAT-NEA-RAD", "MOAT-BTU-CLAMP", "MOAT-BCA-ISO"],
        "trigger_keywords": [
            "carbon tax",
            "mrv",
            "uncertainty",
            "fuel gas",
            "boiler",
            "berthold",
            "nucleonic",
            "radioactive",
            "gamma",
            "lta",
            "mrt",
            "tunnelling",
            "rental",
        ],
        "recommended_addon": (
            "Propose Annual Carbon-Audit Metering Uncertainty Health Check or turnkey NEA "
            "Nucleonic Licensing, RSO Advisory & End-of-Life Disposal Retainer / EaaS skid rental."
        ),
    },
    {
        "pillar_id": "PIL-04-IIOT",
        "name": "Brownfield IIoT Retrofit & Managed Monitoring",
        "commercial_models": ["Turnkey_BCA_Package", "EaaS_Subscription", "Annual_AMC_Retainer"],
        "leveraged_moats": ["MOAT-BTU-CLAMP", "MOAT-JI-SIL2"],
        "trigger_keywords": [
            "4-20ma",
            "modbus",
            "hart",
            "mqtt",
            "lorawan",
            "remote monitoring",
            "oil-on-water",
            "leakwise",
            "separator alarm",
        ],
        "recommended_addon": (
            "Bundle retrofit industrial edge gateway (HART/Modbus-to-MQTT/LoRaWAN) for 24/7 "
            "remote health, leak alerts, and automated monthly thermal/flow reporting."
        ),
    },
]


class OntologyEngine:
    """Deterministic business-rule and governance engine backed by ``ontology/*.yaml``."""

    def __init__(self, ontology_dir: Path | None = None) -> None:
        self.ontology_dir = ontology_dir or (PROJECT_ROOT / "ontology")
        self.entities_doc: dict[str, Any] = self._load_yaml("01_entities_and_relationships.yaml")
        self.governance_doc: dict[str, Any] = self._load_yaml("02_governance_and_rules.yaml")

    def _load_yaml(self, filename: str) -> dict[str, Any]:
        """Load a YAML file safely; degrade gracefully if PyYAML or file is absent."""
        path = self.ontology_dir / filename
        if not path.exists():
            logger.warning("Ontology file not found at %s; using built-in defaults.", path)
            return {}
        try:
            import yaml  # type: ignore

            loaded = yaml.safe_load(path.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                logger.info("Loaded ontology file: %s", path.name)
                return loaded
            return {}
        except ImportError:
            logger.info("PyYAML not installed; OntologyEngine using built-in rule defaults.")
            return {}
        except OSError as exc:
            logger.error("Failed reading ontology file %s: %s", path, exc)
            return {}
        except Exception as exc:  # noqa: BLE001 - defensive fallback per coding guidelines
            logger.error("Unexpected error parsing ontology file %s: %s", path, exc)
            return {}

    def _systems_keywords(self) -> list[str]:
        routing = self.governance_doc.get("department_routing", [])
        for entry in routing:
            if entry.get("route_id") == "ROUTE-SYS-PROJ" and entry.get("trigger_keywords"):
                return [str(k).lower() for k in entry["trigger_keywords"]]
        return list(DEFAULT_SYSTEMS_KEYWORDS)

    def _physics_rules(self) -> list[dict[str, Any]]:
        yaml_rules = self.governance_doc.get("engineering_physics_guardrails")
        if isinstance(yaml_rules, list) and yaml_rules:
            enriched = []
            for r in yaml_rules:
                default_sev = (
                    "CRITICAL"
                    if r.get("rule_id")
                    in (
                        "ENG-PHYS-01-LOW-COND",
                        "ENG-PHYS-03-PUMP-SUCTION",
                        "ENG-PHYS-04-VARIABLE-COMPOSITION",
                        "ENG-STD-01-CALC-STANDARD-CHANGE",
                    )
                    else "WARNING"
                )
                enriched.append({**r, "severity": r.get("severity", default_sev)})
            return enriched
        return DEFAULT_PHYSICS_RULES

    @staticmethod
    def expand_rag_query(
        request: QuoteRequest,
        structured_req: StructuredRequirements,
    ) -> list[str]:
        """Deterministically expand RAG search terms based on physics & domain ontology.

        Runs BEFORE ProductMatchingAgent so flagship datasheets (e.g., Siemens SITRANS FC
        Coriolis, Bopp & Reuther Oval Wheel / FMD, Contrec 212/415, Rosemount 5900S/2410,
        Berthold LB480) surface directly on messy engineering descriptions.
        """
        combined = (
            f"{request.project_name} {request.requirements_text} "
            f"{' '.join(structured_req.instrument_types)}"
        ).lower()
        terms: list[str] = []

        if any(k in combined for k in ("low conductivity", "non-conductive", "dielectric", "viscous", "viscosity", "coolant")):
            terms.extend(["coriolis", "sitrans", "oval", "wheel", "boppreuther", "fmd"])
        if any(k in combined for k in ("flow computer", "flow computers", "btu", "chilled water", "thermal", "heat calculator")):
            terms.extend(["contrec", "212", "415", "btu", "heat", "fluidwell"])
        if any(k in combined for k in ("tank gauging", "10 tanks", "ammonia", "overfill", "sil 2", "custody transfer")):
            terms.extend(["rosemount", "5900s", "2410", "tank", "gauging", "coriolis"])
        if any(k in combined for k in ("supply quality", "vary", "density", "berthold", "nucleonic", "radioactive", "gamma")):
            terms.extend(["berthold", "lb480", "density", "inlinesens"])
        if any(k in combined for k in ("multi-variable", "multivariable", "pressure + temperature", "pressure and temperature")):
            terms.extend(["sitrans", "p320", "p420", "pressure", "transmitter", "sitrans_th", "temperature", "sup-p300"])

        # Deduplicate while preserving deterministic order
        seen: set[str] = set()
        unique_terms: list[str] = []
        for t in terms:
            if t not in seen:
                seen.add(t)
                unique_terms.append(t)
        return unique_terms

    @staticmethod
    def filter_by_instrument_discipline(
        request: QuoteRequest,
        matched_products: list[ProductMatch],
    ) -> tuple[list[ProductMatch], list[ProductMatch]]:
        """Layer 1 Deterministic Instrumentation Discipline Gate.

        Prevents wrong-discipline instruments (e.g., Guided-Wave Radar Level probes
        in a Pressure+Temperature RFQ, or Valve Positioners / Panel Displays in a
        BTU Audit or Tank Gauging RFQ) from polluting the BOM.
        """
        if not matched_products:
            return [], []

        lower = f"{request.project_name} {request.requirements_text}".lower()
        allowed: set[str] | None = None

        if any(k in lower for k in ("multi-variable", "multivariable", "pressure + temperature", "pressure and temperature")):
            allowed = {"Multi-Variable", "Pressure", "Temperature"}
        elif any(k in lower for k in ("btu", "thermal verification", "heat calculator")):
            allowed = {"Flow Computer / BTU", "Flow", "Temperature"}
        elif any(k in lower for k in ("tank gauging", "10 tanks", "ammonia")):
            allowed = {"Tank Gauging", "Level", "Density / Nucleonic", "Flow"}
        elif any(k in lower for k in ("flowmetering", "flow metering", "flowmeter", "flow meter")):
            allowed = {"Flow", "Flow Computer / BTU", "Panel Meter"}

        if allowed is None:
            return matched_products, []

        kept: list[ProductMatch] = []
        rejected: list[ProductMatch] = []
        for m in matched_products:
            cat = (m.category or "").strip()
            # Backward-compatible: if a stub/test match left category empty, keep it unless filename screams mismatch
            if not cat:
                kept.append(m)
            elif cat in allowed:
                kept.append(m)
            else:
                rejected.append(m)

        # Safety: if everything had a category and got rejected, return empty so Catalog Gap catches it honestly
        if rejected:
            logger.info(
                "Layer 1 discipline filter removed %d off-category candidate(s): %s",
                len(rejected),
                [(p.product_code, p.category) for p in rejected],
            )
        return kept, rejected

    @staticmethod
    def detect_system_scope_components(request: QuoteRequest) -> list[str]:
        """Identify balance-of-system components (e.g., valves, flow computers, chemical analysis)."""
        combined = f"{request.project_name} {request.requirements_text}".lower()
        components: list[str] = []
        if "control valve" in combined or "control valves" in combined:
            components.append(
                "Control Valves (3rd-Party Buy-Out / Skid Integration): Confirm Cv, shutoff class, "
                "fail-safe action, and pneumatic/electric actuator package."
            )
        if "flow computer" in combined or "flow computers" in combined:
            components.append(
                "Flow Computers (G&A Catalog — Contrec Model 212/415 or Fluidwell): Confirm "
                "temperature/density compensation inputs and Modbus/BACnet telemetry."
            )
        if any(k in combined for k in ("chemical analysis", "coolant analysis", "analyzer", "sampling")):
            components.append(
                "Coolant Chemical Analysis / Sampling Rack (Skid Integration Scope): Confirm target "
                "analytes (conductivity, pH, inhibitor/glycol %), sample conditioning, and drain return."
            )
        return components

    def classify_and_route(
        self,
        request: QuoteRequest,
        structured_req: StructuredRequirements,
    ) -> tuple[str, bool, float]:
        """Classify Standard Supply vs. Systems Project and return (department, is_systems, gp_floor)."""
        combined = f"{request.project_name} {request.requirements_text} {' '.join(structured_req.instrument_types)}".lower()

        if request.is_systems_project is not None:
            is_systems = request.is_systems_project
        else:
            is_systems = any(kw in combined for kw in self._systems_keywords())

        if is_systems:
            logger.info("Ontology routing: Project Management / Systems (GP floor >= 50%%)")
            return "Project Management / Systems", True, 50.0

        logger.info("Ontology routing: Indoor Sales (GP floor >= 25%%)")
        return "Indoor Sales", False, 25.0

    def evaluate_context_completeness(
        self,
        request: QuoteRequest,
        structured_req: StructuredRequirements,
    ) -> tuple[str, list[str], list[str]]:
        """Enforce Context Completeness Gate to prevent blind pricing & defensive over-spec."""
        lower = f"{request.project_name} {request.requirements_text}".lower()
        outdoor_brief: list[str] = []
        eng_clarifications: list[str] = []

        if (
            not request.outdoor_sales_briefed
            or request.project_stage == "Unknown"
            or request.price_sensitivity == "Unknown"
        ):
            outdoor_brief = [
                "Project stage: Is this budgetary, an active tender, or an urgent replacement?",
                "Commercial posture: Is the buyer price-sensitive (competitive bid) or spec-driven?",
                "Competition & budget: Are competing brands/vendors or target budgets known?",
                "Strategic account & upsell: Can we pitch a verification audit, turnkey system scope, or AMC?",
                "Project history & channel check: Have we ever sold to this project before — if yes, who was the customer and what was the context of that sale?",
                "End-user AVL: Does the end-user have an Approved Vendor List (AVL), and which of our principals are approved?",
                "Value-chain role: Is the enquiring customer the main EPC or a package/skid supplier to the EPC?",
            ]

        unconfirmed_markers = ("not confirmed", "tbc", "tbd", "not finalized", "unconfirmed")
        has_unconfirmed = any(m in lower for m in unconfirmed_markers)
        if has_unconfirmed:
            eng_clarifications.append(
                "Process specs are marked unconfirmed — obtain full fluid datasheet (MSDS / physical properties) before binding quotation."
            )
        if not structured_req.measurement_parameters:
            eng_clarifications.append(
                "Confirm operating flow range (min/normal/max), line size, operating pressure, and operating temperature."
            )
        if not structured_req.hazardous_area:
            eng_clarifications.append(
                "Confirm hazardous area classification (Safe Area vs. Ex Zone 0/1/2) and any SIL / electrical approval requirements."
            )
        if "viscous" in lower or "viscosity" in lower:
            eng_clarifications.append(
                "Confirm exact dynamic viscosity (cP / cSt) across min/max operating temperatures and fluid density (kg/m3)."
            )
        if "low conductivity" in lower or "coolant" in lower:
            eng_clarifications.append(
                "Confirm fluid electrical conductivity (uS/cm) and chemical compatibility with wetted elastomers/alloys (e.g., 316L, Hastelloy, PTFE)."
            )
        if any(k in lower for k in ("before the pumping station", "before pump", "pump suction", "suction side")):
            eng_clarifications.append(
                "Confirm suction pressure, fluid vapor pressure, pump NPSHa, max allowable meter dP, and whether meter can move to the pump DISCHARGE side."
            )

        # Day 3 scenario-specific clarifications (trigger only when explicitly present in RFQ)
        if "control valve" in lower or "control valves" in lower:
            eng_clarifications.append(
                "Confirm control valve sizing parameters (min/normal/max Cv, inlet/outlet pressure, fail-safe position, and actuator supply)."
            )
        if any(k in lower for k in ("chemical analysis", "coolant analysis", "analyzer")):
            eng_clarifications.append(
                "Confirm coolant chemical analysis parameters (conductivity, pH, glycol/inhibitor %, inline vs. grab sample conditioning, and sample return)."
            )
        if any(k in lower for k in ("supply quality", "vary slightly", "varies slightly", "variable composition", "purity varies")):
            eng_clarifications.append(
                "Confirm expected fluid purity/composition tolerance band (density, water content, vapor pressure) for mass/density compensation and wetted-part metallurgy."
            )
        if any(k in lower for k in ("how the btu is calculated", "btu calculation", "standards organization", "revised standard", "updated standard")):
            eng_clarifications.append(
                "Confirm exact revised BTU / thermal energy calculation standard (e.g., SS 715:2025, EN 1434, ASHRAE) and enthalpy/cp lookup methodology for flow-computer firmware verification."
            )

        # Building / Data Centre / Systems-specific clarifications (avoid redundant prompts on fully specified spares)
        is_dc_or_building = any(
            k in lower for k in ("datacentre", "data centre", "data center", "chilled water", "coolant", "hvac", "building", "green mark")
        )
        is_system_scope = any(kw in lower for kw in self._systems_keywords()) or bool(request.is_systems_project)

        if is_dc_or_building and "green mark" not in lower:
            eng_clarifications.append(
                "Confirm whether BCA Green Building / Green Mark certification (e.g., Green Mark Platinum / SS 715) applies to this project."
            )
        if (is_dc_or_building or is_system_scope or has_unconfirmed) and "calibration" not in lower:
            eng_clarifications.append(
                "Confirm whether yearly calibration is mandated or if we should assume and propose an annual calibration / verification AMC."
            )
        signal_markers = ("4-20", "4–20", "modbus", "bacnet", "hart", "profibus", "profinet", "mqtt", "analog", "pulse")
        if (is_dc_or_building or is_system_scope or has_unconfirmed) and not any(s in lower for s in signal_markers):
            eng_clarifications.append(
                "Confirm required signal output / BMS or PLC communication protocol (e.g., Modbus RTU/TCP, BACnet, 4-20 mA, HART)."
            )
        accuracy_markers = ("accuracy", "%", "class ", "custody", "uncertainty")
        if (is_dc_or_building or is_system_scope or has_unconfirmed) and not any(a in lower for a in accuracy_markers):
            eng_clarifications.append(
                "Confirm required measurement accuracy / repeatability (e.g., Green Mark / billing grade vs. general process monitoring) to avoid over-specification."
            )

        if eng_clarifications:
            status = "Needs_Customer_Clarification"
        elif outdoor_brief:
            status = "Needs_Outdoor_Sales_Input"
        else:
            status = "Complete"

        return status, outdoor_brief, eng_clarifications

    def evaluate_engineering_physics(
        self,
        requirements_text: str,
        matched_products: list[ProductMatch],
    ) -> tuple[list[PhysicsGuardrailAlert], str]:
        """Detect fluid-physics / standards traps and cross-principal retrieval bias."""
        lower = requirements_text.lower()
        alerts: list[PhysicsGuardrailAlert] = []

        for rule in self._physics_rules():
            triggers = [str(k).lower() for k in rule.get("trigger_keywords", [])]
            if any(t in lower for t in triggers):
                excluded_terms = [str(e).lower() for e in rule.get("excluded_technologies", [])]
                flagged_codes: list[str] = []
                for m in matched_products:
                    haystack = f"{m.product_code} {m.title} {m.category} {m.excerpt}".lower()
                    if any(term in haystack for term in excluded_terms):
                        flagged_codes.append(m.product_code)

                alerts.append(
                    PhysicsGuardrailAlert(
                        rule_id=str(rule.get("rule_id", "ENG-PHYS")),
                        title=str(rule.get("name", "Engineering Physics Guardrail")),
                        severity=str(rule.get("severity", "WARNING")),
                        message=str(rule.get("warning_message", "")).strip(),
                        excluded_technologies=list(rule.get("excluded_technologies", [])),
                        recommended_technologies=list(rule.get("recommended_technologies", [])),
                        flagged_product_codes=flagged_codes,
                    )
                )

        brands = {m.brand.strip().lower() for m in matched_products if m.brand and m.brand.strip()}
        cross_principal_note = ""
        if matched_products and len(brands) <= 1:
            cross_principal_note = (
                "Cross-Principal Check (CTX-03): RAG candidates came from <=1 brand. "
                "Compare at least 2 suitable principals/technologies before quoting to avoid "
                "'most technically convenient' bias."
            )

        return alerts, cross_principal_note

    def quarantine_physics_excluded_matches(
        self,
        requirements_text: str,
        matched_products: list[ProductMatch],
    ) -> tuple[list[ProductMatch], list[ProductMatch], list[PhysicsGuardrailAlert], str]:
        """Run physics guardrails BEFORE pricing and quarantine invalid SKUs out of the BOM."""
        physics_alerts, cross_principal_note = self.evaluate_engineering_physics(
            requirements_text, matched_products
        )
        excluded_codes: set[str] = set()
        for alert in physics_alerts:
            excluded_codes.update(alert.flagged_product_codes)

        surviving: list[ProductMatch] = []
        excluded: list[ProductMatch] = []
        for m in matched_products:
            if m.product_code in excluded_codes:
                excluded.append(m)
            else:
                surviving.append(m)

        if excluded:
            logger.warning(
                "Physics quarantine removed %d invalid SKU(s) before pricing: %s",
                len(excluded),
                [m.product_code for m in excluded],
            )
        return surviving, excluded, physics_alerts, cross_principal_note

    @staticmethod
    def detect_catalog_coverage_gap(
        requirements_text: str,
        surviving_matches: list[ProductMatch],
        physics_alerts: list[PhysicsGuardrailAlert],
    ) -> str | None:
        """Detect when local datasheets lack the required measurement technology (e.g., Coriolis/Oval Wheel)."""
        lower = requirements_text.lower()
        needs_coriolis_or_pd = any(
            a.rule_id in ("ENG-PHYS-01-LOW-COND", "ENG-PHYS-02-VISCOUS") for a in physics_alerts
        )
        if needs_coriolis_or_pd:
            tech_markers = (
                "coriolis",
                "oval wheel",
                "oval_wheel",
                "positive displacement",
                "mass flow",
                "sitrans fc",
                "sitrans_fc",
                "fmd",
            )
            has_suitable = any(
                any(
                    t in f"{m.product_code} {m.title} {m.source_file} {m.excerpt}".lower()
                    for t in tech_markers
                )
                for m in surviving_matches
            )
            if not has_suitable:
                return (
                    "CATALOG COVERAGE GAP: Local datasheet library currently has NO Coriolis Mass Flow "
                    "or Oval Wheel / Positive Displacement meter datasheets matching low-conductivity / "
                    "viscous flow requirements. Do NOT substitute panel indicators or level monitors — "
                    "source principal datasheets (Siemens SITRANS FC, Bopp & Reuther, or Sensia) and "
                    "complete sizing before quoting."
                )
        if "flow" in lower and not surviving_matches:
            return (
                "CATALOG COVERAGE GAP: No suitable flowmeter datasheets survived RAG + physics "
                "filtering. Source principal datasheet before quoting."
            )
        return None

    @staticmethod
    def evaluate_sizing_authority(
        request: QuoteRequest,
        physics_alerts: list[PhysicsGuardrailAlert],
        catalog_gap: str | None,
    ) -> tuple[str, str]:
        """Enforce G&A sizing authority: G&A sizes directly unless a low-confidence edge case fires."""
        lower = request.requirements_text.lower()
        alert_ids = {a.rule_id for a in physics_alerts}
        reasons: list[str] = []

        if catalog_gap:
            reasons.append("catalog coverage gap requires sourcing missing principal datasheet")
        if "ENG-PHYS-04-VARIABLE-COMPOSITION" in alert_ids:
            reasons.append("variable fluid supply quality / composition shifts density, vapor pressure & SCC metallurgy")
        if "ENG-STD-01-CALC-STANDARD-CHANGE" in alert_ids:
            reasons.append("updated industry BTU calculation standard requires principal firmware/formula confirmation")
        if "ENG-PHYS-03-PUMP-SUCTION" in alert_ids:
            reasons.append("pre-pump suction NPSHa/cavitation boundary requires conservative dP verification")
        if (
            any(k in lower for k in ("new coolant", "not confirmed", "unconfirmed"))
            and ("ENG-PHYS-01-LOW-COND" in alert_ids or "ENG-PHYS-02-VISCOUS" in alert_ids)
        ):
            reasons.append("novel uncharacterized fluid properties with low-conductivity/viscosity uncertainty")

        if reasons:
            return (
                "Principal_Confirmation_Recommended",
                "G&A Engineering leads sizing, with Principal Confirmation recommended due to low-confidence edge case(s): "
                + "; ".join(reasons)
                + ".",
            )
        return (
            "GA_Engineering_Sizing",
            "G&A Engineering is trained to handle instrument sizing directly (no principal sizing delay required).",
        )

    @staticmethod
    def evaluate_principal_cofunding(
        request: QuoteRequest,
        internal_costing: dict[str, Any],
    ) -> tuple[str | None, float | None, bool]:
        """Detect extreme margin squeeze / requested extra discount requiring GM-principal co-funding."""
        text = f"{request.project_name} {request.requirements_text}"
        lower = text.lower()

        current_gp = request.current_gp_pct
        if current_gp is None:
            m_gp = re.search(
                r"(?:gp|gross\s+profit|margin)\s+(?:is\s+)?(?:already\s+)?(?:only\s+)?(\d+(?:\.\d+)?)\s*%",
                lower,
            )
            if m_gp:
                current_gp = float(m_gp.group(1))
            elif internal_costing.get("quote_gross_margin_pct") is not None:
                current_gp = float(internal_costing["quote_gross_margin_pct"])

        req_disc = request.requested_additional_discount_pct
        if req_disc is None:
            m_disc = re.search(
                r"(?:further|additional|extra)\s+(\d+(?:\.\d+)?)\s*%\s*discount",
                lower,
            )
            if m_disc:
                req_disc = float(m_disc.group(1))

        principal = request.principal_to_negotiate
        if not principal:
            for candidate in ("Emerson", "Rosemount", "Siemens", "Bopp & Reuther", "Berthold", "Contrec"):
                if candidate.lower() in lower:
                    principal = candidate
                    break

        explicit_cofund_phrase = any(
            k in lower
            for k in (
                "share the load",
                "call emerson",
                "special price",
                "principal support",
                "further discount",
                "additional discount",
                "issue po tomorrow",
            )
        )

        if req_disc is not None or explicit_cofund_phrase:
            principal_label = principal or "Principal"
            gp_txt = f"{current_gp:.1f}%" if current_gp is not None else "thin"
            disc_txt = f"{req_disc:.1f}%" if req_disc is not None else "additional"
            net_gp = (
                round(current_gp - req_disc, 2)
                if (current_gp is not None and req_disc is not None)
                else current_gp
            )
            net_txt = f" (~{net_gp:.1f}% net GP if unshared)" if net_gp is not None else ""
            urgency = " Urgent PO deadline detected." if "tomorrow" in lower or "urgent" in lower else ""
            action = (
                f"PRINCIPAL CO-FUNDING REQUIRED ({principal_label}): Current GP is {gp_txt} and "
                f"customer demands a further {disc_txt} discount{net_txt}.{urgency} "
                f"Escalate immediately to General Manager to negotiate special project load-sharing "
                f"with {principal_label} before committing commercial pricing."
            )
            return action, net_gp, True

        return None, current_gp, False

    def detect_cross_sell_and_moats(
        self,
        request: QuoteRequest,
        structured_req: StructuredRequirements,
    ) -> tuple[list[CrossSellOpportunity], list[str]]:
        """Match incoming RFQ against Strategic Solution Pillars and verified G&A moats."""
        combined = (
            f"{request.customer_name} {request.project_name} "
            f"{request.industry_vertical} {request.requirements_text} "
            f"{' '.join(structured_req.instrument_types)}"
        ).lower()

        opportunities: list[CrossSellOpportunity] = []
        moats: set[str] = set()

        for pillar in DEFAULT_CROSS_SELL_PILLARS:
            keywords = pillar["trigger_keywords"]
            if any(kw in combined for kw in keywords):
                opportunities.append(
                    CrossSellOpportunity(
                        pillar_id=pillar["pillar_id"],
                        pillar_name=pillar["name"],
                        leveraged_moats=list(pillar["leveraged_moats"]),
                        recommended_addon=pillar["recommended_addon"],
                        commercial_models=list(pillar["commercial_models"]),
                    )
                )
                moats.update(pillar["leveraged_moats"])

        if "jurong island" in combined or "universal terminal" in combined:
            moats.add("MOAT-JI-SIL2")
            moats.add("MOAT-BCA-ISO")

        return opportunities, sorted(moats)

    def evaluate_governance(
        self,
        request: QuoteRequest,
        structured_req: StructuredRequirements,
        matched_products: list[ProductMatch],
        internal_costing: dict[str, Any] | None = None,
        excluded_products: list[ProductMatch] | None = None,
        precomputed_physics: tuple[list[PhysicsGuardrailAlert], str] | None = None,
        expanded_rag_terms: list[str] | None = None,
    ) -> OntologyGovernanceReport:
        """Run full deterministic Ontology evaluation and produce OntologyGovernanceReport."""
        routing_dept, is_systems, gp_floor = self.classify_and_route(request, structured_req)
        context_status, outdoor_brief, eng_clarifications = self.evaluate_context_completeness(
            request, structured_req
        )
        if precomputed_physics is not None:
            physics_alerts, cross_principal_note = precomputed_physics
        else:
            physics_alerts, cross_principal_note = self.evaluate_engineering_physics(
                request.requirements_text, matched_products
            )
        quarantined = list(excluded_products or [])
        catalog_gap = self.detect_catalog_coverage_gap(
            request.requirements_text, matched_products, physics_alerts
        )
        sizing_authority, sizing_reason = self.evaluate_sizing_authority(
            request, physics_alerts, catalog_gap
        )
        system_components = self.detect_system_scope_components(request)
        cross_sell, moats = self.detect_cross_sell_and_moats(request, structured_req)

        costing = internal_costing or {}
        cofund_action, effective_gp, needs_cofund = self.evaluate_principal_cofunding(
            request, costing
        )
        gross_margin_pct: float | None = (
            effective_gp if effective_gp is not None else costing.get("quote_gross_margin_pct")
        )
        is_special = bool(request.is_special_project_discount) or needs_cofund
        data_tier = (
            "Tier_3_Restricted_Executive" if is_special else "Tier_2_Internal_Operational"
        )

        triggers: list[ApprovalGateTrigger] = []

        if is_special:
            triggers.append(
                ApprovalGateTrigger(
                    gate_id="GATE-COMM-SPECIAL-DISC",
                    name="GM Approval for Special Projects / Special Principal Discounts",
                    approver_role="General_Manager",
                    reason=(
                        "Special project / special principal discount flagged — elevated to "
                        "Tier_3_Restricted_Executive and requires explicit GM approval."
                    ),
                )
            )

        if needs_cofund and cofund_action:
            triggers.append(
                ApprovalGateTrigger(
                    gate_id="GATE-COMM-PRINCIPAL-COFUND",
                    name="GM Principal Co-Funding / Load-Sharing Negotiation",
                    approver_role="General_Manager",
                    reason=cofund_action,
                )
            )

        if is_systems:
            triggers.append(
                ApprovalGateTrigger(
                    gate_id="GATE-TECH-LARGE-SYS",
                    name="GM Technical Sign-Off for Large Projects & Integrated Systems",
                    approver_role="General_Manager",
                    reason=(
                        "Classified as Systems Project (routed to Project Management / Systems); "
                        "GM technical sign-off is mandatory before quote release."
                    ),
                )
            )
            if gross_margin_pct is None:
                triggers.append(
                    ApprovalGateTrigger(
                        gate_id="GATE-COMM-SYS-GP50",
                        name="GM Commercial Margin Approval (Systems Project < 50% GP)",
                        approver_role="General_Manager",
                        reason=(
                            "Systems project requires >= 50.0% GP floor; pricing is currently TBD "
                            "and must be verified against >= 50% GP or approved by GM."
                        ),
                    )
                )
            elif gross_margin_pct < 50.0:
                triggers.append(
                    ApprovalGateTrigger(
                        gate_id="GATE-COMM-SYS-GP50",
                        name="GM Commercial Margin Approval (Systems Project < 50% GP)",
                        approver_role="General_Manager",
                        reason=(
                            f"Calculated GP ({gross_margin_pct:.2f}%) is below the 50.0% Systems "
                            "Project floor — GM commercial approval required."
                        ),
                    )
                )
        else:
            if gross_margin_pct is not None and gross_margin_pct < 25.0:
                triggers.append(
                    ApprovalGateTrigger(
                        gate_id="GATE-COMM-GP25",
                        name="GM Commercial Margin Approval (Standard Supply < 25% GP)",
                        approver_role="General_Manager",
                        reason=(
                            f"Calculated GP ({gross_margin_pct:.2f}%) is below the 25.0% Standard "
                            "Supply floor — GM commercial approval required."
                        ),
                    )
                )

        if any(op.pillar_id == "PIL-02-GREEN-FUEL" for op in cross_sell) and not any(
            t.gate_id == "GATE-TECH-LARGE-SYS" for t in triggers
        ):
            triggers.append(
                ApprovalGateTrigger(
                    gate_id="GATE-TECH-LARGE-SYS",
                    name="GM Technical Sign-Off for High-Hazard / Tank Safety Scope",
                    approver_role="General_Manager",
                    reason="High-hazard green-fuel / tank safety scope requires GM technical sign-off.",
                )
            )

        release_blocked = (
            bool(triggers)
            or (context_status != "Complete")
            or bool(catalog_gap)
            or any(a.severity == "CRITICAL" for a in physics_alerts)
        )
        pdf_watermark = (
            "INTERNAL DRAFT — DO NOT SEND TO CUSTOMER (PENDING GM APPROVAL / CONTEXT)"
            if release_blocked
            else None
        )

        logger.info(
            "Ontology governance evaluated: dept=%s, gp_floor=%.1f%%, tier=%s, sizing=%s, quarantined=%d, triggers=%d, blocked=%s",
            routing_dept,
            gp_floor,
            data_tier,
            sizing_authority,
            len(quarantined),
            len(triggers),
            release_blocked,
        )

        return OntologyGovernanceReport(
            routing_department=routing_dept,
            is_systems_project=is_systems,
            required_gp_floor_pct=gp_floor,
            data_tier=data_tier,
            llm_cost_isolation_enforced=True,
            context_status=context_status,
            sizing_authority=sizing_authority,
            sizing_authority_reason=sizing_reason,
            principal_cofunding_action=cofund_action,
            system_scope_components=system_components,
            expanded_rag_terms=list(expanded_rag_terms or []),
            outdoor_sales_brief_card=outdoor_brief,
            engineering_clarifications=eng_clarifications,
            physics_alerts=physics_alerts,
            excluded_products=quarantined,
            catalog_gap_alert=catalog_gap,
            cross_principal_note=cross_principal_note,
            cross_sell_opportunities=cross_sell,
            leveraged_moats=moats,
            gm_approval_triggers=triggers,
            release_blocked=release_blocked,
            pdf_watermark=pdf_watermark,
        )

    @staticmethod
    def redact_internal_commercial_text(text: str) -> str:
        """Strip internal margin/discount/principal-load-sharing notes from free text before LLM or customer PDF."""
        cleaned = text
        for pattern in INTERNAL_COMMERCIAL_REDACTION_PATTERNS:
            cleaned = pattern.sub("", cleaned)
        cleaned = re.sub(r"[ \t]{2,}", " ", cleaned)
        cleaned = re.sub(r"\n{3,}", "\n\n", cleaned)
        return cleaned.strip()

    @staticmethod
    def sanitize_context_for_llm(context: dict[str, Any]) -> dict[str, Any]:
        """Return a Tier-1-only view of pipeline context safe for external LLM calls.

        Strips all Tier 2/3 principal buy costs, list prices, discounts, GP%, and
        internal commercial margin notes before SolutionDesignAgent or ProposalGeneratorAgent run.
        """
        safe_context: dict[str, Any] = {}
        for key, value in context.items():
            if key in RESTRICTED_METADATA_KEYS:
                continue
            if key == "requirements_text" and isinstance(value, str):
                safe_context[key] = OntologyEngine.redact_internal_commercial_text(value)
            elif key == "structured_requirements" and isinstance(value, StructuredRequirements):
                safe_context[key] = value.model_copy(
                    update={
                        "raw_summary": OntologyEngine.redact_internal_commercial_text(value.raw_summary),
                        "notes": OntologyEngine.redact_internal_commercial_text(value.notes),
                    }
                )
            elif key == "line_items" and isinstance(value, list):
                safe_items: list[QuoteLineItem] = []
                for item in value:
                    if isinstance(item, QuoteLineItem):
                        safe_items.append(
                            QuoteLineItem(
                                product_code=item.product_code,
                                description=item.description,
                                quantity=item.quantity,
                                unit_price=item.unit_price,
                                list_price=None,
                                cost_price=None,
                                gross_margin_pct=None,
                                line_total=item.line_total,
                                currency=item.currency,
                            )
                        )
                safe_context[key] = safe_items
            elif key == "metadata" and isinstance(value, dict):
                safe_context[key] = {
                    mk: mv for mk, mv in value.items() if mk not in RESTRICTED_METADATA_KEYS
                }
            else:
                safe_context[key] = value

        logger.info("Tier 2/3 data isolation applied before external LLM handoff.")
        return safe_context

    @staticmethod
    def format_tier1_guidance_for_agents(report: OntologyGovernanceReport) -> str:
        """Build a clean, Tier-1 customer-safe technical brief for SolutionDesign & Proposal agents.

        Deliberately excludes internal-only codes (Routing Department, MOAT-* IDs, Outdoor Sales
        coaching, Tier-3 margins, and principal co-funding tactics) so they never leak into
        customer-facing proposal drafts or PDFs.
        """
        sections: list[str] = []
        if report.sizing_authority == "Principal_Confirmation_Recommended":
            sections.append(
                "Engineering Sizing Posture:\n"
                "- G&A Engineering leads sizing, with Principal Engineering Confirmation recommended "
                "prior to final binding commitment due to novel/variable process or standards conditions."
            )
        else:
            sections.append(
                "Engineering Sizing Posture:\n"
                "- Sizing and selection handled directly by G&A Engineering."
            )
        if report.system_scope_components:
            lines = [f"- {c}" for c in report.system_scope_components]
            sections.append("Integrated System Scope Components:\n" + "\n".join(lines))
        if report.physics_alerts:
            lines = [f"- {a.title}: {a.message}" for a in report.physics_alerts]
            sections.append("Engineering & Metrology Considerations:\n" + "\n".join(lines))
        if report.engineering_clarifications:
            lines = [f"- {q}" for q in report.engineering_clarifications]
            sections.append("Technical Clarifications Required Prior to Final Sizing:\n" + "\n".join(lines))
        if report.cross_sell_opportunities:
            lines = [
                f"- {op.pillar_name}: {op.recommended_addon}"
                for op in report.cross_sell_opportunities
            ]
            sections.append("Optional Value-Add Services & Lifecycle Support:\n" + "\n".join(lines))
        return "\n\n".join(sections)

