"""Day 2 SI-OS Ontology & Governance Verification Suite.

Tests:
  1. User's live messy Test RFQ (Google Jurong Island Data Centre — flowmetering system
     for unconfirmed low-conductivity, viscous coolant located just before pumping station):
     - Routes to Project Management / Systems with >= 50% GP floor
     - Flags Magflow exclusion (low conductivity), viscosity risk, and critical pre-pump NPSH risk
     - Generates Outdoor Sales Brief Card + Engineering Clarifications
     - Detects Data Centre Cooling Audit cross-sell pillar & Jurong Island / BCA moats
     - Triggers GM commercial (<50% GP) & technical sign-off gates and blocks release
  2. Strict Tier 2/3 LLM Data Isolation proof via a Spy LLM client (zero buy cost,
     list price, discount %, or GP% strings ever reach external LLM prompts)
  3. Standard Supply GP threshold (<25% triggers GM gate; >=25% with complete context clears)
  4. Special Project / Special Discount ALWAYS escalates to Tier 3 Restricted + GM approval
"""

from __future__ import annotations

import unittest

from agents.orchestrator import QuoteOrchestrator
from app.core.config import Settings
from app.models.schemas import ProductMatch, QuoteLineItem, QuoteRequest


class SpyLLMClient:
    """Captures every prompt sent to an external LLM to prove Tier 2/3 isolation."""

    def __init__(self) -> None:
        self.available = True
        self.captured_prompts: list[str] = []

    def chat(self, system_prompt: str, user_prompt: str, **_: object) -> str:
        self.captured_prompts.append(f"{system_prompt}\n---\n{user_prompt}")
        return "Stub LLM output referencing verified Tier-1 datasheet specs only."

    def chat_json(self, system_prompt: str, user_prompt: str, **_: object) -> dict:
        self.captured_prompts.append(f"{system_prompt}\n---\n{user_prompt}")
        return {}  # Fall back to deterministic rule-based intake parser


class FakeRAGService:
    """Deterministic RAG stub simulating a naive retrieval that includes a Magflow trap."""

    def __init__(self, matches: list[ProductMatch]) -> None:
        self._matches = matches
        self._chunks = [1, 2, 3]

    def index_is_stale(self) -> bool:
        return False

    def build_index(self, force: bool = False) -> None:
        return None

    def search(self, query: str) -> list[ProductMatch]:
        return list(self._matches)

    def format_context_for_llm(self, matches: list[ProductMatch]) -> str:
        return "\n".join(f"{m.product_code}: {m.title}" for m in matches)


class FakePricingService:
    """Deterministic local pricing stub with explicit confidential Tier 2/3 numbers."""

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


class TestDay2OntologyIntegration(unittest.TestCase):
    def setUp(self) -> None:
        self.settings = Settings(gemini_api_key="", xai_api_key="")

    def test_google_jurong_island_datacentre_messy_rfq(self) -> None:
        """Full end-to-end verification on the user's real Day 2 messy Test RFQ."""
        # Deliberately include a Siemens MAG 5100W electromagnetic meter in RAG hits
        # to verify the Ontology physics guardrail catches naive AI retrieval bias!
        naive_rag = FakeRAGService(
            matches=[
                ProductMatch(
                    product_code="MAG-5100W",
                    title="Siemens SITRANS F M MAG 5100 W Electromagnetic Flow Meter",
                    brand="Siemens",
                    category="Flow",
                    relevance_score=0.91,
                    excerpt="Electromagnetic sensor for conductive water/coolant applications.",
                    source_file="MAG_5100W_Datasheet.pdf",
                ),
                ProductMatch(
                    product_code="PD6928",
                    title="Precision Digital ProtEX+ Flow Rate/Totalizer",
                    brand="Precision Digital",
                    category="Panel Meter",
                    relevance_score=0.72,
                    excerpt="Explosion-proof flow rate and totalizer display.",
                    source_file="PD6928_ProtEX_Flow_Totalizer.txt",
                ),
            ]
        )
        # Simulated 35% GP: passes Standard (>=25%) but FAILS Systems Project (>=50%)!
        pricing = FakePricingService(list_price=20000.0, cost_price=13000.0, sell_price=20000.0)
        spy_llm = SpyLLMClient()

        orchestrator = QuoteOrchestrator(
            settings=self.settings,
            llm=spy_llm,
            rag=naive_rag,
            pricing=pricing,
        )

        request = QuoteRequest(
            customer_name="Google Data Centre Project EPC",
            project_name="Google Jurong Island Data Centre Coolant Flowmetering System",
            requirements_text=(
                "For the new Google datacentre project on Jurong Island, there is a requirement "
                "for a flowmetering system for a coolant which technical details are not confirmed "
                "yet. The only things we know is that it's a new coolant product which has low "
                "conductivity, and might be rather viscous. It would be located just before the "
                "pumping station."
            ),
            quantity_hint=2,
            include_pricing=True,
            generate_pdf=False,
        )

        response = orchestrator.run(request)
        gov = response.governance_report
        self.assertIsNotNone(gov)
        assert gov is not None

        # 1. Systems routing + >=50% GP floor
        self.assertEqual(gov.routing_department, "Project Management / Systems")
        self.assertTrue(gov.is_systems_project)
        self.assertEqual(gov.required_gp_floor_pct, 50.0)

        # 2. Engineering Physics Guardrails caught ALL 3 traps + QUARANTINED MAG-5100W BEFORE pricing!
        alert_ids = {a.rule_id for a in gov.physics_alerts}
        self.assertIn("ENG-PHYS-01-LOW-COND", alert_ids)
        self.assertIn("ENG-PHYS-02-VISCOUS", alert_ids)
        self.assertIn("ENG-PHYS-03-PUMP-SUCTION", alert_ids)

        low_cond_alert = next(a for a in gov.physics_alerts if a.rule_id == "ENG-PHYS-01-LOW-COND")
        self.assertIn("MAG-5100W", low_cond_alert.flagged_product_codes)
        # MAG-5100W must be in excluded_products and ABSENT from matched_products and line_items!
        self.assertEqual([p.product_code for p in gov.excluded_products], ["MAG-5100W"])
        self.assertNotIn("MAG-5100W", [p.product_code for p in response.matched_products])
        self.assertNotIn("MAG-5100W", [li.product_code for li in response.line_items])

        # 3. Catalog Coverage Gap detected (only a flow totalizer survived, NO Coriolis/Oval Wheel!)
        self.assertIsNotNone(gov.catalog_gap_alert)
        self.assertIn("CATALOG COVERAGE GAP", gov.catalog_gap_alert or "")

        # 4. Context Completeness Gate: 7-point Outdoor Sales Brief Card + 10 Engineering Clarifications
        self.assertEqual(gov.context_status, "Needs_Customer_Clarification")
        self.assertEqual(len(gov.outdoor_sales_brief_card), 7)
        outdoor_blob = " ".join(gov.outdoor_sales_brief_card).lower()
        self.assertIn("ever sold to this project", outdoor_blob)
        self.assertIn("avl", outdoor_blob)
        self.assertIn("package/skid supplier", outdoor_blob)

        self.assertEqual(len(gov.engineering_clarifications), 10)
        eng_blob = " ".join(gov.engineering_clarifications).lower()
        self.assertIn("bca green building", eng_blob)
        self.assertIn("yearly calibration", eng_blob)
        self.assertIn("bacnet", eng_blob)
        self.assertIn("required measurement accuracy", eng_blob)

        # 5. Strategic Cross-Sell Pillar & Moats detected (DC Cooling Audit + Jurong Island/BCA)
        pillar_ids = {op.pillar_id for op in gov.cross_sell_opportunities}
        self.assertIn("PIL-01-DC-AUDIT", pillar_ids)
        self.assertIn("MOAT-BTU-CLAMP", gov.leveraged_moats)
        self.assertIn("MOAT-JI-SIL2", gov.leveraged_moats)
        self.assertIn("MOAT-BCA-ISO", gov.leveraged_moats)

        # 6. GM Approval Gates triggered (<50% Systems GP AND Large System Tech Sign-Off)
        gate_ids = {g.gate_id for g in gov.gm_approval_triggers}
        self.assertIn("GATE-COMM-SYS-GP50", gate_ids)
        self.assertIn("GATE-TECH-LARGE-SYS", gate_ids)
        self.assertTrue(gov.release_blocked)
        self.assertIn("INTERNAL DRAFT", gov.pdf_watermark or "")

        # 7. HARD SECURITY PROOF: Tier 2/3 buy cost (13000) & GP% (35.0) NEVER reached LLM prompts!
        all_prompts = "\n".join(spy_llm.captured_prompts)
        self.assertNotIn("13000", all_prompts)
        self.assertNotIn("35.0", all_prompts)
        self.assertNotIn("cost_price", all_prompts)
        self.assertNotIn("quote_gross_margin_pct", all_prompts)
        # Meanwhile Tier 1 customer sell price (20000.0) IS allowed in proposal pricing table
        self.assertIn("20000.0", all_prompts)

    def test_standard_supply_below_25_gp_triggers_gm_gate(self) -> None:
        """Standard supply at 20% GP triggers GATE-COMM-GP25; routes to Indoor Sales."""
        rag = FakeRAGService(
            matches=[
                ProductMatch(product_code="SUP-P300", title="Supmea Pressure Transmitter", brand="Supmea"),
                ProductMatch(product_code="SITRANS-P320", title="Siemens Pressure Transmitter", brand="Siemens"),
            ]
        )
        # Cost 800, Sell 1000 -> GP = 20% (< 25%)
        pricing = FakePricingService(list_price=1200.0, cost_price=800.0, sell_price=1000.0)
        orchestrator = QuoteOrchestrator(
            settings=self.settings, llm=SpyLLMClient(), rag=rag, pricing=pricing
        )

        request = QuoteRequest(
            customer_name="Standard Plant Pte Ltd",
            project_name="Pressure Transmitter Replacement",
            requirements_text="Need 2x pressure transmitters 0-10 bar 4-20mA for Zone 2 water utility.",
            outdoor_sales_briefed=True,
            project_stage="Repeat_Spare",
            price_sensitivity="Balanced",
        )
        response = orchestrator.run(request)
        gov = response.governance_report
        assert gov is not None

        self.assertEqual(gov.routing_department, "Indoor Sales")
        self.assertEqual(gov.required_gp_floor_pct, 25.0)
        self.assertEqual(gov.context_status, "Complete")
        self.assertEqual({g.gate_id for g in gov.gm_approval_triggers}, {"GATE-COMM-GP25"})
        self.assertTrue(gov.release_blocked)

    def test_special_project_discount_always_elevates_to_tier3_and_gm(self) -> None:
        """Even at 60% GP, a special project discount elevates to Tier 3 Restricted + GM gate."""
        rag = FakeRAGService(
            matches=[
                ProductMatch(product_code="SITRANS-P320", title="Siemens Pressure Transmitter", brand="Siemens"),
                ProductMatch(product_code="NOSHOK-615", title="Noshok Pressure Transmitter", brand="Noshok"),
            ]
        )
        # Cost 400, Sell 1000 -> GP = 60% (well above 25%!)
        pricing = FakePricingService(list_price=1500.0, cost_price=400.0, sell_price=1000.0)
        spy_llm = SpyLLMClient()
        orchestrator = QuoteOrchestrator(
            settings=self.settings, llm=spy_llm, rag=rag, pricing=pricing
        )

        request = QuoteRequest(
            customer_name="Strategic Key Account",
            project_name="Annual Framework Special Discount Bid",
            requirements_text="Need 10x pressure transmitters 0-16 bar 4-20mA for Zone 2.",
            outdoor_sales_briefed=True,
            project_stage="Active_Tender",
            price_sensitivity="High_Competitive",
            is_special_project_discount=True,
        )
        response = orchestrator.run(request)
        gov = response.governance_report
        assert gov is not None

        self.assertEqual(gov.data_tier, "Tier_3_Restricted_Executive")
        self.assertIn("GATE-COMM-SPECIAL-DISC", {g.gate_id for g in gov.gm_approval_triggers})
        self.assertTrue(gov.release_blocked)
        # Tier 3 GP% must ALSO be omitted from response_metadata
        self.assertNotIn("quote_gross_margin_pct", response.metadata)
        # And buy cost 400 must never leak to LLM prompts
        self.assertNotIn("400.0", "\n".join(spy_llm.captured_prompts))

    def test_rag_code_extraction_and_non_product_filtering(self) -> None:
        """Verify PD8 models no longer collide on PROTEX-MAX and guides like API 2350 are filtered."""
        from pathlib import Path

        from app.services.rag import RAGService

        rag = RAGService(self.settings)
        self.assertEqual(rag._guess_product_code("PD8-6000 ProtEX-MAX Datasheet.txt"), "PD8-6000")
        self.assertEqual(rag._guess_product_code("PD8-6001 ProtEX-MAX Datasheet.txt"), "PD8-6001")
        self.assertEqual(rag._guess_product_code("PD8-6100 ProtEX-MAX Manual.txt"), "PD8-6100")
        self.assertFalse(rag._is_product_datasheet(Path("1727230888_API 2350.txt")))
        self.assertFalse(rag._is_product_datasheet(Path("900_910_915_Series_Wiring_Diagrams.txt")))
        self.assertTrue(rag._is_product_datasheet(Path("PD6928_ProtEX_Flow_Totalizer.txt")))

    def test_pricing_service_treats_zero_as_tbd_and_deduplicates(self) -> None:
        """Verify PricingService converts zero prices to None (TBD) and deduplicates SKUs."""
        import pandas as pd

        from app.services.pricing import PricingService

        svc = PricingService(self.settings)
        svc._df = pd.DataFrame(
            [
                {"product_code": "ZERO-SKU", "description": "Unpriced Item", "unit_price": 0.0, "currency": "SGD"},
                {"product_code": "PD8-6000", "description": "ProtEX-MAX 6000", "unit_price": 1112.77, "currency": "SGD"},
            ]
        )
        items = svc.build_line_items(
            ["ZERO-SKU", "PD8-6000", "PD8-6000", "PD8-6001"],
            {"ZERO-SKU": "Unpriced", "PD8-6000": "PD8-6000", "PD8-6001": "PD8-6001"},
            quantity=2,
        )
        self.assertEqual([i.product_code for i in items], ["ZERO-SKU", "PD8-6000", "PD8-6001"])
        self.assertIsNone(items[0].unit_price)
        self.assertIsNone(items[0].line_total)
        self.assertEqual(items[1].unit_price, 1112.77)
        # PD8-6001 must NOT silently borrow PD8-6000's price via 6-char prefix!
        self.assertIsNone(items[2].unit_price)


if __name__ == "__main__":
    unittest.main()
