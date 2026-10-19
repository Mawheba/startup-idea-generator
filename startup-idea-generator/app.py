"""Startup Idea Generator with Competitor and Trend Analysis - Streamlit interface."""
import os

import pandas as pd
import streamlit as st

try:
    from dotenv import load_dotenv
    load_dotenv()
except Exception:
    pass
try:  # Streamlit Community Cloud: secrets -> environment variables
    for _k in ("LLM_API_KEY", "LLM_BASE_URL", "LLM_MODEL", "USE_SBERT"):
        if _k in st.secrets and not os.getenv(_k):
            os.environ[_k] = str(st.secrets[_k])
except Exception:
    pass

from core.llm import llm_configured
from core.pipeline import run_analysis
from core.roadmap import _md_block
from core.storage import list_recent, save_analysis
from core.validation import InputError, format_inr

STATES = ["Andaman and Nicobar Islands", "Andhra Pradesh", "Arunachal Pradesh", "Assam", "Bihar", "Chandigarh",
          "Chhattisgarh", "Dadra and Nagar Haveli and Daman and Diu", "Delhi", "Goa", "Gujarat", "Haryana",
          "Himachal Pradesh", "Jammu and Kashmir", "Jharkhand", "Karnataka", "Kerala", "Ladakh", "Lakshadweep",
          "Madhya Pradesh", "Maharashtra", "Manipur", "Meghalaya", "Mizoram", "Nagaland", "Odisha", "Puducherry",
          "Punjab", "Rajasthan", "Sikkim", "Tamil Nadu", "Telangana", "Tripura", "Uttar Pradesh", "Uttarakhand",
          "West Bengal"]
BUDGET_NOTE = ("Enter your available startup budget, even if it is ₹0. The AI will generate a practical startup roadmap "
               "based on your available resources, suggest low-cost alternatives, and identify possible funding "
               "opportunities. Actual costs and legal requirements may vary depending on your business and location.")

st.set_page_config(page_title="Startup Idea Generator", page_icon="🚀", layout="wide")
st.markdown("""
<style>
.block-container {padding-top: 2rem; padding-bottom: 2rem; max-width: 1100px;}
.app-title {text-align: center; margin: 0 0 .25rem 0; font-size: 2rem; font-weight: 700;}
.app-sub {text-align: center; color: #5b6b66; margin: 0 0 1.25rem 0;}
.note {color: #6b7a75; font-size: .82rem; line-height: 1.35; margin: -.4rem 0 .8rem 0;}
div[data-testid="stExpander"] {margin-bottom: .4rem;}
</style>
<h1 class="app-title">🚀 Startup Idea Generator</h1>
<p class="app-sub">with Competitor and Trend Analysis</p>
""", unsafe_allow_html=True)


def render_card(c):
    with st.expander(f"{c['name']} — {c['mandatory']}"):
        st.markdown(f"**Purpose:** {c['why']}")
        st.markdown(f"**Authority:** {c['authority']}  \n**Level:** {c['level'].title()}")
        if c["urls"]:
            st.markdown("**Official portal:** " + " · ".join(f"[{u}]({u})" for u in c["urls"]))
        else:
            st.markdown(f"**Official portal:** none that applies everywhere. {c['how_to_find']}")
        st.markdown("**Eligibility**\n" + "\n".join(f"- {x}" for x in c["eligibility"]))
        st.markdown("**Documents**\n" + "\n".join(f"- {x}" for x in c["documents"]))
        st.markdown("**How to apply**\n" + "\n".join(f"{n}. {x}" for n, x in enumerate(c["steps"], 1)))
        st.markdown(f"**Fee:** {c['fee']}  \n**Processing time:** {c['processing']}  \n**Renewal:** {c['renewal']}")
        st.caption(f"{c['verification']}. Basis: {c['basis']}")


def render_block(b, key):
    t = b["type"]
    if t == "callout":
        (st.warning if b["level"] == "warn" else st.info)(b["content"])
    elif t == "cards":
        for c in b["items"]:
            render_card(c)
    elif t == "checklist":
        for i, item in enumerate(b["items"]):
            st.checkbox(item, key=f"{key}-{i}")
    else:
        st.markdown(_md_block(b))


# ---- input form ---------------------------------------------------------------------------------
with st.form("idea_form"):
    idea = st.text_input("Your startup idea", placeholder="e.g. Coffee shop, online tutoring, handmade candles")
    budget = st.text_input("Available budget (₹)", placeholder="e.g. 5,00,000 or 0")
    st.markdown(f'<div class="note">{BUDGET_NOTE}</div>', unsafe_allow_html=True)
    with st.expander("Add your location (optional — improves state and local licence pointers)"):
        state = st.selectbox("State / UT", ["— not specified —"] + STATES)
        city = st.text_input("City / town")
    use_ai = st.checkbox("Add AI-written commentary", value=llm_configured(), disabled=not llm_configured(),
                         help="Needs an LLM_API_KEY. The legal, licence and scheme sections never come from the AI.")
    submitted = st.form_submit_button("Generate roadmap", type="primary", use_container_width=True)

if submitted:
    try:
        with st.spinner("Analysing competitors, trends and budget…"):
            result = run_analysis(idea, budget, "" if state.startswith("—") else state, city, use_ai=use_ai)
        st.session_state["result"] = result
        if st.session_state.get("save_history", True):
            save_analysis(result)
    except InputError as e:
        st.error(str(e))

with st.sidebar:
    st.header("History")
    st.checkbox("Save analyses on this server", value=True, key="save_history",
                help="Only the idea, budget and roadmap are stored. Free hosts may reset this storage.")
    try:
        for h in list_recent(8):
            st.caption(f"#{h['id']} · {h['idea']} · {format_inr(h['budget'])} · {h['score']}/100")
    except Exception:
        st.caption("History unavailable.")
    st.divider()
    st.caption("Guidance only — not legal, tax or financial advice. Confirm requirements on official portals.")

# ---- results ------------------------------------------------------------------------------------
res = st.session_state.get("result")
if res:
    ctx = res["ctx"]
    c1, c2, c3 = st.columns(3)
    c1.metric("Readiness Index", f"{ctx['score']['score']}/100", ctx["score"]["band"] + (" · provisional" if ctx["score"]["provisional"] else ""), delta_color="off")
    c2.metric("Budget", format_inr(ctx["budget"]), ctx["budget_info"]["label"], delta_color="off")
    td = ctx["trend"].get("demand_index")
    c3.metric("Demand index", "n/a" if td is None else td, "Google Trends (India)" if td is not None else "trend data unavailable", delta_color="off")
    st.caption(ctx["ai_status"])

    tab1, tab2, tab3 = st.tabs(["Overview", "Roadmap (14 sections)", "Download"])
    with tab1:
        st.info(ctx["budget_info"]["message"])
        if ctx["trend"].get("available"):
            st.markdown(f"**Search interest for “{ctx['trend']['keyword']}” (India, monthly, 0–100 relative)**")
            st.line_chart(pd.DataFrame(ctx["trend"]["series"]).set_index("date"))
        if ctx["competitors"]["rows"]:
            st.markdown("**Closest competitors from the dataset**")
            st.dataframe(pd.DataFrame(ctx["competitors"]["rows"])[["name", "similarity", "description", "website"]], use_container_width=True, hide_index=True)
        st.markdown("**How the readiness index was built** (transparent, rule-based)")
        st.dataframe(pd.DataFrame(ctx["score"]["breakdown"]), use_container_width=True, hide_index=True)
        for n in ctx["score"]["notes"]:
            st.caption("• " + n)
    with tab2:
        for s in res["sections"]:
            st.subheader(f"{s['n']}. {s['title']}")
            for i, b in enumerate(s["blocks"]):
                render_block(b, f"s{s['n']}-{i}")
            st.divider()
    with tab3:
        st.download_button("Download roadmap (Markdown)", res["markdown"], file_name="startup_roadmap.md", mime="text/markdown", use_container_width=True)
else:
    st.caption("Enter an idea and a budget (₹0 is welcome) to get a step-by-step roadmap.")
