"""Run all 5 Day 3 Golden Benchmark RFQs live against local datasheets and save artifacts.

Saves 10 PDFs (5 Customer-Ready Draft PDFs + 5 Internal SI-OS Review Sheet PDFs),
a Markdown summary report under ``data/proposals/golden_benchmarks/``, and records
all 5 runs into ``data/quote_audit_log.csv``.

Usage:
    python3 scripts/run_golden_benchmarks.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from agents.orchestrator import QuoteOrchestrator
from app.core.config import Settings
from app.models.schemas import QuoteRequest
from app.services.audit_log import AuditLogService
from app.services.rag import RAGService

BENCHMARK_RFQS: list[tuple[str, QuoteRequest]] = [
    (
        "RFQ1_Google_DC_Coolant_System",
        QuoteRequest(
            customer_name="Google Data Centre EPC",
            project_name="RFQ1_Google_JI_DC_Coolant_System",
            requirements_text=(
                "For the new Google datacentre project on Jurong Island, we need a complete "
                "coolant flowmetering system including control valves, flow computers, and "
                "facilities for coolant chemical analysis. Technical details are not confirmed yet: "
                "it is a new coolant product which has low conductivity and might be rather viscous, "
                "located just before the pumping station."
            ),
            quantity_hint=2,
            generate_pdf=True,
        ),
    ),
    (
        "RFQ2_Multivariable_Transmitter_Std",
        QuoteRequest(
            customer_name="Jurong Utilities Pte Ltd",
            project_name="RFQ2_Multivariable_Transmitter",
            requirements_text=(
                "Supply 2x multi-variable transmitter (pressure + temperature), 0-16 bar, "
                "0-120 degC, 4-20mA HART, Ex Zone 2, accuracy 0.1% for utility line."
            ),
            quantity_hint=2,
            outdoor_sales_briefed=True,
            project_stage="Repeat_Spare",
            price_sensitivity="Balanced",
            generate_pdf=True,
        ),
    ),
    (
        "RFQ3_Universal_Terminal_Special_Discount",
        QuoteRequest(
            customer_name="Universal Terminal",
            project_name="RFQ3_Universal_Terminal_10_Tanks",
            requirements_text=(
                "Universal Terminal expansion of 10 tanks for tank gauging system. "
                "GP is already only 10% for Gauging but Customer wants further 5% discount "
                "to issue PO tomorrow. Need GM to call Emerson to share the load."
            ),
            quantity_hint=10,
            is_special_project_discount=True,
            current_gp_pct=10.0,
            requested_additional_discount_pct=5.0,
            principal_to_negotiate="Emerson",
            outdoor_sales_briefed=True,
            project_stage="Active_Tender",
            price_sensitivity="High_Competitive",
            generate_pdf=True,
        ),
    ),
    (
        "RFQ4_Ammonia_Variable_Quality",
        QuoteRequest(
            customer_name="Jurong Island Green Fuels Consortium",
            project_name="RFQ4_JI_Ammonia_Variable_Quality",
            requirements_text=(
                "Custody transfer system and SIL 2 tank gauging package for anhydrous ammonia "
                "bunkering terminal on Jurong Island. Note that the supply quality of ammonia "
                "would vary slightly from time to time."
            ),
            quantity_hint=4,
            generate_pdf=True,
        ),
    ),
    (
        "RFQ5_DC_BTU_Audit_Std_Change",
        QuoteRequest(
            customer_name="Singapore Hyperscale DC Operator",
            project_name="RFQ5_DC_BTU_Audit_Std_Change",
            requirements_text=(
                "Chilled-water BTU thermal verification audit and Contrec flow computer review "
                "for our data centre. Please note there are some changes in how the BTU is "
                "calculated by the industry standards organization."
            ),
            quantity_hint=1,
            generate_pdf=True,
        ),
    ),
]


def main() -> None:
    out_dir = PROJECT_ROOT / "data" / "proposals" / "golden_benchmarks"
    out_dir.mkdir(parents=True, exist_ok=True)
    # Clean older benchmark PDFs so folder stays crisp with exactly the latest 10 PDFs
    for old in out_dir.glob("*.pdf"):
        old.unlink()

    settings = Settings(hermes_enabled=False, proposals_dir=out_dir)
    print(f"Active LLM: {settings.active_llm_provider} / {settings.active_llm_model} (live={settings.llm_available})")
    rag = RAGService(settings)
    audit = AuditLogService()
    orchestrator = QuoteOrchestrator(settings=settings, rag=rag, audit_log=audit)

    results: list[dict] = []
    for label, req in BENCHMARK_RFQS:
        res = orchestrator.run(req)
        gov = res.governance_report
        ver = res.verification_scorecard
        assert gov is not None and ver is not None
        row = {
            "label": label,
            "quote_id": res.quote_id,
            "llm_provider": settings.active_llm_provider,
            "llm_model": settings.active_llm_model,
            "routing_department": gov.routing_department,
            "gp_floor_pct": gov.required_gp_floor_pct,
            "data_tier": gov.data_tier,
            "sizing_authority": gov.sizing_authority,
            "release_blocked": gov.release_blocked,
            "catalog_gap": gov.catalog_gap_alert,
            "physics_alerts": [a.rule_id for a in gov.physics_alerts],
            "quarantined_skus": [p.product_code for p in gov.excluded_products],
            "gm_gates": [g.gate_id for g in gov.gm_approval_triggers],
            "system_components": gov.system_scope_components,
            "cofunding_action": gov.principal_cofunding_action,
            "top_matches": [
                {"code": m.product_code, "brand": m.brand, "category": m.category, "source": m.source_file}
                for m in res.matched_products
            ],
            "ver_overall": ver.overall_status,
            "ver_score": f"{ver.passed_count}/{ver.total_count}",
            "ver_checks": [c.model_dump() for c in ver.checks],
            "customer_pdf": res.pdf_path,
            "internal_pdf": res.internal_review_pdf_path,
        }
        results.append(row)
        print(
            f"[{label}] quote_id={res.quote_id} | dept={gov.routing_department} | "
            f"sizing={gov.sizing_authority} | ver={ver.overall_status} ({ver.passed_count}/{ver.total_count}) | "
            f"matches={[(m.product_code, m.category) for m in res.matched_products]}"
        )

    json_path = out_dir / "benchmark_results.json"
    json_path.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(f"\nSaved {len(results) * 2} PDFs + summary JSON to: {out_dir}")


if __name__ == "__main__":
    main()
