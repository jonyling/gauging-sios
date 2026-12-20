"""Day 4 Verification Suite — Excel Workflows, Reusable Agent Skills, Option C AI Disclosure & LaTeX Polish."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from openpyxl import load_workbook
from pypdf import PdfReader

from agents.orchestrator import QuoteOrchestrator
from app.core.config import Settings
from app.models.schemas import ProductMatch, QuoteLineItem, QuoteRequest
from app.services.audit_log import AuditLogService
from app.services.excel_workflows import ExcelWorkflowService
from app.services.pdf_proposal import _safe_inline_markup
from app.services.skills_loader import list_sios_skills


class _StubLLM:
    def __init__(self) -> None:
        self.available = False

    def chat(self, *args, **kwargs) -> str:
        return ""

    def chat_json(self, *args, **kwargs) -> dict:
        return {}


class _StubRAG:
    def __init__(self, matches: list[ProductMatch]) -> None:
        self._matches = matches
        self._chunks = [1]

    def index_is_stale(self) -> bool:
        return False

    def build_index(self, force: bool = False) -> None:
        return None

    def search(self, query: str) -> list[ProductMatch]:
        return list(self._matches)

    def format_context_for_llm(self, matches: list[ProductMatch]) -> str:
        return "\n".join(f"{m.product_code}: {m.title}" for m in matches)


class _StubPricing:
    def build_line_items(self, codes, descriptions, quantity=1):
        return [
            QuoteLineItem(
                product_code=c,
                description=descriptions.get(c, c),
                quantity=quantity,
                unit_price=10000.0,
                list_price=12500.0,
                cost_price=6500.0,
                gross_margin_pct=35.0,
                line_total=10000.0 * quantity,
                currency="SGD",
            )
            for c in codes
        ]


class TestDay4WorkflowsAndSkills(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp_dir = Path(self._tmp.name)
        self.settings = Settings(
            gemini_api_key="",
            xai_api_key="",
            hermes_enabled=False,
            proposals_dir=self.tmp_dir / "proposals",
        )
        self.excel = ExcelWorkflowService(workflows_dir=self.tmp_dir / "excel")
        self.audit = AuditLogService(log_path=self.tmp_dir / "audit.csv")

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_excel_costing_formulas_and_registers(self) -> None:
        """Verify Costing_*.xlsx formulas, RFQ-Reg.xlsx, and Quotation-List_2026.xlsx generation."""
        rag = _StubRAG(
            [
                ProductMatch(
                    product_code="ROSEMOUNT-5900S-2410",
                    title="Rosemount 5900S 2410 Tank Gauging System",
                    brand="Emerson Rosemount",
                    category="Tank Gauging",
                    source_file="Rosemount_5900S_2410_Tank_Gauging_System_Datasheet.txt",
                )
            ]
        )
        orch = QuoteOrchestrator(
            settings=self.settings,
            llm=_StubLLM(),
            rag=rag,
            pricing=_StubPricing(),
            audit_log=self.audit,
            excel_workflows=self.excel,
        )
        req = QuoteRequest(
            customer_name="Universal Terminal",
            project_name="UT 10-Tank Expansion",
            requirements_text="Expansion of 10 tanks for tank gauging system. Need GM to call Emerson to share the load.",
            quantity_hint=10,
            is_special_project_discount=True,
            current_gp_pct=10.0,
            requested_additional_discount_pct=5.0,
            generate_pdf=True,
            generate_excel_costing=True,
        )
        res = orch.run(req)
        self.assertIsNotNone(res.costing_excel_path)
        assert res.costing_excel_path is not None
        costing_file = Path(res.costing_excel_path)
        self.assertTrue(costing_file.exists())

        wb = load_workbook(costing_file, data_only=False)
        ws = wb["Costing_Sheet"]
        self.assertEqual(ws["F12"].value, "=D12*(1-E12)")
        self.assertEqual(ws["G12"].value, "=F12*C12")
        self.assertEqual(ws["I12"].value, "=H12*C12")
        self.assertIn("GM_APPROVAL_CHECK", [ws.cell(r, 1).value for r in range(1, ws.max_row + 1)])
        wb.close()

        summary = self.excel.summarize_registers()
        self.assertEqual(summary["rfq_register"]["entries"], 1)
        self.assertEqual(summary["quotation_register"]["entries"], 1)
        self.assertEqual(len(summary["recent_costing_workbooks"]), 1)

    def test_option_c_conditional_customer_ai_disclosure(self) -> None:
        """Option C: No customer disclosure by default; included ONLY when GM/Outdoor Sales flags True."""
        rag = _StubRAG(
            [
                ProductMatch(
                    product_code="CONTREC-212",
                    title="Contrec 212 BTU Calculator",
                    brand="Contrec",
                    category="Flow Computer / BTU",
                    source_file="Contrec_212_Heat_BTU_Calculator_Manual.txt",
                )
            ]
        )
        orch = QuoteOrchestrator(
            settings=self.settings,
            llm=_StubLLM(),
            rag=rag,
            pricing=_StubPricing(),
            audit_log=self.audit,
            excel_workflows=self.excel,
        )
        base_req = dict(
            customer_name="Hyperscale DC",
            project_name="BTU Verification Audit",
            requirements_text="Chilled-water BTU audit for data centre.",
            generate_pdf=True,
        )
        res_default = orch.run(QuoteRequest(**base_req, requires_customer_ai_disclosure=False))
        res_disclosed = orch.run(QuoteRequest(**base_req, requires_customer_ai_disclosure=True))

        assert res_default.pdf_path and res_disclosed.pdf_path
        txt_default = "\n".join(p.extract_text() or "" for p in PdfReader(res_default.pdf_path).pages)
        txt_disclosed = "\n".join(p.extract_text() or "" for p in PdfReader(res_disclosed.pdf_path).pages)

        self.assertFalse(res_default.customer_ai_disclosure_applied)
        self.assertNotIn("decision-support software", txt_default)

        self.assertTrue(res_disclosed.customer_ai_disclosure_applied)
        self.assertIn("decision-support software", txt_disclosed)

    def test_latex_cleanup_for_pdf_markup(self) -> None:
        """Verify Gemini LaTeX fragments convert to clean plain text without stray dollar signs."""
        raw = r"Anhydrous ammonia ($NH_3$) with $\ge 5\,\mu\text{S/cm}$, $\Delta P$, and $c_p$."
        cleaned = _safe_inline_markup(raw)
        self.assertNotIn("$", cleaned)
        self.assertIn("NH3", cleaned)
        self.assertIn("&gt;= 5 uS/cm", cleaned)
        self.assertIn("cp", cleaned)

    def test_portable_sios_agent_skills_loader(self) -> None:
        """Verify both Day 4 portable Agent Skills load cleanly from skills/*/SKILL.md."""
        skills = list_sios_skills()
        names = {s["name"] for s in skills}
        self.assertIn("ga-rfq-governance", names)
        self.assertIn("ga-instrumentation-physics", names)
        phys = next(s for s in skills if s["name"] == "ga-instrumentation-physics")
        self.assertIn("3051SMV", phys["body"])
        self.assertIn("TR 148", phys["body"])


if __name__ == "__main__":
    unittest.main()
