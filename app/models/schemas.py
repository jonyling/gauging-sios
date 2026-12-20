"""Pydantic models for API request/response contracts."""

from typing import Any

from pydantic import BaseModel, Field


class QuoteRequest(BaseModel):
    """Customer requirements submitted from Streamlit or external clients."""

    customer_name: str = Field(default="Customer", description="End customer name")
    project_name: str = Field(default="Project", description="Project or RFQ title")
    requirements_text: str = Field(
        ...,
        min_length=10,
        description="Free-text RFQ: instruments, ranges, area classification, qty, etc.",
    )
    quantity_hint: int = Field(default=1, ge=1)
    include_pricing: bool = Field(default=True)
    generate_pdf: bool = Field(default=False)

    # --- SI-OS Ontology context fields (optional for backward compatibility) ---
    industry_vertical: str = Field(
        default="Unknown",
        description="e.g., Data_Centre, Oil_Gas_Terminal, Petrochemical, Marine_FPSO, Green_Fuels",
    )
    outdoor_sales_briefed: bool = Field(
        default=False,
        description="Whether Outdoor Sales has supplied commercial/competitive context",
    )
    project_stage: str = Field(
        default="Unknown",
        description="Budgetary | Active_Tender | Urgent_Replacement | Repeat_Spare | Unknown",
    )
    price_sensitivity: str = Field(
        default="Unknown",
        description="High_Competitive | Balanced | Spec_Driven | Unknown",
    )
    is_systems_project: bool | None = Field(
        default=None,
        description="Explicit override for Systems Project routing (auto-detected if None)",
    )
    is_special_project_discount: bool = Field(
        default=False,
        description="True when special principal discounts/rates apply (Tier 3 + GM approval)",
    )
    current_gp_pct: float | None = Field(
        default=None,
        description="Optional internal current GP% before extra customer discount (Tier 3 restricted)",
    )
    requested_additional_discount_pct: float | None = Field(
        default=None,
        description="Optional extra discount % requested by customer (triggers principal load-sharing check)",
    )
    principal_to_negotiate: str | None = Field(
        default=None,
        description="Optional principal name for GM co-funding / special price negotiation (e.g., Emerson)",
    )
    requires_customer_ai_disclosure: bool = Field(
        default=False,
        description="Option C AI Disclosure: set True by GM/Outdoor Sales only when client tender/NDA requires disclosure",
    )
    generate_excel_costing: bool = Field(
        default=True,
        description="Generate local Tier-2/3 Costing_Customer_YYYYMMDD.xlsx and update RFQ/Quotation registers",
    )


class StructuredRequirements(BaseModel):
    """Output from Requirements Intake Agent."""

    instrument_types: list[str] = Field(default_factory=list)
    measurement_parameters: list[str] = Field(default_factory=list)
    process_conditions: list[str] = Field(default_factory=list)
    hazardous_area: str | None = None
    quantity: int = 1
    notes: str = ""
    raw_summary: str = ""


class ProductMatch(BaseModel):
    """A datasheet-backed product candidate."""

    product_code: str
    title: str
    brand: str = ""
    category: str = ""
    relevance_score: float = 0.0
    excerpt: str = ""
    source_file: str = ""


class QuoteLineItem(BaseModel):
    product_code: str
    description: str
    quantity: int = 1
    unit_price: float | None = None  # customer sell price when margin columns present
    list_price: float | None = None
    cost_price: float | None = None
    gross_margin_pct: float | None = None
    line_total: float | None = None
    currency: str = "SGD"


class CrossSellOpportunity(BaseModel):
    """Strategic upsell/cross-sell recommendation detected from Ontology Solution Pillars."""

    pillar_id: str
    pillar_name: str
    leveraged_moats: list[str] = Field(default_factory=list)
    recommended_addon: str
    commercial_models: list[str] = Field(default_factory=list)


class PhysicsGuardrailAlert(BaseModel):
    """Engineering physics or standards warning preventing invalid or biased AI selection."""

    rule_id: str
    title: str
    severity: str = "WARNING"  # WARNING | CRITICAL
    message: str
    excluded_technologies: list[str] = Field(default_factory=list)
    recommended_technologies: list[str] = Field(default_factory=list)
    flagged_product_codes: list[str] = Field(default_factory=list)


class ApprovalGateTrigger(BaseModel):
    """Mandatory human governance gate triggered by deterministic ontology rules."""

    gate_id: str
    name: str
    approver_role: str = "General_Manager"
    reason: str


class VerificationCheckResult(BaseModel):
    """Result of one executable VER-01..VER-05 audit check."""

    check_id: str
    title: str
    status: str = "PASS"  # PASS | WARN | FAIL
    materiality: str = "HIGH"  # HIGH | MEDIUM | LOW
    detail: str


class VerificationScorecard(BaseModel):
    """Automated Day 3 eval-audit scorecard attached to every quote run."""

    overall_status: str = "PASS"  # PASS | PASS_WITH_WARNINGS | FAIL
    passed_count: int = 0
    total_count: int = 5
    high_materiality_failures: int = 0
    checks: list[VerificationCheckResult] = Field(default_factory=list)


class OntologyGovernanceReport(BaseModel):
    """Deterministic SI-OS Ontology evaluation attached to every quote run."""

    routing_department: str = "Indoor Sales"
    is_systems_project: bool = False
    required_gp_floor_pct: float = 25.0
    data_tier: str = "Tier_2_Internal_Operational"
    llm_cost_isolation_enforced: bool = True
    context_status: str = "Complete"
    sizing_authority: str = "GA_Engineering_Sizing"  # GA_Engineering_Sizing | Principal_Confirmation_Recommended
    sizing_authority_reason: str = (
        "G&A Engineering is trained to handle standard instrument sizing directly."
    )
    principal_cofunding_action: str | None = None
    system_scope_components: list[str] = Field(default_factory=list)
    expanded_rag_terms: list[str] = Field(default_factory=list)
    outdoor_sales_brief_card: list[str] = Field(default_factory=list)
    engineering_clarifications: list[str] = Field(default_factory=list)
    physics_alerts: list[PhysicsGuardrailAlert] = Field(default_factory=list)
    excluded_products: list[ProductMatch] = Field(default_factory=list)
    catalog_gap_alert: str | None = None
    cross_principal_note: str = ""
    cross_sell_opportunities: list[CrossSellOpportunity] = Field(default_factory=list)
    leveraged_moats: list[str] = Field(default_factory=list)
    gm_approval_triggers: list[ApprovalGateTrigger] = Field(default_factory=list)
    release_blocked: bool = False
    pdf_watermark: str | None = None


class DraftQuoteResponse(BaseModel):
    """End-to-end pipeline result for the UI."""

    quote_id: str = ""
    structured_requirements: StructuredRequirements
    matched_products: list[ProductMatch]
    line_items: list[QuoteLineItem]
    solution_summary: str
    proposal_draft: str
    subtotal: float | None = None
    currency: str = "SGD"
    pdf_path: str | None = None
    internal_review_pdf_path: str | None = None
    costing_excel_path: str | None = None
    customer_ai_disclosure_applied: bool = False
    governance_report: OntologyGovernanceReport | None = None
    verification_scorecard: VerificationScorecard | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class HumanSignoffRequest(BaseModel):
    """Record GM / Project Lead sign-off decision into the persistent audit log."""

    quote_id: str = Field(..., min_length=3)
    decision: str = Field(
        ...,
        description="APPROVED | APPROVED_WITH_CONDITIONS | REJECTED | ESCALATED_TO_PRINCIPAL",
    )
    signed_off_by: str = Field(..., min_length=2, description="e.g., General Manager")
    notes: str = Field(default="", description="Decision rationale or principal co-funding outcome")


class HealthResponse(BaseModel):
    status: str
    llm_configured: bool
    llm_provider: str = "None (Offline Fallback)"
    llm_model: str = "offline-template"
    hermes_enabled: bool
    datasheet_count: int
    price_list_count: int
    rag_index_stale: bool = False
    rag_chunks_indexed: int = 0
