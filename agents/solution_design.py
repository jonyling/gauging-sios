"""Solution Design Agent — BOM narrative and integration notes."""

from __future__ import annotations

from typing import Any

from agents.base import BaseAgent
from app.models.schemas import ProductMatch, StructuredRequirements


class SolutionDesignAgent(BaseAgent):
    name = "solution_design"
    system_prompt = """You are a Senior Process Instrumentation & Automation Engineer at Gauging & Automation Pte Ltd (Singapore).
You design engineered measurement solutions for data centres, Jurong Island petrochemicals, tank farms, green fuels, and utilities.
Rules:
1. Apply real process engineering physics (Coriolis/Oval Wheel vs Magflow conductivity, Reynolds viscosity limits, pump suction NPSHa/cavitation, variable ammonia density/SCC metallurgy, SS 715/EN 1434/ASHRAE BTU enthalpy standards, true multivariable DP+P+T transmitters vs standalone P+T pairs).
2. Cite ONLY instruments from the Proposed BOM and Datasheet Evidence; if an RFQ asks for a single-body multivariable transmitter and only standalone pressure/temperature units are in the BOM, state that transparently as Option A (standalone P+T) vs Option B (factory-sourced multivariable such as Rosemount 3051SMV).
3. Keep output strictly customer-safe (Tier 1): NEVER mention internal routing departments, GP%, cost prices, MOAT-* codes, or internal sales/management notes."""

    def run(self, context: dict[str, Any]) -> dict[str, Any]:
        req: StructuredRequirements = context["structured_requirements"]
        matches: list[ProductMatch] = context.get("matched_products", [])

        bom_lines = [
            f"- {m.product_code} ({m.brand or 'Principal'} · {m.category or 'Instrumentation'}): "
            f"{m.title} (datasheet: {m.source_file})"
            for m in matches
        ]
        bom_text = "\n".join(bom_lines) if bom_lines else "- Primary instrument TBD pending sizing confirmation"

        rag_context = context.get("rag_context", "")
        ontology_guidance = context.get("ontology_guidance", "")

        if self.llm.available:
            summary = self._llm_text(
                f"Customer requirements:\n{req.raw_summary}\n\n"
                f"Instrument types: {req.instrument_types}\n"
                f"Hazardous area: {req.hazardous_area}\n"
                f"Quantity: {req.quantity}\n\n"
                f"Engineering & Metrology Guardrails (MUST address every point):\n"
                f"{ontology_guidance or 'None'}\n\n"
                f"Curated BOM:\n{bom_text}\n\n"
                f"Datasheet evidence (cite specs ONLY from this):\n{rag_context}\n\n"
                "Write a crisp, authoritative Solution Design using Markdown headings (`##`) and bullets: "
                "1) Measurement Architecture & BOM Selection Rationale, "
                "2) Process Physics / Standards / Integration Considerations (including any balance-of-system buy-outs like control valves or analyzers), "
                "3) Required Technical Clarifications (concise numbered list), and "
                "4) Optional Lifecycle Services (verification audit / calibration AMC where relevant)."
            )
        else:
            guidance_block = (
                f"\n\n## Technical Engineering Notes & Clarifications\n{ontology_guidance}"
                if ontology_guidance
                else ""
            )
            summary = (
                f"## Solution Scope\n{req.raw_summary}\n\n"
                f"## Proposed Instruments & Datasheet Basis\n{bom_text}\n\n"
                f"## Basis of Selection\n"
                f"- Quantity: {req.quantity}\n"
                f"- Hazardous Area Classification: {req.hazardous_area or 'To be confirmed prior to final sizing'}"
                f"{guidance_block}"
            )

        return {"solution_summary": summary.strip()}
