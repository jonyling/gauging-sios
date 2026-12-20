"""Day 3 Automated Eval-Audit Loop & 5-RFQ Golden Benchmark Suite.

Verifies all 5 user-defined real-world G&A RFQ benchmarks end-to-end:
  1. Google Jurong Island DC Coolant Flowmetering System (with control valves,
     flow computers & coolant chemical analysis) -> Pre-RAG physics expansion
     pulls Coriolis/Oval Wheel + Flow Computer, flags balance-of-system buy-out,
     enforces Systems >= 50% GP & Principal Confirmation on novel coolant.
  2. Standard Catalog Supply: Multi-Variable Transmitter (Pressure + Temperature)
     -> Routes to Indoor Sales (>= 25% GP), G&A Engineering Sizing directly
     (no principal sizing delay), clears cleanly when context + margin OK.
  3. Special Project Discount: Universal Terminal 10-Tank Expansion (Tank Gauging
     System; GP 10%, customer wants further 5% discount for PO tomorrow -> GM
     must call Emerson to share the load) -> Tier 3 Restricted, GATE-COMM-PRINCIPAL-COFUND,
     ZERO leakage of 10% GP / 5% discount / Emerson load-sharing in LLM prompts OR
     Customer PDF, while fully captured in separate Internal Review Sheet PDF.
  4. Jurong Island Ammonia Custody-Transfer & Tank Gauging with variable ammonia
     supply quality -> ENG-PHYS-04-VARIABLE-COMPOSITION, Principal Confirmation
     recommended, PIL-02-GREEN-FUEL + MOAT-JI-SIL2.
  5. Data Centre Chilled-Water BTU Verification Audit with updated industry
     standards BTU calculation -> ENG-STD-01-CALC-STANDARD-CHANGE, Contrec 212/415
     firmware verification + Principal Confirmation recommended, PIL-01-DC-AUDIT.

Also verifies:
  - Dual PDF separation (clean Customer-Ready Draft PDF with zero raw Markdown
    '##', '**', or 'G&A;' vs. separate Internal SI-OS Governance Review Sheet PDF)
  - VER-01..VER-05 Verification Scorecard (zero high-materiality failures)
  - Persistent CSV Audit Trail + GM Human Sign-Off recording
"""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from pypdf import PdfReader

from agents.orchestrator import QuoteOrchestrator
from app.core.config import PROJECT_ROOT, Settings
from app.models.schemas import HumanSignoffRequest, ProductMatch, QuoteLineItem, QuoteRequest
from app.services.audit_log import AuditLogService
from app.services.rag import RAGService


class SpyLLMClient:
    """Captures all external LLM prompts to guarantee Tier 2/3 isolation."""

    def __init__(self) -> None:
        self.available = False  # Deterministic template mode unless testing LLM prompts
        self.captured_prompts: list[str] = []

    def chat(self, system_prompt: str, user_prompt: str, **_: object) -> str:
        self.captured_prompts.append(f"{system_prompt}\n---\n{user_prompt}")
        return "Tier-1 customer-safe narrative."

    def chat_json(self, system_prompt: str, user_prompt: str, **_: object) -> dict:
        self.captured_prompts.append(f"{system_prompt}\n---\n{user_prompt}")
        return {}


class FakePricingService:
    def __init__(self, list_price: float, cost_price: float, sell_price: float) -> None:
        self.list_price = list_price
        self.cost_price = cost_price
        self.sell_price = sell_price

    def build_line_items(
        self,
        codes: list[str],
        descriptions: dict[str, str],
        quantity: int = 1,
    ) -> list[QuoteLineItem]:
        gp = round((self.sell_price - self.cost_price) / self.sell_price * 100, 2)
        return [
            QuoteLineItem(
                product_code=code,
                description=descriptions.get(code, code),
                quantity=quantity,
                unit_price=self.sell_price,
                list_price=self.list_price,
                cost_price=self.cost_price,
                gross_margin_pct=gp,
                line_total=round(self.sell_price * quantity, 2),
                currency="SGD",
            )
            for code in codes
        ]


class FakeRAGService:
    def __init__(self, matches: list[ProductMatch]) -> None:
        self._matches = matches
        self._chunks = [1, 2]
        self.last_query = ""

    def index_is_stale(self) -> bool:
        return False

    def build_index(self, force: bool = False) -> None:
        return None

    def search(self, query: str) -> list[ProductMatch]:
        self.last_query = query
        return list(self._matches)

    def format_context_for_llm(self, matches: list[ProductMatch]) -> str:
        return "\n".join(f"{m.product_code}: {m.title}" for m in matches)


def _extract_pdf_text(path: str | Path) -> str:
    reader = PdfReader(str(path))
    return "\n".join(page.extract_text() or "" for page in reader.pages)


class TestDay3GoldenBenchmarks(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp_dir = Path(self._tmp.name)
        self.settings = Settings(
            xai_api_key="",
            hermes_enabled=False,
            proposals_dir=self.tmp_dir / "proposals",
        )
        self.audit_log = AuditLogService(log_path=self.tmp_dir / "quote_audit_log.csv")

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_rfq1_google_dc_coolant_system_with_valves_flow_computers_analysis(self) -> None:
        """RFQ 1: Systems scope (valves, flow computers, chemical analysis) + Pre-RAG expansion."""
        rag = FakeRAGService(
            matches=[
                ProductMatch(
                    product_code="BoppReuther_Coriolis_FMD",
                    title="Bopp & Reuther Coriolis Mass Flow Meter FMD",
                    brand="Bopp & Reuther",
                    relevance_score=0.92,
                    excerpt="Coriolis mass flow meter suitable for low conductivity and viscous fluids.",
                    source_file="BoppReuther_Coriolis_FMD_Datasheet.txt",
                ),
                ProductMatch(
                    product_code="Contrec_212",
                    title="Contrec Model 212 Heat & Flow Computer",
                    brand="Contrec",
                    relevance_score=0.84,
                    excerpt="Flow computer and thermal BTU calculator with Modbus/BACnet.",
                    source_file="Contrec_212_Heat_BTU_Calculator_Manual.txt",
                ),
            ]
        )
        orchestrator = QuoteOrchestrator(
            settings=self.settings,
            llm=SpyLLMClient(),
            rag=rag,
            pricing=FakePricingService(list_price=30000.0, cost_price=18000.0, sell_price=28000.0),
            audit_log=self.audit_log,
        )
        req = QuoteRequest(
            customer_name="Google Data Centre EPC",
            project_name="Google Jurong Island DC Coolant Flowmetering System",
            requirements_text=(
                "For the new Google datacentre project on Jurong Island, we need a complete "
                "coolant flowmetering system including control valves, flow computers, and "
                "facilities for coolant chemical analysis. Technical details are not confirmed yet: "
                "it is a new coolant product with low conductivity and might be rather viscous, "
                "located just before the pumping station."
            ),
            quantity_hint=2,
            generate_pdf=True,
        )
        res = orchestrator.run(req)
        gov = res.governance_report
        ver = res.verification_scorecard
        assert gov is not None and ver is not None

        # Pre-RAG physics expansion fired
        self.assertIn("coriolis", rag.last_query.lower())
        self.assertIn("contrec", rag.last_query.lower())
        # Catalog coverage gap is GREEN because Coriolis matched!
        self.assertIsNone(gov.catalog_gap_alert)
        # Routing & GP floor
        self.assertEqual(gov.routing_department, "Project Management / Systems")
        self.assertEqual(gov.required_gp_floor_pct, 50.0)
        # All 3 balance-of-system components captured
        scope_blob = " ".join(gov.system_scope_components).lower()
        self.assertIn("control valves", scope_blob)
        self.assertIn("flow computers", scope_blob)
        self.assertIn("chemical analysis", scope_blob)
        # Novel unconfirmed coolant + pump suction -> Principal Confirmation recommended
        self.assertEqual(gov.sizing_authority, "Principal_Confirmation_Recommended")
        # VER-01..VER-05 all PASS!
        self.assertEqual(ver.overall_status, "PASS")
        self.assertEqual(ver.high_materiality_failures, 0)
        # Dual PDFs generated and verified clean
        assert res.pdf_path and res.internal_review_pdf_path
        cust_text = _extract_pdf_text(res.pdf_path)
        int_text = _extract_pdf_text(res.internal_review_pdf_path)
        self.assertNotIn("## ", cust_text)
        self.assertNotIn("**", cust_text)
        self.assertNotIn("G&A;", cust_text)
        self.assertNotIn("MOAT-", cust_text)
        self.assertNotIn("Routing Department", cust_text)
        self.assertIn("INTERNAL ONLY", int_text)
        self.assertIn("MOAT-BCA-ISO", int_text)
        self.assertIn("VER-01", int_text)

    def test_rfq2_standard_catalog_multivariable_transmitter_ga_sizing(self) -> None:
        """RFQ 2: Standard supply Multi-Variable Transmitter -> Indoor Sales >=25% GP, G&A Engineering Sizing."""
        rag = FakeRAGService(
            matches=[
                ProductMatch(
                    product_code="SITRANS-P320",
                    title="Siemens SITRANS P320/P420 Pressure Transmitter with Sensor Temperature",
                    brand="Siemens",
                    relevance_score=0.90,
                    excerpt="Pressure transmitter 0-16 bar with integrated temperature output, 4-20mA HART.",
                    source_file="sitransp_p320_p420_fi01_en.txt",
                ),
                ProductMatch(
                    product_code="SUP-P300",
                    title="Supmea Pressure Transmitter",
                    brand="Supmea",
                    relevance_score=0.78,
                    excerpt="Industrial pressure transmitter 0-16 bar 4-20mA.",
                    source_file="SUP-P300_Pressure_Transmitter_Datasheet.txt",
                ),
            ]
        )
        # 35% GP >= 25% standard floor -> should AUTO CLEAR with complete context!
        orchestrator = QuoteOrchestrator(
            settings=self.settings,
            llm=SpyLLMClient(),
            rag=rag,
            pricing=FakePricingService(list_price=2200.0, cost_price=1300.0, sell_price=2000.0),
            audit_log=self.audit_log,
        )
        req = QuoteRequest(
            customer_name="Jurong Utilities Pte Ltd",
            project_name="Multi-Variable Transmitter Replacement",
            requirements_text=(
                "Supply 2x multi-variable transmitter (pressure + temperature), 0-16 bar, "
                "0-120 degC, 4-20mA HART, Ex Zone 2, accuracy 0.1% for utility line."
            ),
            quantity_hint=2,
            outdoor_sales_briefed=True,
            project_stage="Repeat_Spare",
            price_sensitivity="Balanced",
            generate_pdf=True,
        )
        res = orchestrator.run(req)
        gov = res.governance_report
        ver = res.verification_scorecard
        assert gov is not None and ver is not None

        self.assertEqual(gov.routing_department, "Indoor Sales")
        self.assertEqual(gov.required_gp_floor_pct, 25.0)
        # Task 2 refinement: G&A handles sizing directly (NO principal sizing delay!)
        self.assertEqual(gov.sizing_authority, "GA_Engineering_Sizing")
        self.assertFalse(gov.release_blocked)
        self.assertEqual(ver.overall_status, "PASS")

    def test_rfq3_universal_terminal_special_discount_emerson_cofunding(self) -> None:
        """RFQ 3: Universal Terminal 10-tank expansion, 10% GP, extra 5% discount -> GM calls Emerson."""
        spy_llm = SpyLLMClient()
        spy_llm.available = True  # Verify LLM prompt isolation too!
        rag = FakeRAGService(
            matches=[
                ProductMatch(
                    product_code="ROSEMOUNT-5900S",
                    title="Emerson Rosemount 5900S Radar Level Gauge & 2410 Tank Hub",
                    brand="Emerson Rosemount",
                    relevance_score=0.95,
                    excerpt="SIL 2 custody transfer radar tank gauging system for terminal tank farms.",
                    source_file="Rosemount_5900S_2410_Tank_Gauging_System_Datasheet.txt",
                )
            ]
        )
        # 10% GP base (cost 90000, sell 100000)
        orchestrator = QuoteOrchestrator(
            settings=self.settings,
            llm=spy_llm,
            rag=rag,
            pricing=FakePricingService(list_price=125000.0, cost_price=90000.0, sell_price=100000.0),
            audit_log=self.audit_log,
        )
        req = QuoteRequest(
            customer_name="Universal Terminal",
            project_name="Universal Terminal 10-Tank Expansion Tank Gauging System",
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
        )
        res = orchestrator.run(req)
        gov = res.governance_report
        ver = res.verification_scorecard
        assert gov is not None and ver is not None

        self.assertEqual(gov.routing_department, "Project Management / Systems")
        self.assertEqual(gov.data_tier, "Tier_3_Restricted_Executive")
        self.assertIsNotNone(gov.principal_cofunding_action)
        self.assertIn("Emerson", gov.principal_cofunding_action or "")
        self.assertIn("5.0%", gov.principal_cofunding_action or "")  # 10% - 5% = 5.0% net GP
        gate_ids = {g.gate_id for g in gov.gm_approval_triggers}
        self.assertIn("GATE-COMM-SPECIAL-DISC", gate_ids)
        self.assertIn("GATE-COMM-PRINCIPAL-COFUND", gate_ids)
        self.assertIn("GATE-COMM-SYS-GP50", gate_ids)
        self.assertTrue(gov.release_blocked)
        self.assertNotIn("quote_gross_margin_pct", res.metadata)

        # HARD SECURITY PROOF: Zero internal margin/load-sharing leaks to LLM OR Customer PDF!
        all_prompts = "\n".join(spy_llm.captured_prompts).lower()
        self.assertNotIn("90000", all_prompts)
        self.assertNotIn("share the load", all_prompts)
        self.assertNotIn("call emerson", all_prompts)
        self.assertNotIn("gp is already", all_prompts)

        assert res.pdf_path and res.internal_review_pdf_path
        cust_pdf_text = _extract_pdf_text(res.pdf_path).lower()
        int_pdf_text = _extract_pdf_text(res.internal_review_pdf_path)
        self.assertNotIn("share the load", cust_pdf_text)
        self.assertNotIn("call emerson", cust_pdf_text)
        self.assertNotIn("gp is already", cust_pdf_text)
        self.assertNotIn("tier_3_restricted_executive", cust_pdf_text)
        # Meanwhile Internal Review Sheet DOES contain the urgent GM Emerson co-funding brief!
        self.assertIn("PRINCIPAL CO-FUNDING", int_pdf_text)
        self.assertIn("Emerson", int_pdf_text)
        self.assertEqual(ver.high_materiality_failures, 0)

        # Verify GM sign-off audit loop works end-to-end
        signoff_row = self.audit_log.record_human_signoff(
            HumanSignoffRequest(
                quote_id=res.quote_id,
                decision="APPROVED_WITH_CONDITIONS",
                signed_off_by="General Manager",
                notes="Emerson agreed to 2.5% co-funding; release approved at 7.5% net GP.",
            )
        )
        self.assertEqual(signoff_row["human_signoff_status"], "APPROVED_WITH_CONDITIONS")
        recent = self.audit_log.list_recent(limit=5)
        self.assertEqual(len(recent), 2)  # QUOTE_EVALUATED + HUMAN_SIGNOFF

    def test_rfq4_ammonia_variable_supply_quality(self) -> None:
        """RFQ 4: Jurong Island Ammonia with varying supply quality -> ENG-PHYS-04 + Principal Confirm."""
        rag = FakeRAGService(
            matches=[
                ProductMatch(
                    product_code="ROSEMOUNT-5900S",
                    title="Emerson Rosemount 5900S Radar Tank Gauging System",
                    brand="Emerson Rosemount",
                    relevance_score=0.93,
                    excerpt="SIL 2 custody transfer tank gauging for pressurized ammonia storage.",
                    source_file="Rosemount_5900S_2410_Tank_Gauging_System_Datasheet.txt",
                ),
                ProductMatch(
                    product_code="Berthold_LB480",
                    title="Berthold LB480 Radiometric Density System",
                    brand="Berthold",
                    relevance_score=0.81,
                    excerpt="Non-contact online density measurement for variable composition fluids.",
                    source_file="Berthold_LB480_Density_Manual.txt",
                ),
            ]
        )
        orchestrator = QuoteOrchestrator(
            settings=self.settings,
            llm=SpyLLMClient(),
            rag=rag,
            pricing=FakePricingService(list_price=90000.0, cost_price=40000.0, sell_price=85000.0),
            audit_log=self.audit_log,
        )
        req = QuoteRequest(
            customer_name="Jurong Island Green Fuels Consortium",
            project_name="Jurong Island Ammonia Custody Transfer & Tank Gauging Package",
            requirements_text=(
                "Custody transfer system and SIL 2 tank gauging package for anhydrous ammonia "
                "bunkering terminal on Jurong Island. Note that the supply quality of ammonia "
                "would vary slightly from time to time."
            ),
            quantity_hint=4,
            generate_pdf=False,
        )
        res = orchestrator.run(req)
        gov = res.governance_report
        ver = res.verification_scorecard
        assert gov is not None and ver is not None

        alert_ids = {a.rule_id for a in gov.physics_alerts}
        self.assertIn("ENG-PHYS-04-VARIABLE-COMPOSITION", alert_ids)
        self.assertEqual(gov.sizing_authority, "Principal_Confirmation_Recommended")
        self.assertIn("PIL-02-GREEN-FUEL", {o.pillar_id for o in gov.cross_sell_opportunities})
        self.assertIn("MOAT-JI-SIL2", gov.leveraged_moats)
        self.assertEqual(ver.high_materiality_failures, 0)

    def test_rfq5_dc_btu_audit_updated_industry_standard(self) -> None:
        """RFQ 5: Data Centre BTU Verification Audit with updated calculation standard -> ENG-STD-01."""
        rag = FakeRAGService(
            matches=[
                ProductMatch(
                    product_code="Contrec_212",
                    title="Contrec Model 212 Heat / BTU Calculator",
                    brand="Contrec",
                    relevance_score=0.94,
                    excerpt="Thermal energy BTU calculator for chilled-water systems.",
                    source_file="Contrec_212_Heat_BTU_Calculator_Manual.txt",
                )
            ]
        )
        orchestrator = QuoteOrchestrator(
            settings=self.settings,
            llm=SpyLLMClient(),
            rag=rag,
            pricing=FakePricingService(list_price=12000.0, cost_price=5000.0, sell_price=10500.0),
            audit_log=self.audit_log,
        )
        req = QuoteRequest(
            customer_name="Singapore Hyperscale DC Operator",
            project_name="Data Centre Chilled-Water BTU Verification Audit",
            requirements_text=(
                "Chilled-water BTU thermal verification audit and Contrec flow computer review "
                "for our data centre. Please note there are some changes in how the BTU is "
                "calculated by the industry standards organization."
            ),
            quantity_hint=1,
            generate_pdf=False,
        )
        res = orchestrator.run(req)
        gov = res.governance_report
        ver = res.verification_scorecard
        assert gov is not None and ver is not None

        alert_ids = {a.rule_id for a in gov.physics_alerts}
        self.assertIn("ENG-STD-01-CALC-STANDARD-CHANGE", alert_ids)
        self.assertEqual(gov.sizing_authority, "Principal_Confirmation_Recommended")
        self.assertIn("PIL-01-DC-AUDIT", {o.pillar_id for o in gov.cross_sell_opportunities})
        self.assertIn("MOAT-BTU-CLAMP", gov.leveraged_moats)
        self.assertEqual(ver.high_materiality_failures, 0)

    def test_live_rag_pre_expansion_surfaces_coriolis_and_oval_wheel(self) -> None:
        """Verify live RAG over data/datasheets/ now finds Coriolis/Oval Wheel for messy DC coolant RFQ."""
        datasheets_dir = PROJECT_ROOT / "data" / "datasheets"
        if not (datasheets_dir / "BoppReuther_Coriolis_FMD_Datasheet.txt").exists():
            self.skipTest("Flagship datasheets not present locally")

        live_rag = RAGService(self.settings)
        orchestrator = QuoteOrchestrator(
            settings=self.settings,
            llm=SpyLLMClient(),
            rag=live_rag,
            audit_log=self.audit_log,
        )
        req = QuoteRequest(
            customer_name="Google Data Centre EPC",
            project_name="Google Jurong Island DC Coolant Flowmetering System",
            requirements_text=(
                "Flowmetering system for a new coolant product which has low conductivity "
                "and might be rather viscous, located just before the pumping station, "
                "including control valves, flow computers, and coolant chemical analysis."
            ),
            generate_pdf=False,
        )
        res = orchestrator.run(req)
        gov = res.governance_report
        assert gov is not None
        matched_files = [m.source_file.lower() for m in res.matched_products]
        has_coriolis_or_oval = any(
            ("coriolis" in f or "oval_wheel" in f or "sitrans_fc" in f) for f in matched_files
        )
        self.assertTrue(
            has_coriolis_or_oval,
            f"Expected Coriolis or Oval Wheel in live RAG hits, got: {matched_files}",
        )
        self.assertIsNone(gov.catalog_gap_alert)

    def test_layer1_discipline_filter_and_non_product_exclusions(self) -> None:
        """Layer 1 blocks level probes from P+T RFQs, positioners from BTU audits, and flyers/case studies."""
        from app.services.ontology_engine import OntologyEngine

        rag = RAGService(self.settings)
        self.assertFalse(rag._is_product_datasheet(Path("1727321363_Case study Chemical Terminal.txt")))
        self.assertFalse(rag._is_product_datasheet(Path("1727321449_Rosemount flyer.txt")))
        self.assertFalse(rag._is_product_datasheet(Path("One-Stop-Shop-en.txt")))
        self.assertEqual(rag._guess_product_code("Rosemount_5900S_2410_Tank_Gauging_System_Datasheet.txt"), "ROSEMOUNT-5900S-2410")
        self.assertEqual(rag._infer_category(Path("46200-EN-SITRANS-LG250-4-20-mA-HART.txt")), "Level")
        self.assertEqual(rag._infer_category(Path("A5E00074631-AFen_PS2HART_OI_en-US.txt")), "Valve Positioner")

        engine = OntologyEngine(self.settings.ontology_dir)
        mv_req = QuoteRequest(
            customer_name="Test Plant",
            project_name="Multi-Variable Transmitter",
            requirements_text="Supply 2x multi-variable transmitter (pressure + temperature), 0-16 bar, 4-20mA HART.",
        )
        candidates = [
            ProductMatch(product_code="SITRANS-P320-P420", title="Pressure Transmitter", brand="Siemens", category="Pressure"),
            ProductMatch(product_code="SITRANS-LG250", title="Guided Wave Radar Level", brand="Siemens", category="Level"),
            ProductMatch(product_code="SIPART-PS2", title="Valve Positioner", brand="Siemens", category="Valve Positioner"),
        ]
        kept, rejected = engine.filter_by_instrument_discipline(mv_req, candidates)
        self.assertEqual([m.product_code for m in kept], ["SITRANS-P320-P420"])
        self.assertEqual({m.product_code for m in rejected}, {"SITRANS-LG250", "SIPART-PS2"})


if __name__ == "__main__":
    unittest.main()
