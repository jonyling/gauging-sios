"""
Streamlit frontend — Dark Mode SI-OS Governance & Quotation Cockpit.

Run with:
  streamlit run main.py

Ensure the FastAPI backend is running (see README).
"""

from __future__ import annotations

import os
from pathlib import Path

import httpx
import streamlit as st
from dotenv import load_dotenv

load_dotenv()

API_BASE = os.getenv("API_BASE_URL", "http://127.0.0.1:8000").rstrip("/")

st.set_page_config(
    page_title="Gauging SI-OS",
    page_icon="📋",
    layout="wide",
)

st.title("Gauging & Automation — SI-OS Governance & Quotation Cockpit")
st.caption(
    "Ontology-governed RFQ-to-Quote · Flow · Level · Pressure · Temperature · Tank Gauging"
)

# Session state for chat history
if "messages" not in st.session_state:
    st.session_state.messages = []
if "last_quote" not in st.session_state:
    st.session_state.last_quote = None


def check_api() -> dict | None:
    try:
        r = httpx.get(f"{API_BASE}/api/health", timeout=5.0)
        r.raise_for_status()
        return r.json()
    except Exception as exc:
        st.sidebar.error(f"API unreachable: {exc}")
        return None


health = check_api()
with st.sidebar:
    st.header("Settings")
    customer = st.text_input("Customer name", value="ABC Pte Ltd")
    project = st.text_input("Project / RFQ title", value="Instrument Upgrade")
    quantity = st.number_input("Default quantity", min_value=1, value=1, step=1)
    include_pricing = st.checkbox("Include pricing", value=True)
    generate_pdf = st.checkbox(
        "Generate PDF proposal (saved to data/proposals/)",
        value=True,
        help="Final customer deliverable is the PDF file.",
    )
    st.divider()
    st.subheader("SI-OS Commercial Context")
    outdoor_sales_briefed = st.checkbox("Outdoor Sales briefed?", value=False)
    project_stage = st.selectbox(
        "Project stage",
        ["Unknown", "Budgetary", "Active_Tender", "Urgent_Replacement", "Repeat_Spare"],
    )
    price_sensitivity = st.selectbox(
        "Price sensitivity",
        ["Unknown", "High_Competitive", "Balanced", "Spec_Driven"],
    )
    is_special_project_discount = st.checkbox(
        "Special project / special discount (Tier 3 → GM)", value=False
    )

    if health:
        llm_badge = (
            f"{health.get('llm_model', 'offline')} ({health.get('llm_provider', 'Offline')})"
            if health.get("llm_configured")
            else "Offline Fallback (No API Key)"
        )
        st.success(f"API connected · LLM: **{llm_badge}**")
        if health.get("rag_index_stale"):
            st.warning(
                f"RAG index is **stale** ({health.get('datasheet_count', 0)} files, "
                f"{health.get('rag_chunks_indexed', 0)} chunks indexed). "
                "Running discipline-filtered keyword search + LLM BOM curation."
            )
        else:
            st.caption(
                f"RAG: {health.get('rag_chunks_indexed', '?')} chunks from "
                f"{health.get('datasheet_count', '?')} datasheets"
            )
        with st.expander("Backend health JSON", expanded=False):
            st.json(health)
        if st.button("Download datasheets (Gauging site)"):
            with st.spinner("Harvesting PDFs from gauging.com.sg…"):
                resp = httpx.post(
                    f"{API_BASE}/api/datasheets/harvest",
                    params={"extract_text": True, "reindex": True},
                    timeout=600.0,
                )
                if resp.is_success:
                    data = resp.json()
                    st.success(data.get("harvest_summary", "Harvest complete"))
                    with st.expander("Harvest details"):
                        st.json(data.get("harvest_report", {}))
                else:
                    st.error(resp.text)
        if st.button("Rebuild RAG index"):
            with st.spinner("Indexing datasheets…"):
                resp = httpx.post(f"{API_BASE}/api/datasheets/reindex-only", timeout=120.0)
                if resp.is_success:
                    st.info(resp.json())
                else:
                    st.error(resp.text)
    else:
        st.warning("Start backend: `uvicorn app.main:app --reload`")


def _render_kpi_card(container, label: str, value: str, badge: str = "") -> None:
    with container.container(border=True):
        st.caption(label.upper())
        st.markdown(f"#### {badge} {value}".strip())


# Chat history
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

# User input
if prompt := st.chat_input("Describe customer requirements (instruments, range, Ex rating, qty…)"):
    st.session_state.messages.append({"role": "user", "content": prompt})

    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        try:
            payload = {
                "customer_name": customer,
                "project_name": project,
                "requirements_text": prompt,
                "quantity_hint": int(quantity),
                "include_pricing": include_pricing,
                "generate_pdf": generate_pdf,
                "outdoor_sales_briefed": outdoor_sales_briefed,
                "project_stage": project_stage,
                "price_sensitivity": price_sensitivity,
                "is_special_project_discount": is_special_project_discount,
            }
            resp = httpx.post(
                f"{API_BASE}/api/quote/draft",
                json=payload,
                timeout=300.0,
            )
            resp.raise_for_status()
            data = resp.json()
            st.session_state.last_quote = data

            gov = data.get("governance_report")
            if gov:
                st.markdown(f"### 🛡️ SI-OS Ontology Governance Cockpit · `{data.get('quote_id', '')}`")
                c1, c2, c3, c4 = st.columns(4)
                _render_kpi_card(c1, "Routing Dept", gov.get("routing_department", "Indoor Sales"), "🧭")
                _render_kpi_card(
                    c2,
                    "Required GP Floor",
                    f"≥ {gov.get('required_gp_floor_pct', 25.0):.0f}%",
                    "📊",
                )
                _render_kpi_card(
                    c3,
                    "Sizing Authority",
                    "Principal Confirm"
                    if gov.get("sizing_authority") == "Principal_Confirmation_Recommended"
                    else "G&A Engineering",
                    "📐",
                )
                blocked = bool(gov.get("release_blocked"))
                _render_kpi_card(
                    c4,
                    "Release Status",
                    "BLOCKED (Draft)" if blocked else "CLEAR TO SEND",
                    "🚫" if blocked else "✅",
                )

                st.caption(
                    f"Data Tier: `{gov.get('data_tier', 'Tier_2_Internal_Operational')}` · "
                    f"Sizing Policy: {gov.get('sizing_authority_reason', '')}"
                )

                if gov.get("principal_cofunding_action"):
                    st.error(f"🤝 **URGENT GM ACTION — {gov['principal_cofunding_action']}**")

                if gov.get("pdf_watermark"):
                    st.error(f"🚫 {gov['pdf_watermark']}")

                if gov.get("catalog_gap_alert"):
                    st.error(f"📦 {gov['catalog_gap_alert']}")

                if gov.get("excluded_products"):
                    ex_list = ", ".join(
                        f"`{p.get('product_code')}` ({p.get('title', '')})"
                        for p in gov["excluded_products"]
                    )
                    st.error(f"🛑 **Physics-Quarantined SKUs (removed before pricing):** {ex_list}")

                if gov.get("physics_alerts"):
                    st.markdown("**⚠️ Engineering Physics & Standards Guardrails**")
                    for alert in gov["physics_alerts"]:
                        sev = alert.get("severity", "WARNING")
                        flagged = alert.get("flagged_product_codes") or []
                        flag_txt = f" · Flagged SKUs: `{', '.join(flagged)}`" if flagged else ""
                        msg = f"**[{sev}] {alert.get('title', '')}**{flag_txt}\n\n{alert.get('message', '')}"
                        if sev == "CRITICAL":
                            st.error(msg)
                        else:
                            st.warning(msg)

                if gov.get("system_scope_components"):
                    st.markdown("**🧩 Integrated System & Buy-Out Scope Components**")
                    for comp in gov["system_scope_components"]:
                        st.info(comp)

                if gov.get("gm_approval_triggers"):
                    st.markdown("**🔐 Mandatory GM Approval Gates**")
                    for gate in gov["gm_approval_triggers"]:
                        st.warning(f"**{gate.get('gate_id')} — {gate.get('name')}:** {gate.get('reason')}")

                col_sales, col_eng = st.columns(2)
                with col_sales:
                    if gov.get("outdoor_sales_brief_card"):
                        with st.expander(
                            f"📋 Outdoor Sales Brief Card ({len(gov['outdoor_sales_brief_card'])} questions)",
                            expanded=True,
                        ):
                            for idx, q in enumerate(gov["outdoor_sales_brief_card"], 1):
                                st.markdown(f"{idx}. {q}")
                with col_eng:
                    if gov.get("engineering_clarifications"):
                        with st.expander(
                            f"🔧 Engineering Clarifications ({len(gov['engineering_clarifications'])} items)",
                            expanded=True,
                        ):
                            for idx, q in enumerate(gov["engineering_clarifications"], 1):
                                st.markdown(f"{idx}. {q}")

                if gov.get("cross_sell_opportunities"):
                    st.markdown("**🚀 Strategic Cross-Sell & Verified Moats**")
                    for op in gov["cross_sell_opportunities"]:
                        st.info(
                            f"**{op.get('pillar_name')}** (`{', '.join(op.get('commercial_models', []))}`)\n\n"
                            f"{op.get('recommended_addon', '')}"
                        )
                    if gov.get("leveraged_moats"):
                        st.caption("Verified G&A Moats Applicable: " + ", ".join(gov["leveraged_moats"]))

                ver = data.get("verification_scorecard")
                if ver:
                    st.markdown(
                        f"**✅ Automated Verification Scorecard (`VER-01`..`VER-05`) — "
                        f"{ver.get('passed_count', 0)}/{ver.get('total_count', 5)} PASS "
                        f"(`{ver.get('overall_status', 'N/A')}`)**"
                    )
                    v_rows = [
                        "| Check | Materiality | Status | Finding |",
                        "| :--- | :---: | :---: | :--- |",
                    ]
                    for chk in ver.get("checks", []):
                        badge = {"PASS": "✅ PASS", "WARN": "⚠️ WARN", "FAIL": "❌ FAIL"}.get(
                            chk.get("status", ""), chk.get("status", "")
                        )
                        v_rows.append(
                            f"| `{chk.get('check_id')}` {chk.get('title', '')} | "
                            f"{chk.get('materiality', '')} | {badge} | {chk.get('detail', '')} |"
                        )
                    st.markdown("\n".join(v_rows))

                st.divider()

            req = data.get("structured_requirements", {})
            with st.expander("Parsed requirements", expanded=False):
                st.json(req)

            meta = data.get("metadata", {})
            if meta.get("rag_chunk_count"):
                st.caption(f"RAG index: {meta['rag_chunk_count']} chunks searched")
            if gov and gov.get("expanded_rag_terms"):
                st.caption(
                    "Pre-RAG Physics Expansion Terms: `"
                    + ", ".join(gov["expanded_rag_terms"])
                    + "`"
                )

            st.markdown("**Matching products (RAG — surviving physics filter)**")
            matched = data.get("matched_products", [])
            if not matched:
                st.info("No surviving datasheets matched this specification — see Catalog Coverage Gap above.")
            for p in matched:
                brand_txt = f" · _{p['brand']}_" if p.get("brand") else ""
                st.markdown(
                    f"- **{p['product_code']}** — {p.get('title', '')}{brand_txt} "
                    f"(score: {p.get('relevance_score', 'n/a')}) · `{p.get('source_file', '')}`"
                )
                if p.get("excerpt"):
                    with st.expander(f"Datasheet excerpt: {p['product_code']}", expanded=False):
                        st.text(p["excerpt"][:900])

            if data.get("line_items"):
                st.markdown("**Draft line items (Customer Sell Prices — TBD where unpriced)**")
                rows = [
                    "| Product Code | Description | Qty | Unit Sell (SGD) | Line Total (SGD) |",
                    "| :--- | :--- | :---: | :---: | :---: |",
                ]
                for li in data["line_items"]:
                    up = f"{li['unit_price']:,.2f}" if li.get("unit_price") is not None else "TBD"
                    lt = f"{li['line_total']:,.2f}" if li.get("line_total") is not None else "TBD"
                    rows.append(
                        f"| `{li['product_code']}` | {str(li.get('description', ''))[:55]} | "
                        f"{li.get('quantity', 1)} | {up} | {lt} |"
                    )
                st.markdown("\n".join(rows))

                k1, k2 = st.columns(2)
                sub_val = (
                    f"{data['subtotal']:,.2f} {data.get('currency', 'SGD')}"
                    if data.get("subtotal") is not None
                    else "TBD"
                )
                _render_kpi_card(k1, "Quote Subtotal (Sell)", sub_val, "💰")
                gp_val = (
                    f"{meta['quote_gross_margin_pct']:.1f}%"
                    if meta.get("quote_gross_margin_pct") is not None
                    else "Restricted / TBD"
                )
                _render_kpi_card(k2, "Est. Gross Margin (Internal)", gp_val, "📈")

            st.markdown("**Customer-Ready Proposal Draft (Tier 1 Clean)**")
            st.markdown(data.get("proposal_draft", ""))

            dl1, dl2 = st.columns(2)
            if data.get("pdf_path") and Path(data["pdf_path"]).exists():
                with dl1:
                    st.download_button(
                        label="📄 Download Customer-Ready Draft PDF",
                        data=Path(data["pdf_path"]).read_bytes(),
                        file_name=Path(data["pdf_path"]).name,
                        mime="application/pdf",
                        key=f"dl_cust_{data.get('quote_id', 'latest')}",
                    )
            if data.get("internal_review_pdf_path") and Path(data["internal_review_pdf_path"]).exists():
                with dl2:
                    st.download_button(
                        label="🛡️ Download Internal SI-OS Review Sheet PDF",
                        data=Path(data["internal_review_pdf_path"]).read_bytes(),
                        file_name=Path(data["internal_review_pdf_path"]).name,
                        mime="application/pdf",
                        key=f"dl_int_{data.get('quote_id', 'latest')}",
                    )

            summary = (
                f"Evaluated **{len(matched)}** surviving product(s) · "
                f"Routing: **{gov.get('routing_department', 'Indoor Sales') if gov else 'Indoor Sales'}** · "
                f"Sizing: **{gov.get('sizing_authority', 'GA_Engineering_Sizing') if gov else 'GA_Engineering_Sizing'}** · "
                f"Status: **{'BLOCKED (Draft)' if gov and gov.get('release_blocked') else 'Ready'}**."
            )
            st.session_state.messages.append({"role": "assistant", "content": summary})
            st.markdown(summary)

        except httpx.HTTPStatusError as exc:
            st.error(f"API error: {exc.response.text}")
        except Exception as exc:
            st.error(f"Request failed: {exc}")

# Persisted Human Sign-Off & Audit Log controls for latest quote
if st.session_state.last_quote:
    last_q = st.session_state.last_quote
    with st.expander(f"✍️ Record GM / Project Lead Sign-Off ({last_q.get('quote_id', 'Latest')})", expanded=False):
        with st.form("human_signoff_form"):
            approver = st.text_input("Signed off by", value="General Manager")
            decision = st.selectbox(
                "Decision",
                ["APPROVED", "APPROVED_WITH_CONDITIONS", "ESCALATED_TO_PRINCIPAL", "REJECTED"],
            )
            notes = st.text_area(
                "Sign-off notes (e.g., Emerson agreed to 2.5% co-funding; release approved)"
            )
            submitted = st.form_submit_button("Record Sign-Off in Audit Log")
            if submitted:
                try:
                    r = httpx.post(
                        f"{API_BASE}/api/quote/signoff",
                        json={
                            "quote_id": last_q.get("quote_id", "UNKNOWN"),
                            "decision": decision,
                            "signed_off_by": approver,
                            "notes": notes,
                        },
                        timeout=15.0,
                    )
                    r.raise_for_status()
                    st.success(f"Recorded `{decision}` for `{last_q.get('quote_id')}` in `data/quote_audit_log.csv`.")
                except Exception as exc:
                    st.error(f"Failed to record sign-off: {exc}")

    with st.expander("Raw API response (debug)", expanded=False):
        st.json(last_q)
