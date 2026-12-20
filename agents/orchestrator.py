"""Orchestrates the multi-agent quote pipeline (Hermes or sequential fallback)."""

from __future__ import annotations

import logging
import uuid
from datetime import datetime, timezone
from typing import Any

from agents.pricing_agent import PricingAgent
from agents.product_matching import ProductMatchingAgent
from agents.proposal_generator import ProposalGeneratorAgent
from agents.requirements_intake import RequirementsIntakeAgent
from agents.solution_design import SolutionDesignAgent
from app.core.config import Settings
from app.models.schemas import DraftQuoteResponse, QuoteRequest
from app.services.audit_log import AuditLogService
from app.services.excel_workflows import ExcelWorkflowService
from app.services.llm import GrokClient
from app.services.ontology_engine import OntologyEngine
from app.services.pricing import PricingService
from app.services.rag import RAGService
from app.services.verification import VerificationService

logger = logging.getLogger(__name__)


class QuoteOrchestrator:
    """
    End-to-end SI-OS Ontology-governed quote flow:
      intake → pre-RAG physics query expansion → RAG match
      → Layer 1 discipline gate → physics quarantine → Layer 2 Tier-1 BOM curator
      → local pricing (Tier 2/3) → Ontology governance & Tier-1 sanitization barrier
      → solution design (Tier 1 only) → proposal draft (Tier 1 only)
      → VER-01..VER-05 scorecard → dual PDFs → local Excel costing & registers → audit log
    """

    def __init__(
        self,
        settings: Settings | None = None,
        llm: GrokClient | None = None,
        rag: RAGService | None = None,
        pricing: PricingService | None = None,
        ontology: OntologyEngine | None = None,
        verifier: VerificationService | None = None,
        audit_log: AuditLogService | None = None,
        excel_workflows: ExcelWorkflowService | None = None,
        enable_audit_log: bool = True,
        enable_excel_workflows: bool = True,
    ):
        from app.core.config import get_settings

        self.settings = settings or get_settings()
        self.llm = llm or GrokClient(self.settings)
        self.rag = rag or RAGService(self.settings)
        self.pricing = pricing or PricingService(self.settings)
        self.ontology = ontology or OntologyEngine(self.settings.ontology_dir)
        self.verifier = verifier or VerificationService()
        self.audit_log = audit_log or (AuditLogService() if enable_audit_log else None)
        self.excel_workflows = excel_workflows or (
            ExcelWorkflowService() if enable_excel_workflows else None
        )

        self.intake = RequirementsIntakeAgent(self.settings, self.llm)
        self.matching = ProductMatchingAgent(self.settings, self.llm, self.rag)
        self.pricing_agent = PricingAgent(self.settings, self.llm, self.pricing)
        self.design = SolutionDesignAgent(self.settings, self.llm)
        self.proposal = ProposalGeneratorAgent(self.settings, self.llm)

    @staticmethod
    def _new_quote_id() -> str:
        stamp = datetime.now(timezone.utc).strftime("%Y%m%d")
        token = uuid.uuid4().hex[:6].upper()
        return f"GA-SIOS-{stamp}-{token}"

    def _curate_bom_with_llm(
        self,
        redacted_requirements: str,
        project_name: str,
        candidates: list,
    ) -> list:
        """Layer 2 Tier-1 Engineering BOM Curator (never sees Tier 2/3 costing data).

        Uses the active LLM as a senior process instrumentation engineer to prune
        redundant manuals or tangentially related datasheets down to the 1-4 most
        fit-for-purpose instruments. Fails open cleanly if LLM is unavailable or
        returns empty JSON (preserving deterministic test behavior).
        """
        if not self.llm.available or len(candidates) <= 1:
            return candidates

        catalog_lines = "\n".join(
            f"- code={m.product_code} | brand={m.brand or 'Unknown'} | "
            f"category={m.category or 'Unknown'} | title={m.title} | "
            f"excerpt={m.excerpt[:180]}"
            for m in candidates
        )
        system = (
            "You are a Senior Process Instrumentation & Automation Engineer in Singapore. "
            "Review candidate datasheets retrieved by keyword search for an RFQ and select "
            "ONLY the genuinely fit-for-purpose product codes (1 to 4 max) for the actual "
            "measurement application. Reject wrong measurement disciplines (e.g., never select "
            "a level probe for a pressure+temperature RFQ, never select a valve positioner for "
            "a BTU audit, never select a panel display as a primary flowmeter). "
            'Return strict JSON: {"selected_codes": ["CODE1", ...], "engineering_note": "..."}'
        )
        user = (
            f"Project: {project_name}\n"
            f"Redacted Technical Requirements:\n{redacted_requirements}\n\n"
            f"Candidate Datasheets:\n{catalog_lines}\n\n"
            "Select the 1 to 4 best-fit product codes from the candidate list above."
        )
        result = self.llm.chat_json(system, user)
        selected = result.get("selected_codes") if isinstance(result, dict) else None
        if not isinstance(selected, list) or not selected:
            return candidates

        wanted = {str(c).strip() for c in selected}
        curated = [m for m in candidates if m.product_code in wanted]
        if curated:
            logger.info(
                "Layer 2 LLM BOM curator narrowed %d -> %d SKU(s): %s",
                len(candidates),
                len(curated),
                [m.product_code for m in curated],
            )
            return curated
        return candidates

    def run(self, request: QuoteRequest) -> DraftQuoteResponse:
        quote_id = self._new_quote_id()
        redacted_requirements = self.ontology.redact_internal_commercial_text(
            request.requirements_text
        )
        context: dict[str, Any] = {
            "quote_id": quote_id,
            "requirements_text": request.requirements_text,
            "quantity_hint": request.quantity_hint,
            "customer_name": request.customer_name,
            "project_name": request.project_name,
            "include_pricing": request.include_pricing,
            "is_special_project_discount": request.is_special_project_discount,
            "metadata": {
                "engine": "hermes" if self.settings.hermes_enabled else "sequential",
                "llm_provider": self.settings.active_llm_provider,
                "llm_model": self.settings.active_llm_model,
            },
        }

        # Phase A0: Intake (redact any internal margin/discount notes BEFORE calling LLM intake!)
        logger.info("Running agent: %s", self.intake.name)
        intake_context = {
            **context,
            "requirements_text": redacted_requirements,
        }
        context.update(self.intake.run(intake_context))

        # Phase A1: Pre-RAG Physics & System-Component Query Expansion → RAG retrieval
        expanded_rag_terms = self.ontology.expand_rag_query(
            request, context["structured_requirements"]
        )
        context["expanded_rag_terms"] = expanded_rag_terms
        if expanded_rag_terms:
            logger.info("Pre-RAG physics expansion terms: %s", expanded_rag_terms)

        logger.info("Running agent: %s", self.matching.name)
        context.update(self.matching.run(context))

        # Phase A2a: Layer 1 Deterministic Instrumentation Discipline Filter
        raw_matches = context.get("matched_products", [])
        discipline_matches, _off_category = self.ontology.filter_by_instrument_discipline(
            request, raw_matches
        )

        # Phase A2b: Pre-Pricing Physics Quarantine (remove physically invalid SKUs before costing!)
        surviving_matches, excluded_matches, physics_alerts, cross_principal_note = (
            self.ontology.quarantine_physics_excluded_matches(
                request.requirements_text, discipline_matches
            )
        )

        # Phase A2c: Layer 2 Tier-1 LLM Engineering BOM Curation (redacted Tier-1 text only!)
        surviving_matches = self._curate_bom_with_llm(
            redacted_requirements=redacted_requirements,
            project_name=request.project_name,
            candidates=surviving_matches,
        )

        context["matched_products"] = surviving_matches
        context["rag_context"] = self.rag.format_context_for_llm(surviving_matches)

        # Phase A3: Deterministic local pricing (only on surviving, physically valid SKUs)
        logger.info("Running agent: %s", self.pricing_agent.name)
        context.update(self.pricing_agent.run(context))

        # Phase B: Deterministic SI-OS Ontology evaluation (routing, gates, sizing, co-funding, cross-sell)
        internal_costing: dict[str, Any] = context.get("internal_costing", {})
        governance_report = self.ontology.evaluate_governance(
            request=request,
            structured_req=context["structured_requirements"],
            matched_products=surviving_matches,
            internal_costing=internal_costing,
            excluded_products=excluded_matches,
            precomputed_physics=(physics_alerts, cross_principal_note),
            expanded_rag_terms=expanded_rag_terms,
        )
        ontology_guidance = self.ontology.format_tier1_guidance_for_agents(governance_report)

        # Phase C: HARD TIER 2/3 DATA ISOLATION BARRIER before external LLM agents
        llm_safe_context = self.ontology.sanitize_context_for_llm(context)
        llm_safe_context["ontology_guidance"] = ontology_guidance

        for agent in (self.design, self.proposal):
            logger.info("Running LLM-isolated agent: %s", agent.name)
            updates = agent.run(llm_safe_context)
            llm_safe_context.update(updates)
            context[agent.name] = updates

        # Re-attach internal-only costing metrics to response metadata ONLY if NOT Tier 3 restricted
        response_metadata = {
            **context.get("metadata", {}),
            "quote_id": quote_id,
            "routing_department": governance_report.routing_department,
            "required_gp_floor_pct": governance_report.required_gp_floor_pct,
            "sizing_authority": governance_report.sizing_authority,
            "release_blocked": governance_report.release_blocked,
            "llm_cost_isolation_enforced": True,
        }
        if governance_report.data_tier != "Tier_3_Restricted_Executive":
            if internal_costing.get("quote_gross_margin_pct") is not None:
                response_metadata["quote_gross_margin_pct"] = internal_costing[
                    "quote_gross_margin_pct"
                ]

        response = DraftQuoteResponse(
            quote_id=quote_id,
            structured_requirements=context["structured_requirements"],
            matched_products=context.get("matched_products", []),
            line_items=context.get("line_items", []),
            solution_summary=llm_safe_context.get("solution_summary", ""),
            proposal_draft=llm_safe_context.get("proposal_draft", ""),
            subtotal=context.get("subtotal"),
            currency=context.get("currency", "SGD"),
            pdf_path=None,
            internal_review_pdf_path=None,
            costing_excel_path=None,
            customer_ai_disclosure_applied=bool(request.requires_customer_ai_disclosure),
            governance_report=governance_report,
            verification_scorecard=None,
            metadata=response_metadata,
        )

        # Phase D: Automated VER-01..VER-05 Verification Scorecard
        response.verification_scorecard = self.verifier.evaluate(
            response=response,
            request=request,
            internal_costing=internal_costing,
        )

        # Phase E1: Generate clean Customer-Ready Draft PDF + separate Internal Review Sheet PDF
        if request.generate_pdf:
            from app.services.pdf_proposal import (
                generate_internal_review_pdf,
                generate_proposal_pdf,
            )

            customer_pdf = generate_proposal_pdf(
                self.settings,
                response,
                request.customer_name,
                request.project_name,
            )
            internal_pdf = generate_internal_review_pdf(
                self.settings,
                response,
                request.customer_name,
                request.project_name,
            )
            response.pdf_path = str(customer_pdf)
            response.internal_review_pdf_path = str(internal_pdf)

        # Phase E2: Local Tier-2/3 Excel Workflows (Costing sheet + RFQ-Reg + Quotation-List)
        if self.excel_workflows is not None and request.generate_excel_costing:
            try:
                costing_path = self.excel_workflows.generate_costing_workbook(request, response)
                response.costing_excel_path = str(costing_path)
                self.excel_workflows.append_rfq_register(request, response)
                self.excel_workflows.append_quotation_register(request, response)
            except OSError as exc:
                logger.warning("Excel workflow generation skipped due to I/O error: %s", exc)

        # Phase F: Append Tier-safe audit row to persistent CSV audit log
        if self.audit_log is not None:
            self.audit_log.log_quote_run(request, response)

        return response
