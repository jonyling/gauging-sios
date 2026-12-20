"""Proposal Generator Agent — customer-facing draft narrative."""

from __future__ import annotations

from typing import Any

from agents.base import BaseAgent
from app.models.schemas import QuoteLineItem, StructuredRequirements


class ProposalGeneratorAgent(BaseAgent):
    name = "proposal_generator"
    system_prompt = """You are a Senior Proposals & Instrumentation Engineer at Gauging & Automation Pte Ltd (Singapore).
Write crisp, authoritative, customer-ready B2B technical-commercial proposals.
Rules:
1. Sound like an experienced local instrumentation engineering team (we handle standard sizing in-house; we only request principal confirmation for novel fluid properties, variable composition metallurgy, or updated standards firmware).
2. Use clean Markdown (`##` headings and `-` bullets). Never invent prices or specs outside the supplied BOM and datasheet evidence.
3. STRICT TIER-1 BOUNDARY: NEVER mention internal GP%, buy costs, distributor discounts, principal load-sharing, internal routing departments, or internal MOAT-* codes."""

    def run(self, context: dict[str, Any]) -> dict[str, Any]:
        req: StructuredRequirements = context["structured_requirements"]
        customer = context.get("customer_name", "Customer")
        project = context.get("project_name", "Project")
        solution = context.get("solution_summary", "")
        line_items: list[QuoteLineItem] = context.get("line_items", [])

        pricing_table = "\n".join(
            f"| {li.product_code} | {li.description[:40]} | {li.quantity} | "
            f"{li.unit_price or 'TBD'} |"
            for li in line_items
        )

        rag_context = context.get("rag_context", "")
        ontology_guidance = context.get("ontology_guidance", "")

        if self.llm.available:
            draft = self._llm_text(
                f"Customer: {customer}\nProject: {project}\n\n"
                f"Requirements summary:\n{req.raw_summary}\n\n"
                f"Engineering Solution Design:\n{solution}\n\n"
                f"Tier-1 Customer-Safe Technical Context:\n"
                f"{ontology_guidance or 'None'}\n\n"
                f"Datasheet evidence (use for technical accuracy):\n{rag_context}\n\n"
                f"Customer sell pricing lines (NEVER include internal cost/margin):\n{pricing_table}\n\n"
                "Write a polished, concise customer proposal starting with 'Dear <Customer>,' "
                "covering: Executive Overview, Engineered Scope & Deliverables, Key Technical "
                "Clarifications (if specs are open), Optional Value-Add Verification/AMC Scope, "
                "and Commercial Notes & Validity. End with 'Regards,\\nGauging & Automation Pte Ltd'."
            )
        else:
            draft = (
                f"Dear {customer},\n\n"
                f"Thank you for the opportunity to submit our technical and commercial proposal for **{project}**.\n\n"
                f"Gauging & Automation Pte Ltd proposes the engineered instrumentation solution "
                f"outlined below, supported by our local Singapore engineering, BCA project execution, "
                f"and field verification capabilities.\n\n"
                f"{solution}\n\n"
                f"## Commercial Notes & Validity\n"
                f"- Commercial figures are indicative where marked TBD; final pricing and technical "
                f"sizing remain subject to confirmation of the open process parameters listed above.\n"
                f"- Standard G&A engineering sizing is included in our scope; where novel fluid "
                f"properties or updated industry standards apply, principal confirmation will be "
                f"completed prior to binding order execution.\n\n"
                f"Regards,\n{self.settings.company_name}"
            )

        return {"proposal_draft": draft.strip()}
