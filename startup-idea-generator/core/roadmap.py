"""Builds the 14-section roadmap as plain data (list of sections -> blocks).
The same data is rendered by Streamlit (app.py) and exported to Markdown (to_markdown)."""
from urllib.parse import quote

from .knowledge import COST_LABEL, MANDATORY_LABEL, localise, load_kb, status_label
from .validation import format_inr

DISCLAIMER = ("This roadmap is decision-support guidance, not legal, tax or financial advice. Rules, fees and schemes change — "
              "confirm every requirement on the official portal or with the relevant authority before you act or pay. "
              "Nothing here guarantees approval, funding or success.")


# ---- tiny block helpers -------------------------------------------------------------------------
def text(s): return {"type": "text", "content": s}
def bullets(items): return {"type": "bullets", "items": list(items)}
def table(cols, rows): return {"type": "table", "columns": cols, "rows": rows}
def callout(level, s): return {"type": "callout", "level": level, "content": s}
def cards(items, state="", city=""): return {"type": "cards", "items": [_card(i, state, city) for i in items]}
def checklist(items): return {"type": "checklist", "items": list(items)}


def _card(it, state, city):
    reviewed = load_kb()["meta"]["last_reviewed"]
    urls = [u for u in [it.get("portal_url")] + it.get("extra_urls", []) if u]
    return {"id": it["id"], "name": it["name"], "level": it["level"],
            "mandatory": MANDATORY_LABEL[it["mandatory"]], "why": it["why"],
            "eligibility": it["eligibility"], "documents": it["documents"], "authority": it["authority"],
            "portal_name": it["portal_name"], "urls": urls,
            "how_to_find": localise(it.get("how_to_find", ""), state, city),
            "steps": it["steps"], "fee": it["fee"], "processing": it["processing"], "renewal": it["renewal"],
            "verification": status_label(it, reviewed), "basis": it["basis"]}


def _link(it):
    return it["portal_url"] if it.get("portal_url") else "No single national portal — see 'How to find it' in section 8"


def _ai(ctx, key):
    ai = ctx.get("ai") or {}
    return [callout("info", "AI-written commentary (generated from your inputs; not verified advice):\n\n" + ai[key])] if key in ai else []


# ---- sections -----------------------------------------------------------------------------------
def build_sections(ctx: dict) -> list:
    p, b, comp, trend, kb = ctx["profile"], ctx["budget_info"], ctx["competitors"], ctx["trend"], ctx["kb"]
    state, city, budget = ctx["state"], ctx["city"], ctx["budget"]
    tier = b["tier"]
    S = []

    # 1 Idea analysis
    S.append({"n": 1, "title": "Startup Idea Analysis", "blocks": [
        text(f"**Idea:** {ctx['idea']}  \n**Matched category:** {p['label']}  \n**Budget:** {format_inr(budget)} — {b['label']}"),
        text(f"**Problem it solves:** {p['problem']}"),
        text(f"**Feasibility:** {p['feasibility']}"),
        callout("info" if tier != "zero" else "warn", b["message"]),
        text("**Likely challenges:**"), bullets(p["challenges"]),
        text(f"**Startup Readiness Index: {ctx['score']['score']}/100 ({ctx['score']['band']})"
             f"{' — provisional' if ctx['score']['provisional'] else ''}** — {ctx['score']['method']}. "
             + " ".join(ctx['score']['notes'])),
        *_ai(ctx, "IDEA_ANALYSIS")]})

    # 2 Market demand
    blocks = []
    if trend.get("available"):
        chg = "n/a" if trend["change_pct"] is None else f"{trend['change_pct']}%"
        blocks += [text(f"Google Trends (India, last 5 years) for **“{trend['keyword']}”**. Interest is relative to the term's own peak, "
                        "not absolute search volume."),
                   table(["Signal", "Value"], [["Recent 12-month average interest (0–100)", trend["recent_avg"]],
                                               ["Previous 12-month average", trend["earlier_avg"]],
                                               ["Change", chg], ["Demand index (0–1)", trend["demand_index"]],
                                               ["Confidence", trend["confidence"]]]),
                   text(f"Verify yourself: {trend['check_link']}")]
    else:
        blocks += [callout("warn", f"Live trend data was not available ({trend.get('reason', 'unknown reason')}). "
                                   "No demand number is claimed. Check demand manually on Google Trends: "
                                   + (trend.get("check_link") or "https://trends.google.com/trends/"))]
    blocks += [text("**How to confirm demand yourself (free):**"), bullets(p["validation_steps"]),
               text("**Risks to the demand picture:** search interest is not the same as paying customers; trends are national, "
                    "while your market is local. Cross-check with local footfall, customer conversations and recent industry reports "
                    "from reliable, dated sources."), *_ai(ctx, "MARKET_VIEW")]
    S.append({"n": 2, "title": "Market Demand and Trend Analysis", "blocks": blocks})

    # 3 Competitors
    blocks = []
    if comp["rows"]:
        rows = [[r["name"], r["similarity"], r["description"], r["pricing_note"], r["strengths"], r["weaknesses"], r["website"] or "Not recorded"]
                for r in comp["rows"]]
        blocks += [table(["Competitor", "Similarity", "What they do", "Pricing", "Strengths", "Weaknesses", "Website"], rows),
                   text(f"Method: {comp['method']}. Compared {comp['compared']} businesses in this category "
                        f"(dataset has {comp['dataset_size']} in total). Close competitors found: {comp['density']}. "
                        + (f"Differentiation indicator: {comp['differentiation']}." if comp["differentiation"] is not None else
                           "Differentiation is not scored with this method — compare positioning manually."))]
    else:
        blocks.append(callout("warn", "No competitors for this category are in the dataset yet, so none are shown. Nothing has been invented."))
    blocks += [callout("info", "“Not recorded” means the dataset has no verified value — it is never guessed. Add real data to "
                               "data/competitors.csv from each competitor's own website. Local competitors near you are not in "
                               "the dataset: search "
                               f"https://www.google.com/maps/search/?api=1&query={quote(ctx['idea'])} and note 5 nearby rivals' prices and rush hours.")]
    S.append({"n": 3, "title": "Competitor Analysis", "blocks": blocks})

    # 4 Business model
    rec = next((m for m in p["business_models"] if tier in m["fits"]), p["business_models"][0])
    rows = [[("⭐ " if m is rec else "") + m["name"], m["revenue"], "Yes" if tier in m["fits"] else "Later / needs more budget"]
            for m in p["business_models"]]
    S.append({"n": 4, "title": "Business Model", "blocks": [
        text(f"**Recommended starting model for your budget:** {rec['name']} — {rec['revenue']}"),
        table(["Model", "How it earns revenue", f"Fits {format_inr(budget)}?"], rows), *_ai(ctx, "BUSINESS_MODEL")]})

    # 5 Budget strategy
    blocks = [callout("info", b["message"])]
    if tier == "zero":
        blocks += [text("**Your ₹0 plan — what is genuinely free, and what is not:**"),
                   table(["Action", "Type", "Note"], [[x["action"], COST_LABEL[x["cost_type"]], x["note"]] for x in p["zero_budget_paths"]]),
                   callout("warn", "Never assume a business is completely free to start. Items marked 🟡, 🔴 or 🟠 involve money, approval or "
                                   "eligibility. Fees on official portals can change.")]
    else:
        blocks += [text(f"**Suggested split of {format_inr(budget)} (planning estimate, not a quote):**"),
                   table(["Expense head", "Share", "Amount"], [[a["head"], f"{a['percent']}%", format_inr(a["amount"])] for a in b["allocation"]])]
        if tier == "below_minimum":
            blocks += [text("**Lean-start options:**"), table(["Action", "Type", "Note"], [[x["action"], COST_LABEL[x["cost_type"]], x["note"]] for x in p["low_budget_paths"] + p["zero_budget_paths"][:3]])]
    all_items = [i for g in kb.values() for i in g]
    verified = [[i["name"], i["fee"]] for i in all_items if i.get("status") == "checked" and i["kind"] != "scheme"]
    blocks += [text("**Estimated vs verified costs**"),
               table(["Type", "Item", "Amount / note"],
                     [["Estimate (planning)", "Typical capital needed", f"{format_inr(b['min_capital'])} – {format_inr(b['typical_max'])}. Status: {b['capital_status']}. {b['capital_basis']}"]] +
                     [["Checked — still confirm on the portal before paying", n, f] for n, f in verified] +
                     [["Not verified — confirm", i["name"], i["fee"]] for i in all_items if i.get("status") != "checked" and i["kind"] in ("structure", "registration", "licence")]),
               ]
    S.append({"n": 5, "title": "Personalized Budget Strategy", "blocks": blocks})

    # 6 Registration
    struct_rows = [[i["name"], MANDATORY_LABEL[i["mandatory"]], i["why"], _link(i)] for i in kb["structures"]]
    reg_rows = [[i["name"], MANDATORY_LABEL[i["mandatory"]], i["why"], _link(i)] for i in kb["registrations"]]
    S.append({"n": 6, "title": "Business Registration", "blocks": [
        text("**Choose a legal structure.** Many solo, small starts operate as a sole proprietorship, which has no separate incorporation step. "
             "Consider an LLP or Private Limited company if you have co-founders, want a separate legal identity, or plan to raise investment. "
             "Ask a Chartered Accountant or Company Secretary before deciding."),
        table(["Structure", "Mandatory?", "What it means", "Where"], struct_rows),
        text("**Registrations you may need:**"), table(["Registration", "Mandatory?", "What it means", "Official portal"], reg_rows)]})

    # 7 Licences
    lic_rows = [[i["name"], i["level"].title(), MANDATORY_LABEL[i["mandatory"]], i["why"], "✅ Checked" if i.get("status") == "checked" else "⚠️ Confirm"] for i in kb["licences"]]
    S.append({"n": 7, "title": "Licenses and Permits", "blocks": [
        text("Not every business needs the same licences. The list below is selected for your category; “only if conditions apply” means the "
             "authority decides based on your size, premises and activity."),
        table(["Licence / permit", "Level", "Mandatory?", "Why / when", "Verification"], lic_rows)]})

    # 8 How to apply
    apply_items = [i for i in kb["structures"] if i["id"] != "sole_proprietorship"] + kb["registrations"] + kb["licences"]
    S.append({"n": 8, "title": "How to Apply for Registration and Licenses", "blocks": [
        text("Each card gives the official name, purpose, eligibility, documents, authority, portal, steps, fee, timeline and renewal. "
             "Where a fee or timeline says “confirm”, it was not verified here — do not rely on it."),
        cards(apply_items, state, city)]})

    # 9 Location
    levels = {"Central (apply online, same everywhere)": [], "State (rules differ by state)": [], "Local body (city / town / panchayat)": []}
    for it in apply_items:
        key = {"central": "Central (apply online, same everywhere)", "state": "State (rules differ by state)", "local": "Local body (city / town / panchayat)"}.get(it["level"])
        if key: levels[key].append(it["name"])
    blocks = []
    if state or city:
        blocks.append(callout("info", f"Location noted: {', '.join(x for x in [city, state] if x)}. State and local rules below still need to be confirmed on your own state/city sites — this app does not hold verified state-wise data."))
        for it in kb["licences"] + kb["structures"]:
            if it["level"] in ("state", "local") and it.get("how_to_find"):
                blocks.append(text(f"**{it['name']}:** {localise(it['how_to_find'], state, city)}"))
    else:
        blocks.append(callout("info", "Add your state and city (optional, on the input form) to get tailored “where to look” pointers. "
                                      "They are needed only for the state and local items below."))
    blocks.append(table(["Level", "Items for your idea"], [[k, "; ".join(v) or "—"] for k, v in levels.items()]))
    S.append({"n": 9, "title": "Location-Specific Guidance", "blocks": blocks})

    # 10 Schemes
    S.append({"n": 10, "title": "Government Schemes and Funding", "blocks": [
        callout("warn", "No scheme guarantees funding or approval. Loans must be repaid. Apply only through the official portals shown, and beware of agents asking for upfront payment."),
        text("Suggested order: free support first (incubators, mentoring, state and district offices), then credit-linked schemes, then your own money."
             if tier in ("zero", "below_minimum") else "Compare scheme terms against your own funds; use credit-linked schemes only if the repayment plan is realistic."),
        cards(kb["schemes"], state, city)]})

    # 11 Marketing
    m = p["marketing"]
    blocks = [text("**Free / no-cost (start here):**"), bullets(m["free"])]
    if tier != "zero":
        mk = next((a["amount"] for a in b["allocation"] if "Marketing" in a["head"]), None)
        blocks += [text("**Low-cost options**" + (f" (suggested marketing share ≈ {format_inr(mk)} — an estimate)" if mk else "") + ":"), bullets(m["low_cost"])]
    else:
        blocks += [callout("info", "At ₹0, skip paid ads. Earn first revenue, then reinvest a small share into the low-cost options: " + "; ".join(m["low_cost"]) + ".")]
    blocks += [text("**Offline:**"), bullets(m["offline"]), *_ai(ctx, "MARKETING")]
    S.append({"n": 11, "title": "Marketing Strategy", "blocks": blocks})

    # 12 Execution plan
    must = [i["name"] for i in apply_items if i["mandatory"] == "mandatory"]
    plan = [["1. Idea validation", "Weeks 1–2", "; ".join(p["validation_steps"])],
            ["2. Planning", "Weeks 2–4", "One-page plan (customer, offer, price, costs); cost one unit and one month; choose structure (section 6)" + ("; define your ₹0 first-revenue offer" if tier == "zero" else "; fix your spending limit per stage")],
            ["3. Legal compliance", "Weeks 3–6", "Complete: " + (", ".join(must) or "PAN/bank account") + "; check conditional licences with local authorities (sections 7 and 9)"],
            ["4. Launch", "Weeks 5–8", "Launch the smallest sellable version; aim for your first 10 paying customers; collect feedback"],
            ["5. Marketing", "From week 6", "; ".join(m["free"][:3])],
            ["6. Growth", "Month 3+", "Reinvest earnings; apply for suitable schemes (section 10); add products/locations only after steady demand"]]
    S.append({"n": 12, "title": "Step-by-Step Execution Plan", "blocks": [
        text("Timelines are an indicative planning guide, not official processing times."), table(["Stage", "When", "Key tasks"], plan)]})

    # 13 Risks
    S.append({"n": 13, "title": "Risks and Solutions", "blocks": [
        table(["Risk", "Practical way to manage it"], [[r["risk"], r["solution"]] for r in p["risks"]] +
              [["Rules, fees or schemes change", "Re-check the official portal on the day you apply; keep copies of every acknowledgement."]]),
        *_ai(ctx, "RISKS")]})

    # 14 Next actions
    acts = ["Write your idea in one sentence: who pays, for what, and how much (today)", p["validation_steps"][0] + " (this week)",
            "Check that your Aadhaar-linked mobile number works and that you have a PAN; open a bank account for the business"]
    ids = {i["id"] for i in all_items}
    if "fssai" in ids: acts.append("Open foscos.fssai.gov.in and check which FSSAI category applies before selling any food")
    if "udyam" in ids: acts.append("Register on udyamregistration.gov.in (official registration is free) if you want MSME benefits")
    acts.append("Take your first pre-orders / paid pilot" if tier == "zero" else "Get 3 written quotes for your main costs before spending")
    acts.append("Ask your District Industries Centre and college incubation cell which support applies to you")
    if not (state or city): acts.append("Add your state and city to get local licence pointers (optional)")
    acts.append("Confirm every fee and requirement on the official portal before paying anyone")
    S.append({"n": 14, "title": "Next Actions", "blocks": [checklist(acts), callout("warn", DISCLAIMER)]})
    return S


# ---- Markdown export ----------------------------------------------------------------------------
def _md_block(b):
    t = b["type"]
    if t == "text": return b["content"]
    if t == "bullets": return "\n".join(f"- {x}" for x in b["items"])
    if t == "checklist": return "\n".join(f"- [ ] {x}" for x in b["items"])
    if t == "callout": return "> " + b["content"].replace("\n", "\n> ")
    if t == "table":
        esc = lambda v: str(v).replace("|", "/").replace("\n", " ")
        head = "| " + " | ".join(b["columns"]) + " |\n|" + "---|" * len(b["columns"])
        return head + "\n" + "\n".join("| " + " | ".join(esc(c) for c in r) + " |" for r in b["rows"])
    if t == "cards":
        out = []
        for c in b["items"]:
            out.append(f"#### {c['name']}\n- **Mandatory?** {c['mandatory']}\n- **Purpose:** {c['why']}\n- **Authority:** {c['authority']}\n"
                       f"- **Portal:** {', '.join(c['urls']) if c['urls'] else 'No single portal. ' + c['how_to_find']}\n"
                       f"- **Eligibility:** " + "; ".join(c["eligibility"]) + "\n- **Documents:** " + "; ".join(c["documents"]) +
                       "\n- **Steps:**\n" + "\n".join(f"  {n}. {s}" for n, s in enumerate(c["steps"], 1)) +
                       f"\n- **Fee:** {c['fee']}\n- **Processing time:** {c['processing']}\n- **Renewal:** {c['renewal']}\n- **Verification:** {c['verification']}")
        return "\n\n".join(out)
    return ""


def to_markdown(ctx: dict, sections: list) -> str:
    head = (f"# Startup Roadmap: {ctx['idea']}\n\n**Budget:** {format_inr(ctx['budget'])}  \n"
            f"**Readiness Index:** {ctx['score']['score']}/100 ({ctx['score']['band']})\n\n> {DISCLAIMER}\n")
    body = "\n\n".join(f"## {s['n']}. {s['title']}\n\n" + "\n\n".join(_md_block(b) for b in s["blocks"]) for s in sections)
    return head + "\n" + body + "\n"
