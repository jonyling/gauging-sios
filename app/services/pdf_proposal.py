"""Generate clean Customer-Ready Proposal PDFs and separate Internal SI-OS Review Sheets."""

from __future__ import annotations

import re
from datetime import datetime
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from app.core.config import Settings
from app.models.schemas import DraftQuoteResponse

_BOLD_RE = re.compile(r"\*\*(.+?)\*\*")
_CODE_RE = re.compile(r"`([^`]+)`")
_LATEX_INLINE_RE = re.compile(r"\$([^$\n]{1,60})\$")

CUSTOMER_AI_DISCLOSURE_FOOTER = (
    "Disclosure: Internal engineering decision-support software was used to assist "
    "document preparation; all technical selections, sizing, and commercial terms have "
    "been reviewed and approved by Gauging & Automation Pte Ltd engineering personnel."
)


def _clean_latex_expr(expr: str) -> str:
    """Convert common LLM LaTeX physics/chemistry fragments to crisp plain Unicode."""
    s = expr
    replacements = (
        (r"\ge", ">="),
        (r"\le", "<="),
        (r"\Delta", "d"),
        (r"\mu", "u"),
        (r"\,", " "),
        (r"\text{", ""),
        ("}", ""),
        ("NH_3", "NH3"),
        ("c_p", "cp"),
        ("m^3", "m3"),
    )
    for src, dst in replacements:
        s = s.replace(src, dst)
    s = s.replace("_", "").replace("^", "")
    return re.sub(r"\s+", " ", s).strip()


def _safe_inline_markup(text: str) -> str:
    """Clean LaTeX fragments, escape XML entities, and convert simple Markdown bold/code."""
    cleaned = _LATEX_INLINE_RE.sub(lambda m: _clean_latex_expr(m.group(1)), text)
    escaped = escape(cleaned)
    escaped = _BOLD_RE.sub(r"<b>\1</b>", escaped)
    escaped = _CODE_RE.sub(r'<font name="Courier">\1</font>', escaped)
    return escaped


def _markdown_to_flowables(text: str, styles) -> list:
    """Convert Markdown headings, bullets, and paragraphs into clean ReportLab flowables."""
    h2 = ParagraphStyle(
        "GAHeading2",
        parent=styles["Heading2"],
        fontSize=11.5,
        leading=15,
        textColor=colors.HexColor("#1a365d"),
        spaceBefore=8,
        spaceAfter=4,
    )
    h3 = ParagraphStyle(
        "GAHeading3",
        parent=styles["Heading3"],
        fontSize=10.5,
        leading=14,
        textColor=colors.HexColor("#2c5282"),
        spaceBefore=6,
        spaceAfter=3,
    )
    body = ParagraphStyle(
        "GABody",
        parent=styles["Normal"],
        fontSize=9.5,
        leading=13.5,
        spaceAfter=4,
    )
    bullet = ParagraphStyle(
        "GABullet",
        parent=body,
        leftIndent=14,
        firstLineIndent=-8,
        spaceAfter=3,
    )

    flowables: list = []
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            flowables.append(Spacer(1, 0.14 * cm))
            continue
        if line.startswith("### "):
            flowables.append(Paragraph(_safe_inline_markup(line[4:].strip()), h3))
        elif line.startswith("## "):
            flowables.append(Paragraph(_safe_inline_markup(line[3:].strip()), h2))
        elif line.startswith("# "):
            flowables.append(Paragraph(_safe_inline_markup(line[2:].strip()), h2))
        elif line.startswith("- ") or line.startswith("* "):
            flowables.append(Paragraph(f"&bull; {_safe_inline_markup(line[2:].strip())}", bullet))
        else:
            flowables.append(Paragraph(_safe_inline_markup(line), body))
    return flowables


def generate_proposal_pdf(
    settings: Settings,
    quote: DraftQuoteResponse,
    customer_name: str,
    project_name: str,
) -> Path:
    """Generate the clean Customer-Ready Draft Proposal PDF (Tier-1 customer-safe ONLY)."""
    settings.proposals_dir.mkdir(parents=True, exist_ok=True)
    safe_name = "".join(c if c.isalnum() or c in "-_" else "_" for c in project_name)[:40]
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    token = (quote.quote_id.split("-")[-1] if quote.quote_id else "DRAFT")[:6]
    out_path = settings.proposals_dir / f"proposal_{safe_name}_{stamp}_{token}.pdf"

    doc = SimpleDocTemplate(str(out_path), pagesize=A4, topMargin=1.8 * cm, bottomMargin=1.8 * cm)
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "GATitle",
        parent=styles["Heading1"],
        fontSize=15,
        textColor=colors.HexColor("#1a365d"),
        spaceAfter=4,
    )
    body = ParagraphStyle("GABodyBase", parent=styles["Normal"], fontSize=9.5, leading=13.5)
    cell_style = ParagraphStyle("GACell", parent=styles["Normal"], fontSize=8.5, leading=11)

    story: list = []
    gov = quote.governance_report
    if gov and gov.release_blocked:
        draft_banner = ParagraphStyle(
            "CustomerDraftBanner",
            parent=styles["Normal"],
            fontSize=9.5,
            textColor=colors.white,
            backColor=colors.HexColor("#9b2c2c"),
            borderPadding=6,
            leading=13,
        )
        story.append(
            Paragraph(
                "<b>DRAFT PROPOSAL — SUBJECT TO TECHNICAL &amp; COMMERCIAL CONFIRMATION</b>",
                draft_banner,
            )
        )
        story.append(Spacer(1, 0.35 * cm))

    story.extend(
        [
            Paragraph(_safe_inline_markup(settings.company_name), title_style),
            Paragraph(_safe_inline_markup(f"Website: {settings.company_website}"), body),
            Spacer(1, 0.35 * cm),
            Paragraph(f"<b>Quote Ref:</b> {_safe_inline_markup(quote.quote_id or 'DRAFT')}", body),
            Paragraph(f"<b>Proposal:</b> {_safe_inline_markup(project_name)}", body),
            Paragraph(f"<b>Customer:</b> {_safe_inline_markup(customer_name)}", body),
            Paragraph(f"<b>Date:</b> {datetime.now():%d %B %Y}", body),
            Spacer(1, 0.4 * cm),
            Paragraph("<b>Bill of Materials (Indicative Customer Sell Pricing)</b>", styles["Heading2"]),
        ]
    )

    table_data: list[list] = [["Code", "Description", "Qty", f"Unit ({quote.currency})", "Line Total"]]
    has_catalog_gap = bool(gov and gov.catalog_gap_alert)
    if has_catalog_gap:
        sizing_note = (
            "Pending Principal Sizing Confirmation (Novel / Low-Confidence Condition)"
            if gov and gov.sizing_authority == "Principal_Confirmation_Recommended"
            else "Pending G&A Engineering Sizing"
        )
        table_data.append(
            [
                Paragraph("<b>TBD</b>", cell_style),
                Paragraph(
                    _safe_inline_markup(f"Primary Measurement Instrument — {sizing_note}"),
                    cell_style,
                ),
                str(quote.structured_requirements.quantity),
                "TBD",
                "TBD",
            ]
        )

    for item in quote.line_items:
        desc = item.description
        if has_catalog_gap:
            desc = f"[Supporting Accessory / Display Only] {desc}"
        table_data.append(
            [
                Paragraph(_safe_inline_markup(item.product_code), cell_style),
                Paragraph(_safe_inline_markup(desc[:95]), cell_style),
                str(item.quantity),
                f"{item.unit_price:,.2f}" if item.unit_price is not None else "TBD",
                f"{item.line_total:,.2f}" if item.line_total is not None else "TBD",
            ]
        )
    if quote.subtotal is not None and not has_catalog_gap:
        table_data.append(["", "", "", "Subtotal", f"{quote.subtotal:,.2f} {quote.currency}"])

    table = Table(table_data, colWidths=[3.0 * cm, 7.6 * cm, 1.3 * cm, 2.5 * cm, 2.6 * cm])
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1a365d")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.whitesmoke),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#cbd5e0")),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f7fafc")]),
            ]
        )
    )
    story.append(table)
    story.append(Spacer(1, 0.45 * cm))
    story.append(Paragraph("<b>Proposal Narrative &amp; Technical Scope</b>", styles["Heading2"]))
    story.extend(_markdown_to_flowables(quote.proposal_draft, styles))

    if quote.customer_ai_disclosure_applied:
        story.append(Spacer(1, 0.35 * cm))
        disc_style = ParagraphStyle(
            "AIDisclosureFooter",
            parent=styles["Normal"],
            fontSize=8,
            leading=11,
            textColor=colors.HexColor("#4a5568"),
            borderColor=colors.HexColor("#cbd5e0"),
            borderWidth=0.5,
            borderPadding=5,
        )
        story.append(Paragraph(_safe_inline_markup(CUSTOMER_AI_DISCLOSURE_FOOTER), disc_style))

    doc.build(story)
    return out_path


def generate_internal_review_pdf(
    settings: Settings,
    quote: DraftQuoteResponse,
    customer_name: str,
    project_name: str,
) -> Path:
    """Generate the separate Internal SI-OS Governance & Sales Review Sheet PDF (NEVER send to customer)."""
    settings.proposals_dir.mkdir(parents=True, exist_ok=True)
    safe_name = "".join(c if c.isalnum() or c in "-_" else "_" for c in project_name)[:40]
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    token = (quote.quote_id.split("-")[-1] if quote.quote_id else "DRAFT")[:6]
    out_path = settings.proposals_dir / f"internal_review_{safe_name}_{stamp}_{token}.pdf"

    doc = SimpleDocTemplate(str(out_path), pagesize=A4, topMargin=1.6 * cm, bottomMargin=1.6 * cm)
    styles = getSampleStyleSheet()
    banner_style = ParagraphStyle(
        "InternalBanner",
        parent=styles["Normal"],
        fontSize=10,
        textColor=colors.white,
        backColor=colors.HexColor("#9b2c2c"),
        borderPadding=6,
        leading=13,
    )
    h2 = ParagraphStyle(
        "IntH2",
        parent=styles["Heading2"],
        fontSize=11.5,
        textColor=colors.HexColor("#1a365d"),
        spaceBefore=8,
        spaceAfter=4,
    )
    body = ParagraphStyle("IntBody", parent=styles["Normal"], fontSize=9, leading=13)
    cell = ParagraphStyle("IntCell", parent=styles["Normal"], fontSize=8.5, leading=11)

    gov = quote.governance_report
    ver = quote.verification_scorecard

    story: list = [
        Paragraph(
            "<b>INTERNAL ONLY — DO NOT SEND TO CUSTOMER · SI-OS GOVERNANCE &amp; SALES REVIEW SHEET</b>",
            banner_style,
        ),
        Spacer(1, 0.35 * cm),
        Paragraph(
            f"<b>Quote ID:</b> {_safe_inline_markup(quote.quote_id or 'N/A')} &nbsp;|&nbsp; "
            f"<b>Customer:</b> {_safe_inline_markup(customer_name)} &nbsp;|&nbsp; "
            f"<b>Project:</b> {_safe_inline_markup(project_name)}",
            body,
        ),
        Spacer(1, 0.25 * cm),
    ]

    if gov:
        summary_rows = [
            ["Governance Control", "Evaluated Value"],
            ["Routing Department", gov.routing_department],
            ["Required GP Floor", f">= {gov.required_gp_floor_pct:.1f}%"],
            ["Data Classification Tier", gov.data_tier],
            ["LLM Cost Isolation", "ENFORCED" if gov.llm_cost_isolation_enforced else "NOT ENFORCED"],
            ["Sizing Authority", f"{gov.sizing_authority} — {gov.sizing_authority_reason}"],
            ["Context Status", gov.context_status],
            ["Release Status", "BLOCKED (Draft Only)" if gov.release_blocked else "CLEAR TO SEND"],
            ["Verified G&A Moats", ", ".join(gov.leveraged_moats) or "None"],
        ]
        t_rows = [
            [Paragraph(f"<b>{_safe_inline_markup(r[0])}</b>", cell), Paragraph(_safe_inline_markup(r[1]), cell)]
            if i > 0
            else r
            for i, r in enumerate(summary_rows)
        ]
        summary_table = Table(t_rows, colWidths=[4.8 * cm, 12.2 * cm])
        summary_table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2d3748")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.whitesmoke),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#cbd5e0")),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f7fafc")]),
                ]
            )
        )
        story.append(summary_table)

        if gov.principal_cofunding_action:
            story.append(Spacer(1, 0.3 * cm))
            cofund_style = ParagraphStyle(
                "CofundBox",
                parent=body,
                backColor=colors.HexColor("#fff5f5"),
                borderColor=colors.HexColor("#c53030"),
                borderWidth=1,
                borderPadding=6,
            )
            story.append(Paragraph("<b>URGENT EXECUTIVE ACTION — PRINCIPAL CO-FUNDING</b>", h2))
            story.append(Paragraph(_safe_inline_markup(gov.principal_cofunding_action), cofund_style))

        if gov.gm_approval_triggers:
            story.append(Paragraph("Mandatory GM Approval Gates", h2))
            for g in gov.gm_approval_triggers:
                story.append(
                    Paragraph(
                        f"&bull; <b>{_safe_inline_markup(g.gate_id)} — {_safe_inline_markup(g.name)}:</b> "
                        f"{_safe_inline_markup(g.reason)}",
                        body,
                    )
                )

        if gov.physics_alerts or gov.excluded_products or gov.catalog_gap_alert:
            story.append(Paragraph("Engineering Physics, Standards &amp; Quarantine Alerts", h2))
            if gov.catalog_gap_alert:
                story.append(Paragraph(f"&bull; <b>CATALOG GAP:</b> {_safe_inline_markup(gov.catalog_gap_alert)}", body))
            if gov.excluded_products:
                ex = ", ".join(f"{p.product_code} ({p.title})" for p in gov.excluded_products)
                story.append(Paragraph(f"&bull; <b>Quarantined SKUs:</b> {_safe_inline_markup(ex)}", body))
            for a in gov.physics_alerts:
                story.append(
                    Paragraph(
                        f"&bull; <b>[{_safe_inline_markup(a.severity)}] {_safe_inline_markup(a.rule_id)} — "
                        f"{_safe_inline_markup(a.title)}:</b> {_safe_inline_markup(a.message)}",
                        body,
                    )
                )

        if gov.system_scope_components:
            story.append(Paragraph("Balance-of-System Integration &amp; Buy-Out Scope", h2))
            for comp in gov.system_scope_components:
                story.append(Paragraph(f"&bull; {_safe_inline_markup(comp)}", body))

        if gov.outdoor_sales_brief_card:
            story.append(Paragraph(f"Outdoor Sales Brief Card ({len(gov.outdoor_sales_brief_card)} Questions)", h2))
            for idx, q in enumerate(gov.outdoor_sales_brief_card, 1):
                story.append(Paragraph(f"{idx}. {_safe_inline_markup(q)}", body))

        if gov.engineering_clarifications:
            story.append(Paragraph(f"Engineering Clarifications ({len(gov.engineering_clarifications)} Items)", h2))
            for idx, q in enumerate(gov.engineering_clarifications, 1):
                story.append(Paragraph(f"{idx}. {_safe_inline_markup(q)}", body))

        if gov.cross_sell_opportunities:
            story.append(Paragraph("Strategic Cross-Sell &amp; Upsell Opportunities", h2))
            for op in gov.cross_sell_opportunities:
                story.append(
                    Paragraph(
                        f"&bull; <b>{_safe_inline_markup(op.pillar_name)}</b> "
                        f"({_safe_inline_markup(', '.join(op.commercial_models))}): "
                        f"{_safe_inline_markup(op.recommended_addon)}",
                        body,
                    )
                )

    if ver:
        story.append(Paragraph(f"Automated Verification Scorecard ({ver.passed_count}/{ver.total_count} PASS — {ver.overall_status})", h2))
        v_rows = [["Check", "Materiality", "Status", "Audit Finding"]]
        for c in ver.checks:
            v_rows.append(
                [
                    Paragraph(f"<b>{_safe_inline_markup(c.check_id)}</b>", cell),
                    Paragraph(_safe_inline_markup(c.materiality), cell),
                    Paragraph(f"<b>{_safe_inline_markup(c.status)}</b>", cell),
                    Paragraph(_safe_inline_markup(c.detail), cell),
                ]
            )
        v_table = Table(v_rows, colWidths=[2.2 * cm, 2.3 * cm, 2.0 * cm, 10.5 * cm])
        v_table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1a365d")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.whitesmoke),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#cbd5e0")),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ]
            )
        )
        story.append(v_table)

    story.append(Spacer(1, 0.45 * cm))
    story.append(
        Paragraph(
            "<b>Human Sign-Off Record:</b> Approver: _____________________ &nbsp;&nbsp; "
            "Decision: [ ] Approved &nbsp; [ ] Conditional &nbsp; [ ] Rejected &nbsp;&nbsp; Date: ____________",
            body,
        )
    )

    doc.build(story)
    return out_path
