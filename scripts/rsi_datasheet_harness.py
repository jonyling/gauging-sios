#!/usr/bin/env python3
"""
RSI (Recursive Self-Improvement) Process Instrumentation Datasheet & Manual Harness.

Closed-loop 4-phase architecture that continuously audits, diagnoses, expands,
and improves the verified datasheet/manual corpus across Sales, Service, and
Project Management workflows:

  Phase 1 — Audit & Classify : Validate PDFs + extract missing .txt companions,
                               score quality, classify across 12 instrumentation
                               disciplines and 3 lifecycle workflow roles
                               (Sales_Datasheet, Service_Manual, Project_Engineering_Guide).
  Phase 2 — Diagnose & Refine: Compare against target quotas (>= 1,000 clean
                               verified technical documents), rank weakest
                               disciplines/workflows, prioritize candidate URLs
                               that close the biggest gaps, and auto-prune
                               learned dead URLs / HTTP-403 hosts.
  Phase 3 — Polite Fetch     : Rate-limited public PDF fetch with %PDF- magic
                               verification, pdftotext extraction, and quality
                               gating (rejects flyers/corrupt/empty docs).
  Phase 4 — Re-Score & Stop  : Re-audit corpus, record exact iteration deltas in
                               data/rsi_harvest_state.json + benchmarks/rsi_corpus_report.json,
                               and generate next-wave search queries for any
                               remaining gaps.

Usage:
  python3 scripts/rsi_datasheet_harness.py --audit-only
  python3 scripts/rsi_datasheet_harness.py --iterations 2 --max-downloads 60
"""

from __future__ import annotations

import argparse
import hashlib
import json
import logging
import re
import subprocess
import sys
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import unquote, urlparse

import httpx
import yaml

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

logger = logging.getLogger("rsi_datasheet_harness")

DEFAULT_DATASHEETS_DIR = PROJECT_ROOT / "data" / "datasheets"
DEFAULT_SOURCES_YAML = PROJECT_ROOT / "config" / "datasheet_sources.yaml"
DEFAULT_STATE_PATH = PROJECT_ROOT / "data" / "rsi_harvest_state.json"
DEFAULT_REPORT_PATH = PROJECT_ROOT / "benchmarks" / "rsi_corpus_report.json"

# Target corpus goals across the company-wide SI-OS
TARGET_CLEAN_DOCS = 1000
MIN_TEXT_CHARS = 200
MIN_PDF_BYTES = 4096

# Target floor per discipline for balanced Sales / Service / Projects practice
DISCIPLINE_QUOTAS: dict[str, int] = {
    "Flow": 140,
    "Level": 140,
    "Pressure": 120,
    "Temperature": 80,
    "Multi-Variable": 10,
    "Flow Computer / BTU": 25,
    "Tank Gauging": 25,
    "Density / Nucleonic": 20,
    "Valve / Positioner": 25,
    "Analytical": 60,
    "Safety / Ex / SIL": 35,
    "Panel / Telemetry": 60,
}

WORKFLOW_QUOTAS: dict[str, int] = {
    "Sales_Datasheet": 550,
    "Service_Manual": 280,
    "Project_Engineering_Guide": 40,
}

# Patterns indicating non-technical noise (flyers, brochures, pure certificates)
NOISE_FILENAME_MARKERS: tuple[str, ...] = (
    "flyer",
    "brochure",
    "case study",
    "case_study",
    "declaration_of_conformity",
    "declaration-of-conformity",
    "declaration of conformity",
    "eu_declaration",
    "uk_declaration",
    "company_profile",
    "00_index",
    "price_list",
)

# Discipline classification rules (ordered carefully so specialized classes win)
DISCIPLINE_RULES: list[tuple[str, tuple[str, ...]]] = [
    (
        "Multi-Variable",
        (
            "3051smv",
            "multivariable",
            "multi-variable",
            "multi variable",
            "ejx910",
            "266mv",
            "smv800",
        ),
    ),
    (
        "Tank Gauging",
        (
            "tank gauging",
            "tankradar",
            "tankmaster",
            "5900s",
            "5900c",
            "2410 tank",
            "2460",
            "rex gauge",
            "servo tank",
            "api 2350",
            "overfill prevention",
        ),
    ),
    (
        "Density / Nucleonic",
        (
            "nucleonic",
            "radiometric",
            "berthold",
            "lb 480",
            "lb480",
            "lb 470",
            "lb470",
            "lb 472",
            "lb472",
            "inlinesens",
            "gamma",
            "density meter",
            "fmd",
            "densitometer",
        ),
    ),
    (
        "Flow Computer / BTU",
        (
            "flow computer",
            "contrec",
            "btu",
            "heat calculator",
            "thermal energy",
            "energy calculator",
            "batch controller",
            "totalizer",
            "fluidwell",
            "f110",
            "f120",
            "f130",
        ),
    ),
    (
        "Valve / Positioner",
        (
            "control valve",
            "valve handbook",
            "positioner",
            "sipart ps2",
            "dvc6200",
            "fisher",
            "actuator",
            "globe valve",
            "butterfly valve",
            "solenoid valve",
            "regulator",
        ),
    ),
    (
        "Analytical",
        (
            "ph ",
            "ph/",
            "orp",
            "conductivity",
            "dissolved oxygen",
            "turbidity",
            "analyzer",
            "analyser",
            "chlorine",
            "oil-in-water",
            "oil on water",
            "leakwise",
            "idoil",
            "gas detector",
            "toxic gas",
            "refractometer",
            "tds",
            "salinity",
            "cod ",
            "bod ",
        ),
    ),
    (
        "Safety / Ex / SIL",
        (
            "sil 2",
            "sil2",
            "sil 3",
            "iec 61508",
            "iec 61511",
            "safety manual",
            "intrinsic safety",
            "galvanic isolator",
            "zener barrier",
            "ex barrier",
            "flame detector",
            "overfill",
            "ihla",
            "atex",
            "iecex",
        ),
    ),
    (
        "Flow",
        (
            "flowmeter",
            "flow meter",
            "coriolis",
            "electromagnetic flow",
            "magflow",
            "sitrans fm",
            "sitrans fc",
            "sitrans fx",
            "sitrans fs",
            "oval wheel",
            "flowal",
            "bopp",
            "ultrasonic flow",
            "clamp-on",
            "vortex flow",
            "turbine flow",
            "thermal mass",
            "orifice",
            "venturi",
            "rotameter",
            "variable area",
            "paddlewheel",
            "promass",
            "promag",
            "proline",
            "optiflux",
            "optimass",
            "admag",
            "rotamass",
        ),
    ),
    (
        "Level",
        (
            "level transmitter",
            "level switch",
            "radar level",
            "guided wave",
            "sitrans lr",
            "sitrans lg",
            "sitrans lu",
            "pointek",
            "vibrating fork",
            "tuning fork",
            "hydrostatic level",
            "submersible level",
            "ultrasonic level",
            "magnetic level",
            "float switch",
            "capacitance level",
            "hitrol",
            "vegaflex",
            "vegapuls",
            "micropilot",
            "levelflex",
            "liquiphant",
            "rosemount 5300",
            "rosemount 5408",
        ),
    ),
    (
        "Pressure",
        (
            "pressure transmitter",
            "pressure transducer",
            "pressure gauge",
            "pressure switch",
            "differential pressure",
            "sitrans p",
            "p320",
            "p420",
            "p500",
            "3051",
            "2051",
            "ejx",
            "eja",
            "cerabar",
            "deltabar",
            "diaphragm seal",
            "sup-p300",
            "pti30",
        ),
    ),
    (
        "Temperature",
        (
            "temperature transmitter",
            "temperature sensor",
            "rtd",
            "pt100",
            "thermocouple",
            "thermowell",
            "sitrans th",
            "sitrans tf",
            "sitrans ts",
            "rosemount 3144",
            "rosemount 644",
            "rosemount 248",
            "itemp",
            "tmt",
            "yta",
            "wzpk",
            "pyrometer",
        ),
    ),
    (
        "Panel / Telemetry",
        (
            "panel meter",
            "indicator",
            "protex",
            "provu",
            "consolidator",
            "precision digital",
            "pd6",
            "pd8",
            "pd9",
            "paperless recorder",
            "chart recorder",
            "datalogger",
            "data logger",
            "gateway",
            "modbus",
            "lorawan",
            "rtu",
            "telemetry",
            "signal conditioner",
            "power supply",
            "controller",
        ),
    ),
]


def _extract_pdf_text(pdf_path: Path) -> str:
    """Extract text using pdftotext (fast, reliable) with pypdf fallback only if pdftotext fails."""
    try:
        proc = subprocess.run(
            ["pdftotext", "-layout", str(pdf_path), "-"],
            capture_output=True,
            text=True,
            timeout=8,
            check=False,
        )
        if proc.returncode == 0:
            return proc.stdout
    except (OSError, subprocess.SubprocessError):
        pass

    try:
        from pypdf import PdfReader

        reader = PdfReader(str(pdf_path))
        chunks = [page.extract_text() or "" for page in reader.pages[:25]]
        return "\n".join(chunks)
    except Exception:
        return ""


def _is_valid_pdf(pdf_path: Path) -> bool:
    """Verify %PDF- header and minimum byte size."""
    try:
        if pdf_path.stat().st_size < MIN_PDF_BYTES:
            return False
        with pdf_path.open("rb") as f:
            head = f.read(16)
        return b"%PDF-" in head
    except OSError:
        return False


def _is_noise_filename(name: str) -> bool:
    lower = name.lower()
    return any(marker in lower for marker in NOISE_FILENAME_MARKERS)


def classify_discipline(filename: str, text_head: str) -> str:
    """Classify a document into one of 12 process instrumentation disciplines."""
    fn_lower = filename.lower()
    body_lower = text_head[:4000].lower()

    # Check filename first (strongest signal), then body text
    for discipline, keywords in DISCIPLINE_RULES:
        if any(kw in fn_lower for kw in keywords):
            return discipline
    for discipline, keywords in DISCIPLINE_RULES:
        if any(kw in body_lower for kw in keywords):
            return discipline
    return "Panel / Telemetry"


def classify_workflow_role(filename: str, text_head: str) -> str:
    """Classify document utility across Sales, Service, and Project workflows."""
    fn_lower = filename.lower()
    head_lower = text_head[:2500].lower()

    project_markers = (
        "handbook",
        "engineering guide",
        "system data sheet",
        "system guide",
        "sizing",
        "application guide",
        "design guide",
        "api 2350",
        "selection guide",
        "fundamentals",
    )
    if any(m in fn_lower or m in head_lower[:600] for m in project_markers):
        return "Project_Engineering_Guide"

    service_markers = (
        "manual",
        "instruction",
        "operating",
        "installation",
        "commissioning",
        "maintenance",
        "wiring",
        "troubleshooting",
        "quick start",
        "reference manual",
        "safety manual",
        "ba2",
    )
    if any(m in fn_lower for m in service_markers) or any(
        m in head_lower[:600]
        for m in ("operating instructions", "installation manual", "reference manual", "commissioning")
    ):
        return "Service_Manual"

    return "Sales_Datasheet"


def _safe_filename_from_url(url: str, hint_prefix: str = "") -> str:
    """Create a deterministic, filesystem-safe PDF filename from URL."""
    parsed = urlparse(url)
    raw_name = unquote(Path(parsed.path).name) or "document.pdf"
    raw_name = re.sub(r"[^A-Za-z0-9._-]+", "_", raw_name).strip("_")
    if not raw_name.lower().endswith(".pdf"):
        raw_name = f"{raw_name}.pdf"
    if len(raw_name) < 8 or raw_name.lower() in {"document.pdf", "download.pdf", "datasheet.pdf"}:
        digest = hashlib.sha256(url.encode("utf-8")).hexdigest()[:8]
        prefix = re.sub(r"[^A-Za-z0-9_-]+", "_", hint_prefix).strip("_") or "doc"
        raw_name = f"{prefix}_{digest}.pdf"
    elif hint_prefix and not raw_name.lower().startswith(hint_prefix.lower().split("_")[0]):
        prefix = re.sub(r"[^A-Za-z0-9_-]+", "_", hint_prefix).strip("_")
        raw_name = f"{prefix}_{raw_name}"
    return raw_name[:120]


class RSIDatasheetHarness:
    """Recursive Self-Improvement harness for hunting and auditing 1,000+ datasheets."""

    def __init__(
        self,
        datasheets_dir: Path = DEFAULT_DATASHEETS_DIR,
        sources_yaml: Path = DEFAULT_SOURCES_YAML,
        state_path: Path = DEFAULT_STATE_PATH,
        report_path: Path = DEFAULT_REPORT_PATH,
        target_clean_docs: int = TARGET_CLEAN_DOCS,
        request_delay: float = 0.35,
    ) -> None:
        self.datasheets_dir = datasheets_dir
        self.sources_yaml = sources_yaml
        self.state_path = state_path
        self.report_path = report_path
        self.target_clean_docs = target_clean_docs
        self.request_delay = request_delay
        self.datasheets_dir.mkdir(parents=True, exist_ok=True)
        self.state = self._load_state()

    def _load_state(self) -> dict[str, Any]:
        if self.state_path.exists():
            try:
                return json.loads(self.state_path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                pass
        return {
            "version": "1.0.0",
            "learned_blocked_domains": {},
            "learned_dead_urls": {},
            "learned_downloaded_urls": {},
            "iteration_history": [],
        }

    def _save_state(self) -> None:
        self.state_path.parent.mkdir(parents=True, exist_ok=True)
        self.state_path.write_text(json.dumps(self.state, indent=2), encoding="utf-8")

    # ------------------------------------------------------------------
    # PHASE 1: AUDIT & CLASSIFY CORPUS
    # ------------------------------------------------------------------
    def audit_corpus(self, extract_missing_txt: bool = True) -> dict[str, Any]:
        """Audit all files in data/datasheets/, extract missing .txt, and score quality."""
        pdfs = sorted(self.datasheets_dir.rglob("*.pdf"))
        standalone_txts = [
            p
            for p in sorted(self.datasheets_dir.rglob("*.txt"))
            if not p.with_suffix(".pdf").exists()
        ]

        valid_pdfs = 0
        invalid_pdfs: list[str] = []
        newly_extracted = 0
        noise_docs: list[str] = []
        low_text_docs: list[str] = []
        clean_docs: list[dict[str, Any]] = []

        discipline_counts: Counter[str] = Counter()
        workflow_counts: Counter[str] = Counter()

        for pdf_path in pdfs:
            rel = str(pdf_path.relative_to(self.datasheets_dir))
            if not _is_valid_pdf(pdf_path):
                invalid_pdfs.append(rel)
                continue
            valid_pdfs += 1

            txt_path = pdf_path.with_suffix(".txt")
            text_content = ""
            if txt_path.exists():
                try:
                    text_content = txt_path.read_text(encoding="utf-8", errors="ignore")
                except OSError:
                    text_content = ""
            elif extract_missing_txt:
                extracted = _extract_pdf_text(pdf_path)
                if len(extracted.strip()) >= MIN_TEXT_CHARS:
                    txt_path.write_text(extracted, encoding="utf-8")
                    text_content = extracted
                    newly_extracted += 1

            if _is_noise_filename(pdf_path.name):
                noise_docs.append(rel)
                continue

            if len(text_content.strip()) < MIN_TEXT_CHARS:
                low_text_docs.append(rel)
                continue

            discipline = classify_discipline(pdf_path.name, text_content)
            workflow = classify_workflow_role(pdf_path.name, text_content)
            discipline_counts[discipline] += 1
            workflow_counts[workflow] += 1
            clean_docs.append(
                {
                    "file": rel,
                    "discipline": discipline,
                    "workflow": workflow,
                    "chars": len(text_content),
                }
            )

        # Also count standalone verified .txt datasheets (e.g. seed extracts)
        for txt_path in standalone_txts:
            rel = str(txt_path.relative_to(self.datasheets_dir))
            if _is_noise_filename(txt_path.name):
                noise_docs.append(rel)
                continue
            try:
                text_content = txt_path.read_text(encoding="utf-8", errors="ignore")
            except OSError:
                continue
            if len(text_content.strip()) < MIN_TEXT_CHARS:
                low_text_docs.append(rel)
                continue
            discipline = classify_discipline(txt_path.name, text_content)
            workflow = classify_workflow_role(txt_path.name, text_content)
            discipline_counts[discipline] += 1
            workflow_counts[workflow] += 1
            clean_docs.append(
                {
                    "file": rel,
                    "discipline": discipline,
                    "workflow": workflow,
                    "chars": len(text_content),
                }
            )

        clean_count = len(clean_docs)
        volume_score = min(1.0, clean_count / max(self.target_clean_docs, 1))

        discipline_ratios = [
            min(1.0, discipline_counts.get(d, 0) / max(q, 1))
            for d, q in DISCIPLINE_QUOTAS.items()
        ]
        discipline_balance_score = sum(discipline_ratios) / len(discipline_ratios)

        workflow_ratios = [
            min(1.0, workflow_counts.get(w, 0) / max(q, 1))
            for w, q in WORKFLOW_QUOTAS.items()
        ]
        workflow_balance_score = sum(workflow_ratios) / len(workflow_ratios)

        composite_rsi_score = round(
            (0.50 * volume_score + 0.30 * discipline_balance_score + 0.20 * workflow_balance_score)
            * 100.0,
            2,
        )

        # Identify prioritized discipline & workflow gaps
        discipline_gaps = []
        for disc, quota in DISCIPLINE_QUOTAS.items():
            have = discipline_counts.get(disc, 0)
            if have < quota:
                discipline_gaps.append(
                    {
                        "discipline": disc,
                        "current": have,
                        "target": quota,
                        "deficit": quota - have,
                        "fill_pct": round((have / quota) * 100.0, 1),
                    }
                )
        discipline_gaps.sort(key=lambda g: (g["fill_pct"], -g["deficit"]))

        workflow_gaps = []
        for wf, quota in WORKFLOW_QUOTAS.items():
            have = workflow_counts.get(wf, 0)
            if have < quota:
                workflow_gaps.append(
                    {
                        "workflow": wf,
                        "current": have,
                        "target": quota,
                        "deficit": quota - have,
                        "fill_pct": round((have / quota) * 100.0, 1),
                    }
                )
        workflow_gaps.sort(key=lambda g: g["fill_pct"])

        # Auto-generate next-wave hunt queries from weakest gaps
        recommended_queries = [
            f'"{g["discipline"]}" process instrumentation datasheet OR "operating manual" filetype:pdf'
            for g in discipline_gaps[:5]
        ]

        return {
            "audited_at": datetime.now(timezone.utc).isoformat(),
            "target_clean_docs": self.target_clean_docs,
            "total_pdfs_on_disk": len(pdfs),
            "valid_pdfs": valid_pdfs,
            "invalid_or_corrupt_pdfs": len(invalid_pdfs),
            "newly_extracted_txt": newly_extracted,
            "non_technical_noise_filtered": len(noise_docs),
            "low_text_scanned_pdfs": len(low_text_docs),
            "clean_verified_docs": clean_count,
            "target_reached": clean_count >= self.target_clean_docs,
            "scores": {
                "volume_pct": round(volume_score * 100.0, 1),
                "discipline_balance_pct": round(discipline_balance_score * 100.0, 1),
                "workflow_balance_pct": round(workflow_balance_score * 100.0, 1),
                "composite_rsi_score": composite_rsi_score,
            },
            "by_discipline": {d: discipline_counts.get(d, 0) for d in DISCIPLINE_QUOTAS},
            "by_workflow": {w: workflow_counts.get(w, 0) for w in WORKFLOW_QUOTAS},
            "discipline_gaps": discipline_gaps,
            "workflow_gaps": workflow_gaps,
            "recommended_next_queries": recommended_queries,
            "sample_invalid_pdfs": invalid_pdfs[:10],
        }

    # ------------------------------------------------------------------
    # PHASE 2: DIAGNOSE & PRIORITIZE CANDIDATE QUEUE
    # ------------------------------------------------------------------
    def build_prioritized_queue(self, audit: dict[str, Any]) -> list[dict[str, Any]]:
        """Load candidate URLs from YAML and rank them to close the biggest RSI gaps first."""
        if not self.sources_yaml.exists():
            return []
        cfg = yaml.safe_load(self.sources_yaml.read_text(encoding="utf-8")) or {}

        blocked_domains: dict[str, Any] = self.state.get("learned_blocked_domains", {})
        dead_urls: dict[str, Any] = self.state.get("learned_dead_urls", {})
        downloaded_urls: dict[str, Any] = self.state.get("learned_downloaded_urls", {})

        # Higher weight for disciplines with lower fill_pct
        gap_weights: dict[str, float] = {
            g["discipline"]: max(1.0, (100.0 - g["fill_pct"]) / 10.0)
            for g in audit.get("discipline_gaps", [])
        }
        wf_weights: dict[str, float] = {
            g["workflow"]: max(1.0, (100.0 - g["fill_pct"]) / 15.0)
            for g in audit.get("workflow_gaps", [])
        }

        candidates: list[dict[str, Any]] = []
        seen_urls: set[str] = set()

        def _add_candidate(url: str, hint: str, discipline_hint: str = "", workflow_hint: str = "") -> None:
            if not url or url in seen_urls:
                return
            seen_urls.add(url)
            host = (urlparse(url).hostname or "").lower()
            if url in dead_urls or url in downloaded_urls:
                return
            if blocked_domains.get(host, {}).get("failures", 0) >= 2:
                return

            inferred_disc = discipline_hint or classify_discipline(url, hint)
            inferred_wf = workflow_hint or classify_workflow_role(url, hint)
            priority = gap_weights.get(inferred_disc, 0.5) + wf_weights.get(inferred_wf, 0.5)
            candidates.append(
                {
                    "url": url,
                    "host": host,
                    "hint": hint,
                    "discipline": inferred_disc,
                    "workflow": inferred_wf,
                    "priority": round(priority, 2),
                }
            )

        for url in cfg.get("seed_urls", []) or []:
            _add_candidate(str(url), "ga_seed")

        principals = cfg.get("principals", {}) or {}
        for principal_key, pdata in principals.items():
            if not isinstance(pdata, dict):
                continue
            for url in pdata.get("known_pdfs", []) or []:
                _add_candidate(str(url), principal_key)

        for entry in cfg.get("rsi_library_urls", []) or []:
            if isinstance(entry, str):
                _add_candidate(entry, "rsi")
            elif isinstance(entry, dict):
                _add_candidate(
                    str(entry.get("url", "")),
                    str(entry.get("prefix", "rsi")),
                    discipline_hint=str(entry.get("discipline", "")),
                    workflow_hint=str(entry.get("workflow", "")),
                )

        candidates.sort(key=lambda item: -item["priority"])
        return candidates

    # ------------------------------------------------------------------
    # PHASE 3: POLITE FETCH, VERIFY & QUALITY-GATE ADMISSION
    # ------------------------------------------------------------------
    def execute_fetch_wave(
        self,
        queue: list[dict[str, Any]],
        max_downloads: int = 50,
    ) -> dict[str, Any]:
        """Download prioritized public PDFs with magic-byte + text-quality gating."""
        admitted: list[dict[str, Any]] = []
        skipped_existing: list[str] = []
        rejected: list[dict[str, str]] = []

        headers = {
            "User-Agent": "Gauging-SIOS-RSI-Harvester/1.0 (+https://github.com/jonyling/gauging-sios)",
            "Accept": "application/pdf,application/octet-stream;q=0.9,*/*;q=0.8",
        }

        with httpx.Client(
            headers=headers,
            follow_redirects=True,
            timeout=25.0,
        ) as client:
            for item in queue[:max_downloads]:
                url = item["url"]
                host = item["host"]
                if self.state["learned_blocked_domains"].get(host, {}).get("failures", 0) >= 2:
                    continue

                filename = _safe_filename_from_url(url, item["hint"])
                pdf_path = self.datasheets_dir / filename
                txt_path = pdf_path.with_suffix(".txt")

                if pdf_path.exists() and _is_valid_pdf(pdf_path):
                    self.state["learned_downloaded_urls"][url] = filename
                    if not txt_path.exists():
                        extracted = _extract_pdf_text(pdf_path)
                        if len(extracted.strip()) >= MIN_TEXT_CHARS:
                            txt_path.write_text(extracted, encoding="utf-8")
                    skipped_existing.append(filename)
                    continue

                time.sleep(self.request_delay)
                try:
                    resp = client.get(url)
                except httpx.HTTPError as exc:
                    self.state["learned_dead_urls"][url] = f"network_error: {type(exc).__name__}"
                    rejected.append({"url": url, "reason": f"network_error:{type(exc).__name__}"})
                    continue

                if resp.status_code in (401, 403, 429):
                    entry = self.state["learned_blocked_domains"].setdefault(
                        host, {"failures": 0, "last_status": resp.status_code}
                    )
                    entry["failures"] += 1
                    entry["last_status"] = resp.status_code
                    rejected.append({"url": url, "reason": f"http_{resp.status_code}_host_learned"})
                    continue

                if resp.status_code != 200:
                    self.state["learned_dead_urls"][url] = f"http_{resp.status_code}"
                    rejected.append({"url": url, "reason": f"http_{resp.status_code}"})
                    continue

                raw = resp.content
                if len(raw) < MIN_PDF_BYTES or b"%PDF-" not in raw[:64]:
                    self.state["learned_dead_urls"][url] = "not_a_valid_pdf"
                    rejected.append({"url": url, "reason": "not_a_valid_pdf"})
                    continue

                pdf_path.write_bytes(raw)
                extracted = _extract_pdf_text(pdf_path)
                if len(extracted.strip()) < MIN_TEXT_CHARS:
                    # Remove unreadable/empty PDF so corpus stays clean
                    pdf_path.unlink(missing_ok=True)
                    self.state["learned_dead_urls"][url] = "insufficient_text"
                    rejected.append({"url": url, "reason": "insufficient_text"})
                    continue

                txt_path.write_text(extracted, encoding="utf-8")
                disc = classify_discipline(pdf_path.name, extracted)
                wf = classify_workflow_role(pdf_path.name, extracted)
                self.state["learned_downloaded_urls"][url] = filename
                admitted.append(
                    {
                        "file": filename,
                        "url": url,
                        "discipline": disc,
                        "workflow": wf,
                        "bytes": len(raw),
                        "chars": len(extracted),
                    }
                )
                logger.info("Admitted [%s | %s]: %s (%d KB)", disc, wf, filename, len(raw) // 1024)

        return {
            "admitted_count": len(admitted),
            "skipped_existing_count": len(skipped_existing),
            "rejected_count": len(rejected),
            "admitted": admitted,
            "rejected": rejected[:25],
        }

    # ------------------------------------------------------------------
    # PHASE 4: CLOSED-LOOP RSI ORCHESTRATION
    # ------------------------------------------------------------------
    def run_rsi_loop(
        self,
        iterations: int = 2,
        max_downloads_per_iter: int = 50,
        audit_only: bool = False,
    ) -> dict[str, Any]:
        """Run the full 4-phase Recursive Self-Improvement loop and write audit reports."""
        baseline = self.audit_corpus(extract_missing_txt=True)
        prev_score = baseline["scores"]["composite_rsi_score"]
        prev_clean = baseline["clean_verified_docs"]

        if audit_only:
            report = {
                "mode": "audit_only",
                "corpus_summary": baseline,
                "learned_memory": {
                    "blocked_domains_count": len(self.state.get("learned_blocked_domains", {})),
                    "dead_urls_count": len(self.state.get("learned_dead_urls", {})),
                    "downloaded_urls_count": len(self.state.get("learned_downloaded_urls", {})),
                },
                "iteration_history": self.state.get("iteration_history", [])[-10:],
            }
            self._write_report(report)
            self._save_state()
            return report

        latest_audit = baseline
        for step in range(1, iterations + 1):
            queue = self.build_prioritized_queue(latest_audit)
            if not queue:
                logger.info("RSI iteration %d: candidate queue exhausted; stopping loop.", step)
                break

            wave_result = self.execute_fetch_wave(queue, max_downloads=max_downloads_per_iter)
            latest_audit = self.audit_corpus(extract_missing_txt=True)

            new_score = latest_audit["scores"]["composite_rsi_score"]
            new_clean = latest_audit["clean_verified_docs"]
            record = {
                "iteration": len(self.state["iteration_history"]) + 1,
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "queue_considered": len(queue),
                "admitted_count": wave_result["admitted_count"],
                "rejected_count": wave_result["rejected_count"],
                "clean_verified_docs": new_clean,
                "delta_clean_docs": new_clean - prev_clean,
                "composite_rsi_score": new_score,
                "delta_rsi_score": round(new_score - prev_score, 2),
                "top_remaining_gaps": [
                    f"{g['discipline']} ({g['current']}/{g['target']})"
                    for g in latest_audit["discipline_gaps"][:4]
                ],
            }
            self.state["iteration_history"].append(record)
            self._save_state()

            prev_score = new_score
            prev_clean = new_clean

            if wave_result["admitted_count"] == 0 and wave_result["rejected_count"] == 0:
                break

        report = {
            "mode": "rsi_closed_loop",
            "corpus_summary": latest_audit,
            "learned_memory": {
                "blocked_domains": self.state.get("learned_blocked_domains", {}),
                "dead_urls_count": len(self.state.get("learned_dead_urls", {})),
                "downloaded_urls_count": len(self.state.get("learned_downloaded_urls", {})),
            },
            "iteration_history": self.state.get("iteration_history", [])[-10:],
        }
        self._write_report(report)
        self._save_state()
        return report

    def _write_report(self, report: dict[str, Any]) -> None:
        self.report_path.parent.mkdir(parents=True, exist_ok=True)
        self.report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s | %(message)s")
    parser = argparse.ArgumentParser(description="RSI Datasheet & Manual Hunting Harness")
    parser.add_argument("--audit-only", action="store_true", help="Audit & score corpus without downloading")
    parser.add_argument("--iterations", type=int, default=2, help="Number of RSI improvement loops")
    parser.add_argument("--max-downloads", type=int, default=60, help="Max downloads per RSI iteration")
    parser.add_argument("--target", type=int, default=TARGET_CLEAN_DOCS, help="Target clean verified docs")
    args = parser.parse_args()

    harness = RSIDatasheetHarness(target_clean_docs=args.target)
    report = harness.run_rsi_loop(
        iterations=args.iterations,
        max_downloads_per_iter=args.max_downloads,
        audit_only=args.audit_only,
    )
    summary = report["corpus_summary"]
    print(
        f"\nRSI Corpus Audit Complete:\n"
        f"  Total PDFs on disk       : {summary['total_pdfs_on_disk']}\n"
        f"  Valid PDFs               : {summary['valid_pdfs']}\n"
        f"  Newly extracted .txt     : {summary['newly_extracted_txt']}\n"
        f"  Noise flyers filtered    : {summary['non_technical_noise_filtered']}\n"
        f"  Clean verified docs      : {summary['clean_verified_docs']} / {summary['target_clean_docs']} "
        f"({'TARGET MET' if summary['target_reached'] else 'BELOW TARGET'})\n"
        f"  Composite RSI Score      : {summary['scores']['composite_rsi_score']}%\n"
        f"  By Workflow              : {summary['by_workflow']}\n"
        f"  By Discipline            : {summary['by_discipline']}\n"
    )


if __name__ == "__main__":
    main()
