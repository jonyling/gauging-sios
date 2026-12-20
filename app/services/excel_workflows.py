"""Local Tier-2/3 Excel Workflow Integration for Gauging & Automation Pte. Ltd.

Automates G&A's actual 4-workbook Excel workflow locally in Python (NEVER exposed
to external LLMs):
  1. ``RFQ-Reg.xlsx``                — Incoming RFQ register (auto-appended per run)
  2. ``Costing_Customer_YYYYMMDD.xlsx`` — Per-quote Tier-2/3 costing sheet with live
                                          Excel formulas (List -> Discount -> Net Cost
                                          -> Sell -> GP% + GM-floor alert formula)
  3. ``Quotation-List_2026.xlsx``    — Outgoing quotation register (auto-appended per run)
  4. Reference link to ``data/price_lists/`` (e.g. ``Siemens-PL-2026.xlsx``)
"""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from app.core.config import PROJECT_ROOT
from app.models.schemas import DraftQuoteResponse, QuoteRequest

logger = logging.getLogger(__name__)

_HEADER_FILL = PatternFill(start_color="1A365D", end_color="1A365D", fill_type="solid")
_HEADER_FONT = Font(name="Calibri", size=10, bold=True, color="FFFFFF")
_WARN_FILL = PatternFill(start_color="FFF5F5", end_color="FFF5F5", fill_type="solid")
_WARN_FONT = Font(name="Calibri", size=10, bold=True, color="C53030")
_TOTAL_FONT = Font(name="Calibri", size=10, bold=True)


class ExcelWorkflowService:
    """Manages G&A's local Excel registers and formula-driven Costing workbooks."""

    def __init__(self, workflows_dir: Path | None = None) -> None:
        self.workflows_dir = workflows_dir or (PROJECT_ROOT / "data" / "excel_workflows")
        self.workflows_dir.mkdir(parents=True, exist_ok=True)
        self.rfq_reg_path = self.workflows_dir / "RFQ-Reg.xlsx"
        self.quotation_list_path = self.workflows_dir / "Quotation-List_2026.xlsx"

    @staticmethod
    def _style_header_row(ws) -> None:
        for cell in ws[1]:
            cell.fill = _HEADER_FILL
            cell.font = _HEADER_FONT
            cell.alignment = Alignment(horizontal="left", vertical="center")
        ws.freeze_panes = "A2"

    @staticmethod
    def _autofit_columns(ws, max_width: int = 44) -> None:
        for col_idx, col in enumerate(ws.columns, 1):
            best = 10
            for cell in col:
                val = str(cell.value or "")
                if val.startswith("="):
                    best = max(best, 14)
                else:
                    best = max(best, min(len(val) + 3, max_width))
            ws.column_dimensions[get_column_letter(col_idx)].width = best

    def append_rfq_register(
        self,
        request: QuoteRequest,
        response: DraftQuoteResponse,
    ) -> Path:
        """Append incoming RFQ metadata to ``RFQ-Reg.xlsx``."""
        headers = [
            "RFQ_Date_UTC",
            "Quote_ID",
            "Customer",
            "Project_Title",
            "Routing_Dept",
            "Data_Tier",
            "Outdoor_Sales_Briefed",
            "Project_Stage",
            "Price_Sensitivity",
            "Context_Status",
            "Sizing_Authority",
        ]
        if self.rfq_reg_path.exists():
            wb = load_workbook(self.rfq_reg_path)
            ws = wb.active
        else:
            wb = Workbook()
            ws = wb.active
            ws.title = "RFQ_Register"
            ws.append(headers)
            self._style_header_row(ws)

        gov = response.governance_report
        ws.append(
            [
                datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M"),
                response.quote_id,
                request.customer_name,
                request.project_name,
                gov.routing_department if gov else "Indoor Sales",
                gov.data_tier if gov else "Tier_2_Internal_Operational",
                "Yes" if request.outdoor_sales_briefed else "No",
                request.project_stage,
                request.price_sensitivity,
                gov.context_status if gov else "Complete",
                gov.sizing_authority if gov else "GA_Engineering_Sizing",
            ]
        )
        self._autofit_columns(ws)
        wb.save(self.rfq_reg_path)
        logger.info("Updated RFQ register: %s", self.rfq_reg_path)
        return self.rfq_reg_path

    def append_quotation_register(
        self,
        request: QuoteRequest,
        response: DraftQuoteResponse,
    ) -> Path:
        """Append generated draft quote summary to ``Quotation-List_2026.xlsx``."""
        headers = [
            "Quote_Date_UTC",
            "Quote_ID",
            "Customer",
            "Project_Title",
            "Routing_Dept",
            "Required_GP_Floor_Pct",
            "Currency",
            "Subtotal_Sell",
            "VER_Score",
            "Release_Status",
            "GM_Gates",
            "Customer_PDF",
            "Costing_Workbook",
        ]
        if self.quotation_list_path.exists():
            wb = load_workbook(self.quotation_list_path)
            ws = wb.active
        else:
            wb = Workbook()
            ws = wb.active
            ws.title = "Quotation_List_2026"
            ws.append(headers)
            self._style_header_row(ws)

        gov = response.governance_report
        ver = response.verification_scorecard
        ws.append(
            [
                datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M"),
                response.quote_id,
                request.customer_name,
                request.project_name,
                gov.routing_department if gov else "Indoor Sales",
                gov.required_gp_floor_pct if gov else 25.0,
                response.currency,
                response.subtotal if response.subtotal is not None else "TBD",
                f"{ver.passed_count}/{ver.total_count} ({ver.overall_status})" if ver else "N/A",
                "BLOCKED_DRAFT" if (gov and gov.release_blocked) else "CLEAR_TO_SEND",
                "; ".join(g.gate_id for g in gov.gm_approval_triggers) if gov else "",
                Path(response.pdf_path).name if response.pdf_path else "",
                Path(response.costing_excel_path).name if response.costing_excel_path else "",
            ]
        )
        self._autofit_columns(ws)
        wb.save(self.quotation_list_path)
        logger.info("Updated Quotation register: %s", self.quotation_list_path)
        return self.quotation_list_path

    def generate_costing_workbook(
        self,
        request: QuoteRequest,
        response: DraftQuoteResponse,
    ) -> Path:
        """Generate local Tier-2/3 ``Costing_<Customer>_<YYYYMMDD>.xlsx`` with live Excel formulas."""
        safe_cust = "".join(c if c.isalnum() or c in "-_" else "_" for c in request.customer_name)[:28]
        stamp = datetime.now().strftime("%Y%m%d")
        short_id = (response.quote_id.split("-")[-1] if response.quote_id else "DRAFT")[:6]
        out_path = self.workflows_dir / f"Costing_{safe_cust}_{stamp}_{short_id}.xlsx"

        gov = response.governance_report
        wb = Workbook()
        ws = wb.active
        ws.title = "Costing_Sheet"

        # Header metadata block (Tier 2/3 local-only)
        ws["A1"] = "GAUGING & AUTOMATION PTE LTD — INTERNAL COSTING SHEET (LOCAL TIER 2/3 — NEVER SEND TO CUSTOMER OR LLM)"
        ws["A1"].font = _WARN_FONT
        ws["A1"].fill = _WARN_FILL

        meta_rows = [
            ("Quote ID", response.quote_id),
            ("Customer", request.customer_name),
            ("Project", request.project_name),
            ("Routing Department", gov.routing_department if gov else "Indoor Sales"),
            ("Data Classification", gov.data_tier if gov else "Tier_2_Internal_Operational"),
            ("Required GP Floor (%)", gov.required_gp_floor_pct if gov else 25.0),
            ("Sizing Authority", gov.sizing_authority if gov else "GA_Engineering_Sizing"),
        ]
        for idx, (label, val) in enumerate(meta_rows, start=2):
            ws[f"A{idx}"] = label
            ws[f"A{idx}"].font = Font(name="Calibri", size=10, bold=True)
            ws[f"B{idx}"] = val

        if gov and gov.principal_cofunding_action:
            ws["A9"] = "URGENT GM ACTION"
            ws["A9"].font = _WARN_FONT
            ws["B9"] = gov.principal_cofunding_action
            ws["B9"].font = _WARN_FONT
            ws["B9"].fill = _WARN_FILL

        table_header_row = 11
        cols = [
            "Product_Code",
            "Description",
            "Qty",
            "List_Price_SGD",
            "Principal_Disc_Pct",
            "Net_Unit_Cost_SGD",
            "Line_Cost_SGD",
            "Unit_Sell_SGD",
            "Line_Sell_SGD",
            "Line_GP_Pct",
        ]
        for col_i, title in enumerate(cols, start=1):
            c = ws.cell(row=table_header_row, column=col_i, value=title)
            c.fill = _HEADER_FILL
            c.font = _HEADER_FONT

        items = response.line_items
        first_data_row = table_header_row + 1
        row_num = first_data_row

        if not items:
            ws.cell(row=row_num, column=1, value="TBD")
            ws.cell(row=row_num, column=2, value="Primary Instrument — Pending Engineering Sizing")
            ws.cell(row=row_num, column=3, value=request.quantity_hint)
            ws.cell(row=row_num, column=4, value=0.0)
            ws.cell(row=row_num, column=5, value=0.35)
            ws.cell(row=row_num, column=6, value=f"=D{row_num}*(1-E{row_num})")
            ws.cell(row=row_num, column=7, value=f"=F{row_num}*C{row_num}")
            ws.cell(row=row_num, column=8, value=0.0)
            ws.cell(row=row_num, column=9, value=f"=H{row_num}*C{row_num}")
            ws.cell(row=row_num, column=10, value=f"=IF(I{row_num}>0,(I{row_num}-G{row_num})/I{row_num},0)")
            row_num += 1
        else:
            for item in items:
                list_p = item.list_price if item.list_price is not None else (item.unit_price or 0.0)
                if item.list_price and item.cost_price and item.list_price > 0:
                    disc_frac = round(max(0.0, 1.0 - (item.cost_price / item.list_price)), 4)
                else:
                    disc_frac = 0.35  # Default editable principal discount placeholder
                sell_p = item.unit_price if item.unit_price is not None else 0.0

                ws.cell(row=row_num, column=1, value=item.product_code)
                ws.cell(row=row_num, column=2, value=item.description[:80])
                ws.cell(row=row_num, column=3, value=item.quantity)
                ws.cell(row=row_num, column=4, value=list_p)
                ws.cell(row=row_num, column=5, value=disc_frac)
                ws.cell(row=row_num, column=6, value=f"=D{row_num}*(1-E{row_num})")
                ws.cell(row=row_num, column=7, value=f"=F{row_num}*C{row_num}")
                ws.cell(row=row_num, column=8, value=sell_p)
                ws.cell(row=row_num, column=9, value=f"=H{row_num}*C{row_num}")
                ws.cell(row=row_num, column=10, value=f"=IF(I{row_num}>0,(I{row_num}-G{row_num})/I{row_num},0)")
                ws.cell(row=row_num, column=5).number_format = "0.0%"
                ws.cell(row=row_num, column=10).number_format = "0.0%"
                for money_col in (4, 6, 7, 8, 9):
                    ws.cell(row=row_num, column=money_col).number_format = "#,##0.00"
                row_num += 1

        last_data_row = row_num - 1
        total_row = row_num + 1
        ws.cell(row=total_row, column=1, value="TOTAL").font = _TOTAL_FONT
        ws.cell(row=total_row, column=7, value=f"=SUM(G{first_data_row}:G{last_data_row})").font = _TOTAL_FONT
        ws.cell(row=total_row, column=9, value=f"=SUM(I{first_data_row}:I{last_data_row})").font = _TOTAL_FONT
        ws.cell(row=total_row, column=10, value=f"=IF(I{total_row}>0,(I{total_row}-G{total_row})/I{total_row},0)").font = _TOTAL_FONT
        ws.cell(row=total_row, column=7).number_format = "#,##0.00"
        ws.cell(row=total_row, column=9).number_format = "#,##0.00"
        ws.cell(row=total_row, column=10).number_format = "0.0%"

        # Live Excel GM Governance Gate Check Formula
        gate_row = total_row + 2
        ws.cell(row=gate_row, column=1, value="GM_APPROVAL_CHECK").font = _TOTAL_FONT
        ws.cell(
            row=gate_row,
            column=2,
            value=f'=IF(I{total_row}=0,"PENDING PRICING (TBD)",IF(J{total_row}*100<B7,"ESCALATE TO GM (GP BELOW FLOOR)","PASS — ABOVE GP FLOOR"))',
        ).font = _WARN_FONT

        self._autofit_columns(ws)
        wb.save(out_path)
        logger.info("Generated local Tier-2/3 Costing workbook: %s", out_path)
        return out_path

    def summarize_registers(self) -> dict[str, Any]:
        """Return live row counts and paths of G&A Excel registers."""
        def _count(path: Path) -> int:
            if not path.exists():
                return 0
            wb = load_workbook(path, read_only=True)
            ws = wb.active
            count = max((ws.max_row or 1) - 1, 0)
            wb.close()
            return count

        costing_files = sorted(
            [p.name for p in self.workflows_dir.glob("Costing_*.xlsx")],
            reverse=True,
        )
        return {
            "workflows_dir": str(self.workflows_dir),
            "rfq_register": {
                "filename": self.rfq_reg_path.name,
                "exists": self.rfq_reg_path.exists(),
                "entries": _count(self.rfq_reg_path),
            },
            "quotation_register": {
                "filename": self.quotation_list_path.name,
                "exists": self.quotation_list_path.exists(),
                "entries": _count(self.quotation_list_path),
            },
            "recent_costing_workbooks": costing_files[:15],
        }
