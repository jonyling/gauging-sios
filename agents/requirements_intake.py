"""Requirements Intake Agent — parse RFQ text into structured fields."""

from __future__ import annotations

import re
from typing import Any

from agents.base import BaseAgent
from app.models.schemas import StructuredRequirements


class RequirementsIntakeAgent(BaseAgent):
    name = "requirements_intake"
    system_prompt = """You are a process instrumentation sales engineer at
Gauging & Automation (Singapore). Parse customer RFQ text into JSON with keys:
instrument_types (list), measurement_parameters (list), process_conditions (list),
hazardous_area (string or null), quantity (int), notes (string), raw_summary (string)."""

    # Keyword hints when LLM is unavailable
    _TYPE_KEYWORDS = {
        "pressure": "pressure transmitter",
        "flow": "flow meter",
        "level": "level transmitter",
        "temperature": "temperature transmitter",
        "tank": "tank gauging",
        "analyzer": "analyzer",
        "valve": "valve positioner",
    }

    def run(self, context: dict[str, Any]) -> dict[str, Any]:
        text = context["requirements_text"]
        qty = context.get("quantity_hint", 1)

        data = self._llm_json(
            f"RFQ text:\n{text}\n\nDefault quantity: {qty}. Return JSON only."
        )
        if data:
            structured = StructuredRequirements(
                instrument_types=data.get("instrument_types", []),
                measurement_parameters=data.get("measurement_parameters", []),
                process_conditions=data.get("process_conditions", []),
                hazardous_area=data.get("hazardous_area"),
                quantity=int(data.get("quantity", qty)),
                notes=data.get("notes", ""),
                raw_summary=data.get("raw_summary", text[:300]),
            )
        else:
            structured = self._rule_based_parse(text, qty)

        return {"structured_requirements": structured}

    def _rule_based_parse(self, text: str, qty: int) -> StructuredRequirements:
        lower = text.lower()
        types = [label for key, label in self._TYPE_KEYWORDS.items() if key in lower]
        params = []
        for m in re.finditer(r"(\d+(?:\.\d+)?)\s*(bar|mpa|psi|°c|degc|mm|m3/h|l/min)", lower):
            params.append(m.group(0))

        haz = None
        if "zone 1" in lower or "zone 0" in lower:
            haz = "Ex Zone 1"
        elif "zone 2" in lower:
            haz = "Ex Zone 2"

        return StructuredRequirements(
            instrument_types=types or ["general instrumentation"],
            measurement_parameters=params,
            process_conditions=[],
            hazardous_area=haz,
            quantity=qty,
            notes="Parsed locally (no LLM). Set GEMINI_API_KEY (or XAI_API_KEY) for richer intake.",
            raw_summary=text[:400],
        )
