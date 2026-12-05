"""Auron AI | Oraczen — Enterprise Post-Call Verification & Deal Health App."""

from __future__ import annotations

import html
import os
from datetime import date, timedelta

import streamlit as st
from dotenv import load_dotenv

load_dotenv()

from extractor import (
    BRIGHTCART_TRANSCRIPT,
    SAMPLE_TRANSCRIPTS,
    CallAnalysis,
    build_brightcart_analysis,
    compute_effective_health_score,
    extract_deterministic,
    extract_with_llm,
    filter_calls_by_date,
    get_sample_analysis,
    local_today,
    now_label,
)

st.set_page_config(
    page_title="Auron AI | Oraczen Call Intelligence",
    page_icon="🟠",
    layout="wide",
)

AURON_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');

:root {
    --auron-bg: #F5F5F7;
    --auron-surface: #FFFFFF;
    --auron-glass: rgba(255, 255, 255, 0.84);
    --auron-ink: #14151A;
    --auron-muted: #6B7280;
    --auron-eyebrow: #8A8F9E;
    --auron-amber: #E99A46;
    --auron-border: #E5E7EB;
    --auron-emerald: #10B981;
}

.stApp {
    background:
        radial-gradient(circle at 88% 4%, rgba(233, 154, 70, 0.14) 0%, rgba(245, 245, 247, 0) 38%),
        radial-gradient(circle at 12% 18%, rgba(233, 154, 70, 0.06) 0%, rgba(245, 245, 247, 0) 32%),
        var(--auron-bg);
    color: var(--auron-ink);
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
}

[data-testid="stHeader"] {
    background: transparent;
}

[data-testid="stSidebar"] {
    background-color: #FFFFFF;
    border-right: 1px solid var(--auron-border);
}

/* Segmented Pill Switcher for 2-Persona Role Navigation */
.stTabs [data-baseweb="tab-list"] {
    gap: 0.35rem !important;
    background: rgba(255, 255, 255, 0.78) !important;
    backdrop-filter: blur(12px);
    -webkit-backdrop-filter: blur(12px);
    border: 1px solid #E5E7EB !important;
    border-radius: 999px !important;
    padding: 4px !important;
    width: fit-content !important;
    box-shadow: 0 4px 14px rgba(15, 23, 42, 0.04) !important;
    margin-bottom: 1rem !important;
}

.stTabs button[role="tab"],
.stTabs [data-baseweb="tab"] {
    background: transparent !important;
    border: 1px solid transparent !important;
    border-radius: 999px !important;
    padding: 0.45rem 1.15rem !important;
    color: #6B7280 !important;
    font-weight: 600 !important;
    font-size: 0.88rem !important;
    height: auto !important;
    outline: none !important;
    box-shadow: none !important;
    transition: all 0.16s ease !important;
}

.stTabs button[role="tab"]:hover,
.stTabs [data-baseweb="tab"]:hover {
    color: #14151A !important;
    background: rgba(243, 244, 246, 0.75) !important;
}

.stTabs button[role="tab"]:focus,
.stTabs button[role="tab"]:focus-visible,
.stTabs [data-baseweb="tab"]:focus,
.stTabs [data-baseweb="tab"]:focus-visible {
    outline: none !important;
    box-shadow: none !important;
}

.stTabs button[role="tab"][aria-selected="true"],
.stTabs [data-baseweb="tab"][aria-selected="true"] {
    background: linear-gradient(135deg, #FFF7ED 0%, #FFFFFF 100%) !important;
    color: #B45309 !important;
    border: 1px solid rgba(233, 154, 70, 0.55) !important;
    box-shadow: 0 2px 10px rgba(233, 154, 70, 0.16) !important;
}

.stTabs [data-baseweb="tab-highlight"],
.stTabs [data-baseweb="tab-border"] {
    display: none !important;
}

/* Crisp Glassmorphic Containers */
[data-testid="stVerticalBlockBorderWrapper"] {
    background: var(--auron-glass);
    backdrop-filter: blur(16px);
    -webkit-backdrop-filter: blur(16px);
    border: 1px solid rgba(229, 231, 235, 0.9) !important;
    box-shadow: 0 8px 26px rgba(15, 23, 42, 0.045);
    border-radius: 20px !important;
    padding: 0.45rem 0.55rem;
}

.stButton > button {
    border-radius: 999px;
    font-weight: 600;
    font-size: 0.84rem;
    border: 1px solid var(--auron-border);
    transition: all 0.16s ease;
}

.stButton > button[kind="primary"] {
    background-color: #14151A;
    color: #FFFFFF;
    border-color: #14151A;
}

.stButton > button[kind="primary"]:hover {
    background-color: #2B2D36;
    border-color: #2B2D36;
}

/* Header & Eyebrow */
.auron-eyebrow {
    display: inline-flex;
    align-items: center;
    gap: 0.4rem;
    font-size: 0.74rem;
    font-weight: 700;
    letter-spacing: 0.1em;
    text-transform: uppercase;
    color: #B4712B;
    margin-bottom: 0.25rem;
}

.auron-dot {
    width: 7px;
    height: 7px;
    border-radius: 999px;
    background: var(--auron-amber);
    display: inline-block;
}

.auron-hero-title {
    font-size: 1.9rem;
    font-weight: 700;
    letter-spacing: -0.025em;
    color: var(--auron-ink);
    margin: 0 0 0.2rem 0;
    line-height: 1.15;
}

.auron-hero-accent {
    color: var(--auron-amber);
}

.auron-subtext {
    color: var(--auron-muted);
    font-size: 0.92rem;
    margin-bottom: 0.85rem;
}

/* Account Header Card */
.auron-record-card {
    background: rgba(255, 255, 255, 0.9);
    backdrop-filter: blur(14px);
    border: 1px solid #E5E7EB;
    border-radius: 20px;
    padding: 1rem 1.25rem;
    box-shadow: 0 6px 22px rgba(15, 23, 42, 0.04);
    margin-bottom: 1rem;
}

.auron-record-top {
    display: flex;
    align-items: center;
    justify-content: space-between;
    flex-wrap: wrap;
    gap: 0.75rem;
}

.auron-record-id {
    display: flex;
    align-items: center;
    gap: 0.85rem;
}

.auron-app-tile {
    width: 44px;
    height: 44px;
    border-radius: 14px;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 1.25rem;
    background: #EEF2FF;
    color: #4F46E5;
    border: 1px solid #E0E7FF;
}

.auron-pill {
    display: inline-flex;
    align-items: center;
    gap: 0.3rem;
    padding: 0.22rem 0.65rem;
    border-radius: 999px;
    font-size: 0.76rem;
    font-weight: 600;
    border: 1px solid #E5E7EB;
    background: #FFFFFF;
    color: #4B5563;
}

.pill-amber   { background: #FEF3E2; border-color: #FBD9A5; color: #B46314; }
.pill-emerald { background: #ECFDF5; border-color: #A7F3D0; color: #047857; }
.pill-blue    { background: #EFF6FF; border-color: #BFDBFE; color: #1D4ED8; }
.pill-red     { background: #FEF2F2; border-color: #FECACA; color: #B91C1C; }

.auron-mini-stats {
    display: flex;
    gap: 0.65rem;
    flex-wrap: wrap;
}

.auron-mini-stat {
    background: #F8FAFC;
    border: 1px solid #E2E8F0;
    border-radius: 14px;
    padding: 0.45rem 0.85rem;
    min-width: 96px;
}

.auron-mini-stat .val {
    font-weight: 700;
    font-size: 1rem;
    color: var(--auron-ink);
}

.auron-mini-stat .lbl {
    font-size: 0.72rem;
    color: var(--auron-muted);
}

/* Vertical Glassmorphic Credit-Card Signal Card */
.signal-vcard-shell {
    background: linear-gradient(155deg, rgba(255, 255, 255, 0.96) 0%, rgba(252, 249, 245, 0.86) 100%);
    backdrop-filter: blur(18px);
    -webkit-backdrop-filter: blur(18px);
    border: 1px solid #E5E7EB;
    border-radius: 22px;
    padding: 1.05rem 1.05rem 0.95rem 1.05rem;
    box-shadow: 0 10px 28px rgba(15, 23, 42, 0.05);
    min-height: 365px;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    margin-bottom: 0.55rem;
    position: relative;
    overflow: hidden;
    transition: border-color 0.2s ease, box-shadow 0.2s ease;
}

.signal-vcard-confirmed {
    background: linear-gradient(155deg, rgba(255, 255, 255, 0.98) 0%, rgba(236, 253, 245, 0.78) 100%);
    border: 1.5px solid #10B981;
    box-shadow: 0 10px 28px rgba(16, 185, 129, 0.12);
}

.signal-vcard-edited {
    background: linear-gradient(155deg, rgba(255, 255, 255, 0.98) 0%, rgba(239, 246, 255, 0.78) 100%);
    border: 1.5px solid #3B82F6;
    box-shadow: 0 10px 28px rgba(59, 130, 246, 0.10);
}

.signal-vcard-head {
    display: flex;
    align-items: center;
    justify-content: space-between;
    margin-bottom: 0.8rem;
}

.signal-icon-tile {
    width: 38px;
    height: 38px;
    border-radius: 12px;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 1.05rem;
    font-weight: 700;
}

.tile-purple { background: #EDE9FE; color: #6D28D9; }
.tile-green  { background: #DCFCE7; color: #15803D; }
.tile-red    { background: #FEE2E2; color: #DC2626; }

.signal-kicker {
    font-size: 0.72rem;
    font-weight: 700;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    color: var(--auron-eyebrow);
    margin-bottom: 0.3rem;
}

.signal-value {
    font-size: 0.98rem;
    font-weight: 600;
    line-height: 1.4;
    color: var(--auron-ink);
    margin-bottom: 0.65rem;
}

.anchor-chip {
    display: inline-flex;
    align-items: center;
    gap: 0.3rem;
    padding: 0.24rem 0.6rem;
    border-radius: 8px;
    background: #F1F5F9;
    border: 1px solid #E2E8F0;
    font-size: 0.75rem;
    font-weight: 600;
    color: #334155;
    margin-bottom: 0.65rem;
}

.auron-quote-box {
    background: #F4F5F7;
    border-radius: 10px;
    padding: 0.6rem 0.75rem;
    font-style: italic;
    font-size: 0.82rem;
    line-height: 1.4;
    color: #475569;
    border-left: 3.5px solid #10B981;
    max-height: 108px;
    overflow-y: auto;
}

.stripe-purple { border-left-color: #7C3AED; }
.stripe-green  { border-left-color: #10B981; }
.stripe-red    { border-left-color: #DC2626; }

.signal-vcard-foot {
    margin-top: 0.75rem;
    font-size: 0.75rem;
    color: var(--auron-muted);
    display: flex;
    align-items: center;
    justify-content: space-between;
}

.rep-edit-diff {
    margin-bottom: 0.6rem;
    padding: 0.42rem 0.6rem;
    border-radius: 9px;
    background: #EFF6FF;
    border: 1px solid #BFDBFE;
    font-size: 0.75rem;
    color: #1E3A8A;
}

.auron-section-label {
    font-size: 0.73rem;
    font-weight: 700;
    letter-spacing: 0.09em;
    text-transform: uppercase;
    color: var(--auron-eyebrow);
    margin: 0.45rem 0 0.55rem 0;
}

.stakeholder-row {
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding: 0.52rem 0.2rem;
    border-bottom: 1px solid #F1F5F9;
}

.stakeholder-row:last-child { border-bottom: none; }

.avatar-circle {
    width: 34px;
    height: 34px;
    border-radius: 999px;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    color: #FFFFFF;
    font-weight: 700;
    font-size: 0.76rem;
    flex-shrink: 0;
}

.agent-badge {
    width: 38px;
    height: 38px;
    border-radius: 999px;
    background: linear-gradient(135deg, #F4AF62 0%, #E28B34 100%);
    color: #FFFFFF;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    font-size: 1.05rem;
    flex-shrink: 0;
}

.num-chip {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    width: 20px;
    height: 20px;
    border-radius: 6px;
    background: #FDF3E7;
    color: #C97622;
    font-weight: 700;
    font-size: 0.74rem;
    margin-right: 0.45rem;
}

.gate-banner-locked {
    background: #FFFBEB;
    border: 1px solid #FDE68A;
    color: #92400E;
    border-radius: 12px;
    padding: 0.65rem 0.8rem;
    font-size: 0.82rem;
    font-weight: 600;
    margin: 0.65rem 0;
}

.gate-banner-ready {
    background: #ECFDF5;
    border: 1px solid #A7F3D0;
    color: #065F46;
    border-radius: 12px;
    padding: 0.65rem 0.8rem;
    font-size: 0.82rem;
    font-weight: 600;
    margin: 0.65rem 0;
}

.risk-bar-row {
    margin-bottom: 0.85rem;
}

.risk-bar-top {
    display: flex;
    justify-content: space-between;
    font-size: 0.87rem;
    font-weight: 600;
    color: var(--auron-ink);
    margin-bottom: 0.25rem;
}

.risk-bar-track {
    width: 100%;
    height: 8px;
    border-radius: 999px;
    background: #E2E8F0;
    overflow: hidden;
}

.risk-bar-fill-high     { height: 100%; border-radius: 999px; background: #EA580C; }
.risk-bar-fill-critical { height: 100%; border-radius: 999px; background: #DC2626; }
.risk-bar-fill-medium   { height: 100%; border-radius: 999px; background: #E99A46; }
.risk-bar-fill-gate     { height: 100%; border-radius: 999px; background: #64748B; }

.risk-bar-sub {
    font-size: 0.77rem;
    color: var(--auron-muted);
    margin-top: 0.22rem;
}
</style>
"""


def _init_state() -> None:
    if "analysis" not in st.session_state:
        st.session_state.analysis = build_brightcart_analysis()
    if "analysis_rev" not in st.session_state:
        st.session_state.analysis_rev = 0
    if "editing_key" not in st.session_state:
        st.session_state.editing_key = None
    if "audit_log" not in st.session_state:
        st.session_state.audit_log = []
    if "email_sent" not in st.session_state:
        st.session_state.email_sent = False
    if "crm_synced" not in st.session_state:
        st.session_state.crm_synced = False
    if "manager_actions" not in st.session_state:
        st.session_state.manager_actions = {"exec_intro": False, "deal_desk": False}
    if "coaching_notes" not in st.session_state:
        st.session_state.coaching_notes = []
    if "verified_accounts" not in st.session_state:
        st.session_state.verified_accounts = set()


def _reset_with_analysis(new_analysis: CallAnalysis) -> None:
    st.session_state.analysis = new_analysis
    st.session_state.analysis_rev = st.session_state.get("analysis_rev", 0) + 1
    st.session_state.editing_key = None
    st.session_state.audit_log = []
    st.session_state.email_sent = False
    st.session_state.crm_synced = False
    st.session_state.manager_actions = {"exec_intro": False, "deal_desk": False}
    st.session_state.coaching_notes = []


def _browser_tz() -> tuple[str | None, int | None]:
    return getattr(st.context, "timezone", None), getattr(st.context, "timezone_offset", None)


def _browser_now_label() -> str:
    tz_name, tz_offset = _browser_tz()
    return now_label(tz_name=tz_name, tz_offset_minutes=tz_offset)


def _browser_today() -> date:
    tz_name, tz_offset = _browser_tz()
    return local_today(tz_name=tz_name, tz_offset_minutes=tz_offset)


def _record_audit(message: str) -> None:
    st.session_state.audit_log.append(f"[{_browser_now_label()}] {message}")


def _render_html(markup: str) -> None:
    """Render multi-line HTML without leading spaces so CommonMark never turns it into a code block."""
    clean = "\n".join(line.lstrip() for line in markup.splitlines() if line.strip())
    st.markdown(clean, unsafe_allow_html=True)


def _signal_visuals(sig_key: str) -> tuple[str, str, str, str]:
    """Return (icon, tile_class, stripe_class, short_kicker) per signal type."""
    mapping = {
        "decision_maker": ("👤", "tile-purple", "stripe-purple", "Economic Decision Maker"),
        "pricing": ("$", "tile-green", "stripe-green", "Pricing & Commercials"),
        "timeline": ("⚠", "tile-red", "stripe-red", "Critical Timeline & Blockers"),
    }
    return mapping.get(sig_key, ("•", "tile-purple", "stripe-purple", "Extracted Signal"))


def _status_pill_html(status: str) -> str:
    if status == "confirmed":
        return '<span class="auron-pill pill-emerald">✓ Confirmed</span>'
    if status == "edited":
        return '<span class="auron-pill pill-blue">✎ Edited</span>'
    return '<span class="auron-pill pill-amber">Needs verification</span>'


def _resolve_api_key(provider: str, manual_key: str) -> str:
    """Resolve API key from manual UI input, .env/environment, or Streamlit secrets."""
    if manual_key.strip():
        return manual_key.strip()
    env_name = f"{provider.upper()}_API_KEY"
    env_val = os.environ.get(env_name, "").strip()
    if env_val:
        return env_val
    try:
        secret_val = st.secrets.get(env_name, "")
        return str(secret_val).strip() if secret_val else ""
    except Exception:  # noqa: BLE001
        return ""


def _render_sidebar() -> None:
    with st.sidebar:
        st.markdown(
            '<div class="auron-eyebrow"><span class="auron-dot"></span> AURON AI · ORACZEN</div>',
            unsafe_allow_html=True,
        )
        st.markdown("### Call Workspace")

        analysis: CallAnalysis = st.session_state.analysis
        if all(s.status != "pending" for s in analysis.signals):
            st.session_state.verified_accounts.add(analysis.account)

        today = _browser_today()
        date_preset = st.selectbox(
            "Filter Calls by Calendar",
            ["Today", "Past 7 days", "Past 30 days", "Custom"],
            index=2,
        )
        start_d: date | None = None
        end_d: date | None = None
        if date_preset == "Custom":
            picked = st.date_input(
                "Select Date Range",
                value=(today - timedelta(days=30), today),
            )
            if isinstance(picked, tuple) and len(picked) == 2:
                start_d, end_d = picked
            elif isinstance(picked, tuple) and len(picked) == 1:
                start_d = end_d = picked[0]
            elif isinstance(picked, date):
                start_d = end_d = picked

        filtered_calls = filter_calls_by_date(date_preset, today=today, start_date=start_d, end_date=end_d)
        call_meta_map = {item["label"]: item for item in filtered_calls}

        need_attention = sum(
            1 for item in filtered_calls if item["account"] not in st.session_state.verified_accounts
        )
        if filtered_calls:
            st.caption(f"{len(filtered_calls)} call(s) found · {need_attention} need attention")
        else:
            st.info("No calls recorded in this date window.")

        def _format_call_option(opt: str) -> str:
            if opt == "Analyze Custom Transcript":
                return "➕ Analyze Custom Transcript"
            item = call_meta_map[opt]
            when_str = "Today" if item["days_ago"] == 0 else f"{item['days_ago']}d ago"
            is_done = item["account"] in st.session_state.verified_accounts
            status_tag = "✓ Verified" if is_done else f"⚠ {item['attention']}"
            return f"{opt} · {when_str} · {status_tag}"

        radio_options = [*list(call_meta_map.keys()), "Analyze Custom Transcript"]
        source_mode = st.radio(
            "Calls Needing Attention",
            radio_options,
            index=0,
            format_func=_format_call_option,
        )

        if source_mode != "Analyze Custom Transcript":
            target_account = SAMPLE_TRANSCRIPTS[source_mode]["account"]
            if st.session_state.analysis.account != target_account:
                _reset_with_analysis(get_sample_analysis(source_mode))
                st.rerun()
            if st.button("Reset Call State", use_container_width=True):
                st.session_state.verified_accounts.discard(target_account)
                _reset_with_analysis(get_sample_analysis(source_mode))
                st.rerun()
        else:
            account_name = st.text_input("Account Name", value="Acme Corp")
            default_custom = "\n".join(f"{t['speaker']}: {t['text']}" for t in BRIGHTCART_TRANSCRIPT)
            raw_transcript = st.text_area(
                "Transcript (Speaker: Text per line)",
                value=default_custom,
                height=190,
            )
            extractor_choice = st.selectbox(
                "Extraction Engine",
                ["Standard Grounded Extractor", "Sarvam", "Gemini", "OpenAI"],
            )
            resolved_key = ""
            if extractor_choice in ("Sarvam", "Gemini", "OpenAI"):
                resolved_key = _resolve_api_key(extractor_choice, "")
                if not resolved_key:
                    manual_key = st.text_input(f"{extractor_choice} API Key", type="password")
                    resolved_key = _resolve_api_key(extractor_choice, manual_key)

            if st.button("Analyze Transcript", type="primary", use_container_width=True):
                if not raw_transcript.strip():
                    st.error("Please paste a transcript first.")
                elif extractor_choice == "Standard Grounded Extractor":
                    _reset_with_analysis(extract_deterministic(raw_transcript, account=account_name))
                    st.rerun()
                elif not resolved_key:
                    st.error(f"Enter a {extractor_choice} API key or choose Standard Grounded Extractor.")
                else:
                    try:
                        with st.spinner(f"Extracting verified signals via {extractor_choice}..."):
                            result = extract_with_llm(raw_transcript, extractor_choice, resolved_key)
                            if account_name.strip() and result.account in ("Custom Account", "Acme Corp"):
                                result.account = account_name.strip()
                                result.email_subject = result.email_subject.replace("Custom Account", result.account)
                                result.email_body = result.email_body.replace("Custom Account", result.account)
                        _reset_with_analysis(result)
                        st.rerun()
                    except Exception as exc:  # noqa: BLE001
                        safe_msg = str(exc).replace(resolved_key, "***") if resolved_key else str(exc)
                        st.error(f"Extraction failed ({type(exc).__name__}): {safe_msg}")

        st.divider()
        analysis: CallAnalysis = st.session_state.analysis
        verified_count = sum(1 for s in analysis.signals if s.status != "pending")
        st.metric("Verification Progress", f"{verified_count} / {len(analysis.signals)}")
        st.caption(f"Account: {analysis.account} · {analysis.duration}")


def _render_account_banner(analysis: CallAnalysis, *, is_manager: bool = False) -> None:
    score, level = compute_effective_health_score(analysis)
    all_verified = all(s.status != "pending" for s in analysis.signals)
    pill_cls = "pill-red" if level == "HIGH RISK" else ("pill-amber" if level == "MEDIUM RISK" else "pill-emerald")
    forecast_pill = (
        '<span class="auron-pill pill-emerald">Forecast Verified · 3/3 Grounded</span>'
        if all_verified
        else '<span class="auron-pill pill-amber">Forecast Gated · Pending Verification</span>'
    )
    acct = html.escape(analysis.account)
    contact = html.escape(analysis.contact)
    rep = html.escape(analysis.rep_name)
    stage = html.escape(
        analysis.proposed_stage.split("->")[-1].strip() + " (Synced)"
        if st.session_state.crm_synced
        else analysis.current_stage
    )
    extra_pill = forecast_pill if is_manager else f'<span class="auron-pill">Attendee: {contact}</span>'
    st.markdown(
        f"""
        <div class="auron-record-card">
            <div class="auron-record-top">
                <div class="auron-record-id">
                    <div class="auron-app-tile">🏢</div>
                    <div>
                        <div style="font-size:1.2rem;font-weight:700;color:#14151A;">{acct}</div>
                        <div style="margin-top:0.25rem;display:flex;gap:0.4rem;flex-wrap:wrap;align-items:center;">
                            {extra_pill}
                            <span class="auron-pill {pill_cls}">{score}/100 · {level.title()}</span>
                            <span class="auron-pill">Rep: {rep}</span>
                            <span class="auron-pill">Stage: {stage}</span>
                        </div>
                    </div>
                </div>
                <div class="auron-mini-stats">
                    <div class="auron-mini-stat">
                        <div class="val">{html.escape(analysis.duration)}</div>
                        <div class="lbl">Call Duration</div>
                    </div>
                    <div class="auron-mini-stat">
                        <div class="val">{html.escape(analysis.acv_range)}</div>
                        <div class="lbl">Deal Value</div>
                    </div>
                    <div class="auron-mini-stat">
                        <div class="val">{sum(1 for s in analysis.signals if s.status != "pending")}/3</div>
                        <div class="lbl">Verified</div>
                    </div>
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def _render_screen_1_rep_view(analysis: CallAnalysis) -> None:
    _render_account_banner(analysis, is_manager=False)

    verified_count = sum(1 for s in analysis.signals if s.status != "pending")
    all_verified = verified_count == len(analysis.signals)

    c_left, c_right = st.columns([4, 1.3])
    with c_left:
        st.markdown(
            '<div class="auron-section-label">STEP 1 · QUICK FACT VERIFICATION (3 HIGH-IMPACT SIGNALS)</div>',
            unsafe_allow_html=True,
        )
    with c_right:
        if not all_verified:
            if st.button("✓ Confirm All 3", use_container_width=True):
                ts = _browser_now_label()
                for sig in analysis.signals:
                    if sig.status == "pending":
                        sig.status = "confirmed"
                        sig.verified_at = ts
                        _record_audit(f"{analysis.rep_name} verified '{sig.title}' ({sig.active_value})")
                st.session_state.editing_key = None
                st.rerun()
        else:
            st.markdown(
                '<div style="text-align:right;"><span class="auron-pill pill-emerald">✓ All 3 Verified</span></div>',
                unsafe_allow_html=True,
            )

    card_cols = st.columns(3, gap="medium")
    for col, sig in zip(card_cols, analysis.signals):
        icon, tile_cls, stripe_cls, kicker = _signal_visuals(sig.key)
        pill_html = _status_pill_html(sig.status)
        shell_cls = "signal-vcard-shell"
        if sig.status == "confirmed":
            shell_cls += " signal-vcard-confirmed"
        elif sig.status == "edited":
            shell_cls += " signal-vcard-edited"

        quote_badge = "🟢 Verbatim quote verified" if sig.evidence_verified else "🟡 Review in transcript"
        time_note = f"Verified {sig.verified_at}" if sig.verified_at else "Pending check"

        anchor_html = (
            f'<div class="anchor-chip">🏷️ {html.escape(sig.secondary_note)}</div>'
            if sig.secondary_note
            else ""
        )
        edit_diff_html = ""
        if sig.status == "edited" and sig.edited_value.strip():
            edit_diff_html = (
                f'<div class="rep-edit-diff">'
                f'<strong>Updated:</strong> <s>{html.escape(sig.detected)}</s> → '
                f'<strong>{html.escape(sig.active_value)}</strong></div>'
            )

        with col:
            _render_html(
                f"""
                <div class="{shell_cls}">
                    <div>
                        <div class="signal-vcard-head">
                            <div class="signal-icon-tile {tile_cls}">{icon}</div>
                            {pill_html}
                        </div>
                        <div class="signal-kicker">{html.escape(kicker)}</div>
                        <div class="signal-value">{html.escape(sig.active_value)}</div>
                        {anchor_html}
                        {edit_diff_html}
                        <div class="auron-quote-box {stripe_cls}">
                            "{html.escape(sig.evidence)}"
                        </div>
                    </div>
                    <div class="signal-vcard-foot">
                        <span>{quote_badge}</span>
                        <span>{html.escape(time_note)}</span>
                    </div>
                </div>
                """
            )

            if st.session_state.editing_key == sig.key and sig.status == "pending" and not st.session_state.crm_synced:
                rev = st.session_state.analysis_rev
                new_val = st.text_input(
                    "Edit signal value",
                    value=sig.active_value,
                    key=f"input_{sig.key}_{rev}",
                    label_visibility="collapsed",
                )
                s_col, x_col = st.columns(2)
                with s_col:
                    if st.button("Save", key=f"save_{sig.key}", type="primary", use_container_width=True):
                        sig.edited_value = new_val
                        sig.status = "edited"
                        sig.verified_at = _browser_now_label()
                        st.session_state.editing_key = None
                        _record_audit(f"{analysis.rep_name} edited '{sig.title}' ({sig.active_value})")
                        st.rerun()
                with x_col:
                    if st.button("Cancel", key=f"cancel_{sig.key}", use_container_width=True):
                        st.session_state.editing_key = None
                        st.rerun()
            else:
                b1, b2 = st.columns(2)
                with b1:
                    if sig.status == "confirmed":
                        st.button("✓ Confirmed", key=f"confirm_{sig.key}", disabled=True, use_container_width=True)
                    elif sig.status == "edited":
                        st.button("✓ Edited", key=f"confirm_{sig.key}", disabled=True, use_container_width=True)
                    elif st.button("Confirm (✓)", key=f"confirm_{sig.key}", type="primary", use_container_width=True):
                        sig.status = "confirmed"
                        sig.verified_at = _browser_now_label()
                        _record_audit(f"{analysis.rep_name} verified '{sig.title}' ({sig.active_value})")
                        st.rerun()
                with b2:
                    is_finalised = sig.status != "pending" or st.session_state.crm_synced
                    if st.button(
                        "Edit (✎)",
                        key=f"edit_{sig.key}",
                        disabled=is_finalised,
                        use_container_width=True,
                    ):
                        st.session_state.editing_key = sig.key
                        st.rerun()

    st.markdown(
        '<div class="auron-section-label" style="margin-top:1.1rem;">STEP 2 · AGENTS WRITE IT. YOU APPROVE.</div>',
        unsafe_allow_html=True,
    )

    col_email, col_crm = st.columns(2, gap="medium")

    with col_email:
        with st.container(border=True):
            status_badge = (
                '<span class="auron-pill pill-emerald">✓ Sent via Mail</span>'
                if st.session_state.email_sent
                else '<span class="auron-pill pill-amber">Ready for approval</span>'
            )
            st.markdown(
                f"""
                <div style="display:flex;align-items:center;justify-content:space-between;margin-bottom:0.6rem;">
                    <div style="display:flex;align-items:center;gap:0.65rem;">
                        <div class="agent-badge">✦</div>
                        <div>
                            <div style="font-weight:700;font-size:0.98rem;">One-Click Follow-Up Email</div>
                            <div style="font-size:0.78rem;color:#6B7280;">To {html.escape(analysis.contact)} · {html.escape(analysis.account)}</div>
                        </div>
                    </div>
                    {status_badge}
                </div>
                """,
                unsafe_allow_html=True,
            )

            att_col1, att_col2 = st.columns([3.2, 1.3])
            with att_col1:
                st.markdown(
                    f'<div style="padding-top:0.35rem;font-size:0.83rem;color:#334155;">📎 <code>{html.escape(analysis.attachment)}</code></div>',
                    unsafe_allow_html=True,
                )
            with att_col2:
                with st.popover("👁️ Preview", use_container_width=True):
                    st.markdown(f"**{analysis.attachment}**")
                    if "soc 2" in analysis.attachment.lower() or "hipaa" in analysis.attachment.lower():
                        st.caption("Verified compliance packet auto-attached from Security Vault.")
                        st.write("• Type II / security attestation\n• Encryption at rest & in transit\n• Approved for external prospect sharing")
                    else:
                        st.caption("Deal commercial packet generated from verified call terms.")
                        st.write(f"• Account: {analysis.account}\n• Commercials: {analysis.signals[1].active_value}\n• Next step: {analysis.next_steps}")

            rev = st.session_state.analysis_rev
            subject = st.text_input(
                "Subject",
                value=analysis.email_subject,
                key=f"email_subj_input_{rev}",
                disabled=st.session_state.email_sent,
            )
            body = st.text_area(
                "Draft Body",
                value=analysis.email_body,
                height=175,
                key=f"email_body_input_{rev}",
                disabled=st.session_state.email_sent,
            )

            st.markdown(
                f"""
                <div style="font-size:0.8rem;color:#4B5563;margin:0.2rem 0 0.65rem 0;">
                    <div><span class="num-chip">1</span>Attach {html.escape(analysis.attachment)}</div>
                    <div style="margin-top:0.25rem;"><span class="num-chip">2</span>{html.escape(analysis.signals[1].active_value)}</div>
                    <div style="margin-top:0.25rem;"><span class="num-chip">3</span>{html.escape(analysis.signals[2].active_value)}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
            if st.session_state.email_sent:
                st.success(f"Sent via Gmail/Outlook with `{analysis.attachment}` attached.")
            elif st.button("Review & Send via Gmail/Outlook", type="primary", use_container_width=True):
                analysis.email_subject = subject
                analysis.email_body = body
                st.session_state.email_sent = True
                _record_audit(f"{analysis.rep_name} confirmed {analysis.attachment} & sent follow-up to {analysis.contact}")
                st.toast("Follow-up email sent!")
                st.rerun()

    with col_crm:
        with st.container(border=True):
            crm_badge = (
                '<span class="auron-pill pill-emerald">✓ Synced to Salesforce</span>'
                if st.session_state.crm_synced
                else (
                    '<span class="auron-pill pill-emerald">🔓 Ready to Sync</span>'
                    if all_verified
                    else '<span class="auron-pill pill-amber">🔒 Locked</span>'
                )
            )
            st.markdown(
                f"""
                <div style="display:flex;align-items:center;justify-content:space-between;margin-bottom:0.6rem;">
                    <div style="display:flex;align-items:center;gap:0.65rem;">
                        <div class="agent-badge" style="background:linear-gradient(135deg,#38BDF8 0%,#0284C7 100%);">⚡</div>
                        <div>
                            <div style="font-weight:700;font-size:0.98rem;">CRM Stage Update (Salesforce)</div>
                            <div style="font-size:0.78rem;color:#6B7280;">{html.escape(analysis.proposed_stage)}</div>
                        </div>
                    </div>
                    {crm_badge}
                </div>
                <div style="font-size:0.83rem;color:#334155;margin-bottom:0.55rem;">
                    <strong>Next Step:</strong> {html.escape(analysis.next_steps)}
                </div>
                """,
                unsafe_allow_html=True,
            )

            st.markdown('<div class="auron-section-label">STAKEHOLDERS & VERIFIED FIELDS</div>', unsafe_allow_html=True)
            builtin_stakeholders = {
                "BrightCart": [
                    ("PR", "#10B981", "Priya", "CFO · Economic buyer (>$30K)", "Unengaged", "pill-red"),
                    ("JK", "#0284C7", "Jake", "Ops Lead · Influencer", "On Call", "pill-emerald"),
                ],
                "Northstar Logistics": [
                    ("EL", "#10B981", "Elena", "VP Supply Chain · Budget owner", "Unengaged", "pill-red"),
                    ("MY", "#0284C7", "Maya", "Ops Manager · Champion", "On Call", "pill-emerald"),
                ],
                "VeloHealth": [
                    ("MC", "#10B981", "Marcus", "General Counsel · HIPAA BAA", "OOO Next Wk", "pill-amber"),
                    ("DP", "#0284C7", "Dr. Patel", "Clinical Lead · Champion", "On Call", "pill-emerald"),
                ],
            }
            stakeholder_rows = builtin_stakeholders.get(analysis.account)
            if stakeholder_rows is None:
                stakeholder_rows = [
                    (
                        s["initials"],
                        s["bg"],
                        s["name"],
                        s["role"],
                        s["badge"],
                        s["pill_cls"],
                    )
                    for s in analysis.stakeholders
                ]
            for initials, bg, name, role, badge_txt, badge_cls in stakeholder_rows:
                st.markdown(
                    f"""
                    <div class="stakeholder-row">
                        <div style="display:flex;align-items:center;gap:0.6rem;">
                            <span class="avatar-circle" style="background:{bg};">{initials}</span>
                            <div>
                                <div style="font-weight:600;font-size:0.85rem;">{html.escape(name)}</div>
                                <div style="font-size:0.74rem;color:#6B7280;">{html.escape(role)}</div>
                            </div>
                        </div>
                        <span class="auron-pill {badge_cls}">{html.escape(badge_txt)}</span>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

            for sig in analysis.signals:
                target_lbl = sig.crm_target or sig.title
                if sig.status == "confirmed":
                    st.caption(f"✅ **{target_lbl}:** {sig.active_value}")
                elif sig.status == "edited":
                    st.caption(f"✏️ **{target_lbl}:** {sig.active_value}")
                else:
                    st.caption(f"⏳ **{target_lbl}:** Awaiting verification")

            if st.session_state.crm_synced:
                st.success("Clean verified record synced to Salesforce.")
            elif not all_verified:
                st.markdown(
                    '<div class="gate-banner-locked">🔒 Confirm all 3 verification cards above to unlock CRM Sync.</div>',
                    unsafe_allow_html=True,
                )
                st.button(
                    "🔒 Sync Clean Data to Salesforce",
                    disabled=True,
                    use_container_width=True,
                )
            else:
                st.markdown(
                    '<div class="gate-banner-ready">✓ All 3 signals verified. Ready to sync clean data to Salesforce.</div>',
                    unsafe_allow_html=True,
                )
                if st.button(
                    "Sync Clean Data to Salesforce",
                    type="primary",
                    use_container_width=True,
                ):
                    st.session_state.crm_synced = True
                    _record_audit(f"{analysis.rep_name} synced verified stage ({analysis.proposed_stage}) to Salesforce")
                    st.toast("Clean data synced to Salesforce!")
                    st.rerun()

    with st.expander("View Full Transcript & Audio Recording"):
        st.caption(f"🎧 Call Recording ({analysis.duration}) · Time-coded transcript")
        st.progress(1.0, text=f"00:00  ━━━━━━━━━━━━━━━●  {analysis.duration}")
        for turn in analysis.transcript:
            st.markdown(f"`[{turn['time']}]` **{turn['speaker']}:** {turn['text']}")


def _render_screen_2_manager_view(analysis: CallAnalysis) -> None:
    _render_account_banner(analysis, is_manager=True)
    score, level = compute_effective_health_score(analysis)

    left_col, right_col = st.columns([1.15, 1], gap="medium")

    with left_col:
        with st.container(border=True):
            st.markdown('<div class="auron-section-label">RISK DRIVERS BREAKDOWN</div>', unsafe_allow_html=True)
            st.markdown(f"### {score}/100 • {level.title()}")
            st.progress(score / 100)

            if analysis.account == "BrightCart":
                risk_bars = [
                    (
                        "Buyer Risk",
                        "High",
                        84,
                        "risk-bar-fill-high",
                        "Single-threaded on Ops Lead (Jake); Economic buyer (Priya, CFO) unengaged.",
                    ),
                    (
                        "Timeline Risk",
                        "Critical",
                        92,
                        "risk-bar-fill-critical",
                        "11-day closing window between Priya's return (March 20) and budget freeze (April 1).",
                    ),
                    (
                        "Margin Exception",
                        "Medium",
                        62,
                        "risk-bar-fill-medium",
                        "Rep offered ~15% discount ($38K) prior to CFO alignment.",
                    ),
                    (
                        "Compliance Gate",
                        "Gate",
                        48,
                        "risk-bar-fill-gate",
                        "IT review required for SOC 2 before CFO sign-off.",
                    ),
                ]
            else:
                risk_bars = [
                    (f"Risk Factor #{idx + 1}", "Signal", max(40, 88 - idx * 14), "risk-bar-fill-medium", r)
                    for idx, r in enumerate(analysis.risks[:4])
                ]

            for label, severity, pct, bar_cls, sub in risk_bars:
                st.markdown(
                    f"""
                    <div class="risk-bar-row">
                        <div class="risk-bar-top">
                            <span>⚠️ {html.escape(label)}</span>
                            <span style="color:#475569;">{html.escape(severity)}</span>
                        </div>
                        <div class="risk-bar-track"><div class="{bar_cls}" style="width:{pct}%;"></div></div>
                        <div class="risk-bar-sub">{html.escape(sub)}</div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

    with right_col:
        with st.container(border=True):
            st.markdown('<div class="auron-section-label">MANAGER COACHING & INTERVENTION LEVERS</div>', unsafe_allow_html=True)
            recommended = (
                "Ensure Anita multi-threads with Priya immediately to place hold on calendar for March 21."
                if analysis.account == "BrightCart"
                else (analysis.coaching_actions[0] if analysis.coaching_actions else "Review stakeholder alignment.")
            )
            st.info(f"**Recommended Action:** {recommended}")
            for idx, action in enumerate(analysis.coaching_actions, start=1):
                if idx == 1 and analysis.account == "BrightCart":
                    continue
                st.markdown(
                    f'<div style="margin-bottom:0.55rem;"><span class="num-chip">{idx}</span>{html.escape(action)}</div>',
                    unsafe_allow_html=True,
                )

            c1, c2 = st.columns(2)
            with c1:
                if st.session_state.manager_actions["exec_intro"]:
                    st.success("✓ Exec intro requested")
                elif st.button("✉ Request Executive Intro to CFO", use_container_width=True):
                    st.session_state.manager_actions["exec_intro"] = True
                    _record_audit("Manager requested Executive Intro to CFO")
                    st.rerun()
            with c2:
                if st.session_state.manager_actions["deal_desk"]:
                    st.success("✓ Flagged for Deal Desk")
                elif st.button("🛡️ Flag for Deal Desk Review", use_container_width=True):
                    st.session_state.manager_actions["deal_desk"] = True
                    _record_audit("Manager flagged commercial discount for Deal Desk review")
                    st.rerun()

            note_col, btn_col = st.columns([2.6, 1.8])
            with note_col:
                note = st.text_input(
                    "Coaching Note",
                    placeholder=f"Coach {analysis.rep_name} on next step...",
                    label_visibility="collapsed",
                )
            with btn_col:
                if st.button(f"💬 Send Coaching Note to {analysis.rep_name}", use_container_width=True):
                    if note.strip():
                        st.session_state.coaching_notes.append(f"[{_browser_now_label()}] {note.strip()}")
                        _record_audit(f"Manager sent coaching note to {analysis.rep_name}: {note.strip()}")
                        st.rerun()

            if st.session_state.coaching_notes:
                for item in st.session_state.coaching_notes:
                    st.caption(f"💬 {item}")

    st.markdown('<div class="auron-section-label" style="margin-top:0.8rem;">VERIFIED EVIDENCE TRAIL & AUDIT LOG</div>', unsafe_allow_html=True)
    e1, e2 = st.columns(2, gap="medium")
    with e1:
        with st.container(border=True):
            st.markdown("**Verified Signal Summary**")
            for sig in analysis.signals:
                status_tag = "Confirmed" if sig.status == "confirmed" else ("Rep-Edited" if sig.status == "edited" else "Pending")
                st.markdown(f"**{sig.title}** · `{status_tag}`")
                if sig.status == "edited":
                    st.markdown(f"~~{sig.detected}~~ → **{sig.active_value}**")
                else:
                    st.write(sig.active_value)
                st.caption(f'Source quote: "{sig.evidence}"')
    with e2:
        with st.container(border=True):
            st.markdown("**Chronological Verification Audit Log**")
            if st.session_state.audit_log:
                for entry in st.session_state.audit_log:
                    st.text(f"• {entry}")
            else:
                st.info("Confirm or edit the 3 signal cards in Rep Post-Call Workspace to record timestamped audit events.")


def main() -> None:
    st.markdown(AURON_CSS, unsafe_allow_html=True)
    _init_state()
    _render_sidebar()

    analysis: CallAnalysis = st.session_state.analysis
    st.markdown(
        f"""
        <div class="auron-eyebrow"><span class="auron-dot"></span> AURON AI · REVENUE INTELLIGENCE</div>
        <h1 class="auron-hero-title">Walk out of every call <span class="auron-hero-accent">verified</span></h1>
        <div class="auron-subtext">
            Post-call fact verification for {html.escape(analysis.rep_name)} &amp; live deal health for revenue leadership.
        </div>
        """,
        unsafe_allow_html=True,
    )

    tab_rep, tab_mgr = st.tabs(
        [
            "Rep Post-Call Workspace",
            "Deal Health & Coaching (Manager)",
        ]
    )

    with tab_rep:
        _render_screen_1_rep_view(analysis)
    with tab_mgr:
        _render_screen_2_manager_view(analysis)


if __name__ == "__main__":
    main()
