"""Unit tests for Textbook-Grounded Agent Skills and RSI Datasheet Hunting Harness."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.services.skills_loader import list_sios_skills
from scripts.rsi_datasheet_harness import (
    RSIDatasheetHarness,
    classify_discipline,
    classify_workflow_role,
)


class TestTextbookSkillsAndRSIHarness(unittest.TestCase):
    def test_five_textbook_grounded_skills_load_cleanly(self) -> None:
        """Verify all 5 portable SI-OS Agent Skills exist and contain textbook rules."""
        skills = list_sios_skills()
        names = {s["name"] for s in skills}
        expected = {
            "ga-rfq-governance",
            "ga-instrumentation-physics",
            "ga-select-flow",
            "ga-select-level-pressure-temp",
            "ga-select-valves-analytical-safety",
        }
        self.assertTrue(expected.issubset(names), f"Missing skills: {expected - names}")

        by_name = {s["name"]: s for s in skills}
        master = by_name["ga-instrumentation-physics"]["body"]
        self.assertIn("Lipták", master)
        self.assertIn("McMillan", master)
        self.assertIn("ISA", master)

        flow = by_name["ga-select-flow"]["body"]
        self.assertIn("Reynolds", flow)
        self.assertIn("NPSH", flow)
        self.assertIn("TR 148", flow)

        lpt = by_name["ga-select-level-pressure-temp"]["body"]
        self.assertIn("3051SMV", lpt)
        self.assertIn("ASME PTC 19.3 TW", lpt)

        vas = by_name["ga-select-valves-analytical-safety"]["body"]
        self.assertIn("IEC 60534", vas)
        self.assertIn("Sample Conditioning", vas)
        self.assertIn("NEA", vas)

    def test_rsi_discipline_and_workflow_classifiers(self) -> None:
        """Verify 2-axis classification across disciplines and Sales/Service/Projects roles."""
        self.assertEqual(
            classify_discipline("Rosemount_3051SMV_Datasheet.pdf", "MultiVariable Transmitter"),
            "Multi-Variable",
        )
        self.assertEqual(
            classify_discipline("Fisher_Control_Valve_Handbook.pdf", "Control valve sizing Cv"),
            "Valve / Positioner",
        )
        self.assertEqual(
            classify_workflow_role("Fisher_Control_Valve_Handbook.pdf", "Control Valve Handbook"),
            "Project_Engineering_Guide",
        )
        self.assertEqual(
            classify_workflow_role("SITRANS_P320_Operating_Instructions_Manual.pdf", "Operating Instructions"),
            "Service_Manual",
        )
        self.assertEqual(
            classify_workflow_role("OPTIFLUX_4000_Datasheet.pdf", "Technical Datasheet"),
            "Sales_Datasheet",
        )

    def test_rsi_harness_audit_and_self_refining_priority_queue(self) -> None:
        """Verify RSI audit filters noise/corrupt PDFs, scores gaps, and skips blocked hosts."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            ds_dir = root / "datasheets"
            ds_dir.mkdir()

            # 1. Valid PDF + rich .txt (Sales Datasheet — Flow)
            valid_pdf = ds_dir / "OPTIMASS_6000_Coriolis_Datasheet.pdf"
            valid_pdf.write_bytes(b"%PDF-1.7\n" + b"0" * 6000)
            valid_pdf.with_suffix(".txt").write_text(
                "OPTIMASS 6000 Coriolis Mass Flowmeter Technical Datasheet " * 20,
                encoding="utf-8",
            )

            # 2. Valid PDF + rich .txt (Service Manual — Safety/SIL)
            sil_pdf = ds_dir / "Liquiphant_FTL51B_SIL2_Safety_Manual.pdf"
            sil_pdf.write_bytes(b"%PDF-1.7\n" + b"1" * 6000)
            sil_pdf.with_suffix(".txt").write_text(
                "Functional Safety Manual IEC 61508 SIL 2 operating instructions " * 20,
                encoding="utf-8",
            )

            # 3. Marketing flyer (must be filtered as non-technical noise)
            flyer_pdf = ds_dir / "Valve_Flyer.pdf"
            flyer_pdf.write_bytes(b"%PDF-1.7\n" + b"2" * 6000)
            flyer_pdf.with_suffix(".txt").write_text("Marketing flyer " * 30, encoding="utf-8")

            # 4. Corrupt non-PDF file (must be flagged invalid)
            corrupt_pdf = ds_dir / "Broken_Link.pdf"
            corrupt_pdf.write_bytes(b"<html>404 Not Found</html>")

            sources_yaml = root / "sources.yaml"
            sources_yaml.write_text(
                """
rsi_library_urls:
  - url: https://blocked.example.com/valve.pdf
    prefix: fisher
    discipline: Valve / Positioner
  - url: https://open.example.com/3051smv_mvt.pdf
    prefix: rosemount
    discipline: Multi-Variable
    workflow: Sales_Datasheet
  - url: https://dead.example.com/404.pdf
    prefix: dead
""",
                encoding="utf-8",
            )

            state_path = root / "state.json"
            state_path.write_text(
                json.dumps(
                    {
                        "version": "1.0.0",
                        "learned_blocked_domains": {
                            "blocked.example.com": {"failures": 2, "last_status": 403}
                        },
                        "learned_dead_urls": {"https://dead.example.com/404.pdf": "http_404"},
                        "learned_downloaded_urls": {},
                        "iteration_history": [],
                    }
                ),
                encoding="utf-8",
            )
            report_path = root / "report.json"

            harness = RSIDatasheetHarness(
                datasheets_dir=ds_dir,
                sources_yaml=sources_yaml,
                state_path=state_path,
                report_path=report_path,
                target_clean_docs=10,
            )

            report = harness.run_rsi_loop(audit_only=True)
            summary = report["corpus_summary"]
            self.assertEqual(summary["total_pdfs_on_disk"], 4)
            self.assertEqual(summary["valid_pdfs"], 3)
            self.assertEqual(summary["invalid_or_corrupt_pdfs"], 1)
            self.assertEqual(summary["non_technical_noise_filtered"], 1)
            self.assertEqual(summary["clean_verified_docs"], 2)
            self.assertEqual(summary["by_discipline"]["Flow"], 1)
            self.assertEqual(summary["by_discipline"]["Safety / Ex / SIL"], 1)
            self.assertEqual(summary["by_workflow"]["Sales_Datasheet"], 1)
            self.assertEqual(summary["by_workflow"]["Service_Manual"], 1)
            self.assertTrue(report_path.exists())

            # Learned blocked host and dead URL must be automatically pruned from queue
            queue = harness.build_prioritized_queue(summary)
            self.assertEqual(len(queue), 1)
            self.assertEqual(queue[0]["url"], "https://open.example.com/3051smv_mvt.pdf")
            self.assertEqual(queue[0]["discipline"], "Multi-Variable")


if __name__ == "__main__":
    unittest.main()
