import json
import re
import unittest
from pathlib import Path

from core.categories import classify, load_profiles
from core.competitors import load_competitors
from core.llm import _clean
from core.pipeline import run_analysis
from core.validation import InputError, format_inr, parse_budget

DATA = Path(__file__).resolve().parent.parent / "data"


def load_kb_items():
    with open(DATA / "knowledge_base.json", encoding="utf-8") as f:
        return json.load(f)["items"]

SCENARIOS = [("Coffee shop", "5,00,000"), ("Coffee shop", "0"), ("Clothing business", "50,000"),
             ("Tech startup", "0"), ("Restaurant", "10,00,000"), ("Online tutoring", "20,000"), ("Something unusual", "0")]


def run(idea, budget):
    return run_analysis(idea, budget, fetch_trends=False, use_ai=False)


class BudgetTests(unittest.TestCase):
    def test_zero_is_valid(self):
        for raw in ["0", "₹0", 0, "Rs 0", "0.0"]:
            self.assertEqual(parse_budget(raw), 0)

    def test_indian_formats(self):
        self.assertEqual(parse_budget("₹5,00,000"), 500000)
        self.assertEqual(parse_budget("5 lakh"), 500000)
        self.assertEqual(format_inr(500000), "₹5,00,000")

    def test_rejects_only_nonsense(self):
        for raw in ["", "-1", "abc"]:
            with self.assertRaises(InputError):
                parse_budget(raw)


class PipelineTests(unittest.TestCase):
    def test_every_scenario_gives_full_roadmap(self):
        for idea, budget in SCENARIOS:
            r = run(idea, budget)
            self.assertEqual([s["n"] for s in r["sections"]], list(range(1, 15)), (idea, budget))
            self.assertIn("Next Actions", r["markdown"])
            self.assertTrue(all(s["blocks"] for s in r["sections"]))

    def test_zero_budget_has_free_plan_and_honest_flags(self):
        r = run("Coffee shop", "0")
        self.assertEqual(r["ctx"]["budget_info"]["tier"], "zero")
        types = {x["cost_type"] for x in r["ctx"]["profile"]["zero_budget_paths"]}
        self.assertIn("free", types)
        self.assertTrue(types & {"fee", "needs_approval", "needs_money"}, "₹0 plan must not pretend everything is free")
        self.assertIn("Never assume a business is completely free", r["markdown"])

    def test_classification(self):
        p = load_profiles()
        self.assertEqual(classify("Coffee shop", p), "food_beverage")
        self.assertEqual(classify("Online tutoring", p), "education_online")
        self.assertEqual(classify("Tech startup", p), "tech_software")
        self.assertEqual(classify("Clothing business", p), "retail_fashion")

    def test_no_invented_links(self):
        """Every URL in the output must come from the knowledge base, the competitor CSV, or Google Trends/Maps."""
        kb = load_kb_items()
        allowed = set()
        for i in kb:
            allowed.update(u for u in [i.get("portal_url")] + i.get("extra_urls", []) if u)
        allowed.update(u for u in load_competitors()["website"] if u)
        prefixes = ("https://trends.google.com/", "https://www.google.com/maps/")
        for idea, budget in SCENARIOS:
            for url in re.findall(r"https?://[^\s)|>\]]+", run(idea, budget)["markdown"]):
                url = url.rstrip(".,;")
                self.assertTrue(url in allowed or url.startswith(prefixes), f"unexpected link: {url}")


class DataTests(unittest.TestCase):
    def test_kb_integrity(self):
        kb = load_kb_items()
        need = {"id", "kind", "name", "level", "mandatory", "why", "eligibility", "documents", "authority",
                "portal_name", "steps", "fee", "processing", "renewal", "status", "basis"}
        ids = set()
        for i in kb:
            self.assertFalse(need - set(i), i["id"])
            self.assertIn(i["status"], {"checked", "confirm"})
            if i["status"] == "checked":
                self.assertTrue(i.get("portal_url"), i["id"])
            ids.add(i["id"])
        for key, p in load_profiles().items():
            self.assertFalse(set(p["kb"]) - ids, key)
            self.assertEqual(sum(p["allocation"].values()), 100, key)

    def test_llm_output_links_are_stripped(self):
        self.assertNotIn("http", _clean("See https://fake.example/apply now"))


if __name__ == "__main__":
    unittest.main()
