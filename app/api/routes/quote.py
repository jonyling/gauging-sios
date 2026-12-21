"""Quote and RAG API endpoints."""

import csv
from functools import lru_cache
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse

from agents.orchestrator import QuoteOrchestrator
from app.core.config import PROJECT_ROOT, get_settings
from app.core.dependencies import get_pricing_service, get_rag_service, get_settings_dep
from app.models.schemas import (
    DraftQuoteResponse,
    HealthResponse,
    HumanSignoffRequest,
    QuoteRequest,
)
from app.services.audit_log import AuditLogService
from app.services.pricing import PricingService
from app.services.rag import RAGService

router = APIRouter(prefix="/api", tags=["quote"])


@lru_cache(maxsize=1)
def get_quote_orchestrator() -> QuoteOrchestrator:
    """Reuse expensive RAG/model resources across quote requests."""
    return QuoteOrchestrator(get_settings())


@router.get("/health", response_model=HealthResponse)
def health(
    settings=Depends(get_settings_dep),
    rag: RAGService = Depends(get_rag_service),
    pricing: PricingService = Depends(get_pricing_service),
):
    files = rag.list_datasheet_files()
    metadata = rag.get_index_metadata()
    stale = rag.index_is_stale()
    return {
        "status": "ok",
        "llm_configured": settings.llm_available,
        "llm_provider": settings.active_llm_provider,
        "llm_model": settings.active_llm_model,
        "datasheet_count": len(files),
        "price_list_count": len(pricing.list_price_files()),
        "rag_index_stale": stale,
        "rag_chunks_indexed": 0 if stale else metadata.get("chunk_count", 0),
    }


@router.post("/quote/draft", response_model=DraftQuoteResponse)
def create_draft_quote(request: QuoteRequest):
    """Run full multi-agent pipeline and return draft quote."""
    if len(request.requirements_text.strip()) < 10:
        raise HTTPException(status_code=400, detail="requirements_text too short")
    orchestrator = get_quote_orchestrator()
    return orchestrator.run(request)


@router.post("/quote/signoff")
def record_quote_signoff(signoff: HumanSignoffRequest):
    """Record GM / Project Lead sign-off decision into persistent audit log."""
    audit = AuditLogService()
    row = audit.record_human_signoff(signoff)
    return {"status": "recorded", "audit_entry": row}


@router.get("/quote/audit-log")
def list_quote_audit_log(limit: int = 25):
    """Return recent SI-OS quote evaluations and human sign-off audit records."""
    audit = AuditLogService()
    rows = audit.list_recent(limit=limit)
    return {"count": len(rows), "entries": rows}


@router.get("/proposals/download/{filename}")
def download_proposal_pdf(filename: str, settings=Depends(get_settings_dep)):
    """Safely download a generated Customer Draft PDF or Internal Review Sheet PDF."""
    safe_name = Path(filename).name
    if safe_name != filename or not safe_name.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Invalid PDF filename")
    target = (settings.proposals_dir / safe_name).resolve()
    base = settings.proposals_dir.resolve()
    if not str(target).startswith(str(base)) or not target.exists():
        raise HTTPException(status_code=404, detail="PDF file not found")
    return FileResponse(path=str(target), media_type="application/pdf", filename=safe_name)


@router.get("/excel/registers")
def get_excel_registers():
    """Return live status of G&A's local Excel workflow registers and Costing workbooks."""
    from app.services.excel_workflows import ExcelWorkflowService

    return ExcelWorkflowService().summarize_registers()


@router.get("/excel/download/{filename}")
def download_excel_workbook(filename: str):
    """Safely download a local Tier-2/3 Excel Costing workbook or register."""
    from app.services.excel_workflows import ExcelWorkflowService

    safe_name = Path(filename).name
    if safe_name != filename or not safe_name.lower().endswith(".xlsx"):
        raise HTTPException(status_code=400, detail="Invalid Excel filename")
    svc = ExcelWorkflowService()
    target = (svc.workflows_dir / safe_name).resolve()
    base = svc.workflows_dir.resolve()
    if not str(target).startswith(str(base)) or not target.exists():
        raise HTTPException(status_code=404, detail="Excel file not found")
    return FileResponse(
        path=str(target),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        filename=safe_name,
    )


@router.get("/skills")
def get_sios_skills():
    """Return portable G&A SI-OS Agent Skills loaded from skills/*/SKILL.md."""
    from app.services.skills_loader import list_sios_skills

    skills = list_sios_skills()
    return {"count": len(skills), "skills": skills}


@router.post("/rag/reindex")
def reindex_datasheets(rag: RAGService = Depends(get_rag_service)):
    """Rebuild vector index from data/datasheets/."""
    count = rag.build_index(force=True)
    return {"chunks_indexed": count, "message": "Index rebuilt"}


@router.get("/products/search")
def search_products(q: str, top_k: int = 5, rag: RAGService = Depends(get_rag_service)):
    matches = rag.search(q, top_k=top_k)
    return {"query": q, "results": matches}


@router.get("/products/catalog")
def product_catalog(q: str = "", sellable_only: bool = True, limit: int = 100):
    """Return product-code catalog generated from downloaded datasheets."""
    path = PROJECT_ROOT / "data" / "products" / "product_catalog.csv"
    if not path.exists():
        return {
            "count": 0,
            "results": [],
            "message": "Run python scripts/build_product_catalog.py first",
        }

    with path.open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))

    if sellable_only:
        rows = [r for r in rows if str(r.get("sellable", "")).lower() == "true"]
    if q:
        query = q.lower()
        rows = [
            r
            for r in rows
            if query in r.get("product_code", "").lower()
            or query in r.get("title", "").lower()
            or query in r.get("brand", "").lower()
            or query in r.get("category", "").lower()
        ]

    return {"count": len(rows), "results": rows[: max(limit, 0)]}


@lru_cache(maxsize=1)
def _build_pdf_library_index(datasheets_dir_str: str) -> list[dict]:
    """Build a fast cached index of all PDFs in data/datasheets/ classified by discipline & workflow."""
    from scripts.rsi_datasheet_harness import classify_discipline, classify_workflow_role

    base = Path(datasheets_dir_str)
    items: list[dict] = []
    if not base.exists():
        return items

    for pdf in sorted(base.rglob("*.pdf"), key=lambda p: p.name.lower()):
        try:
            stat = pdf.stat()
        except OSError:
            continue
        if stat.st_size < 1024:
            continue
        txt_path = pdf.with_suffix(".txt")
        head = ""
        if txt_path.exists():
            try:
                head = txt_path.read_text(encoding="utf-8", errors="ignore")[:1800]
            except OSError:
                head = ""
        rel_path = pdf.relative_to(base).as_posix()
        items.append(
            {
                "filename": pdf.name,
                "rel_path": rel_path,
                "size_kb": round(stat.st_size / 1024.0, 1),
                "has_txt": txt_path.exists(),
                "discipline": classify_discipline(pdf.name, head),
                "workflow": classify_workflow_role(pdf.name, head),
            }
        )
    return items


@router.get("/datasheets/library")
def list_datasheets_library(
    q: str = "",
    discipline: str = "",
    workflow: str = "",
    limit: int = 100,
    offset: int = 0,
    settings=Depends(get_settings_dep),
):
    """Browse and filter all downloaded PDF datasheets & service manuals in data/datasheets/."""
    items = _build_pdf_library_index(str(settings.datasheets_dir.resolve()))
    filtered = items
    if discipline and discipline != "ALL":
        filtered = [i for i in filtered if i["discipline"] == discipline]
    if workflow and workflow != "ALL":
        filtered = [i for i in filtered if i["workflow"] == workflow]
    if q.strip():
        terms = [t for t in q.lower().split() if t]
        filtered = [
            i
            for i in filtered
            if all(
                t in i["filename"].lower()
                or t in i["discipline"].lower()
                or t in i["workflow"].lower()
                for t in terms
            )
        ]

    disciplines = sorted({i["discipline"] for i in items})
    workflows = sorted({i["workflow"] for i in items})
    return {
        "total_pdfs": len(items),
        "matched": len(filtered),
        "disciplines": disciplines,
        "workflows": workflows,
        "items": filtered[max(offset, 0) : max(offset, 0) + max(limit, 1)],
    }


@router.get("/datasheets/view/{rel_path:path}")
def view_datasheet_pdf(rel_path: str, download: bool = False, settings=Depends(get_settings_dep)):
    """Safely stream any downloaded datasheet/manual PDF inline in the browser (or download)."""
    base = settings.datasheets_dir.resolve()
    target = (base / rel_path).resolve()
    if not target.is_relative_to(base) or not target.exists() or target.suffix.lower() != ".pdf":
        raise HTTPException(status_code=404, detail="Datasheet PDF not found")
    disposition = "attachment" if download else "inline"
    return FileResponse(
        path=str(target),
        media_type="application/pdf",
        headers={"Content-Disposition": f'{disposition}; filename="{target.name}"'},
    )

