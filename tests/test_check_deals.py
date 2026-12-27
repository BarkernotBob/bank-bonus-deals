import copy
import datetime as dt
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from check_deals import check  # noqa: E402

TODAY = dt.date(2026, 12, 26)
DEAL = {"id": "doc_test_bank_20261226", "institution": "Test Bank", "bonus": 300, "directDepositTotal": 1000, "expires": "2027-01-31",
        "fee": {"monthly": 12, "avoid": [{"type": "deposit", "kind": "total", "amount": 500}]}, "states": ["IN"], "churnable": False,
        "source": {"bank": "https://bank.example.com/offer", "read": "2026-12-26", "quotes": {"bonus": "Earn $300."}}, "notes": "A test."}
LIST = {"format": 1, "updated": "2026-12-26", "scope": "Test deals.", "deals": [DEAL, {**DEAL, "id": "doc_two"}]}


class CheckDeals(unittest.TestCase):
    def problems(self, change=None, old=None, **deal):
        new = copy.deepcopy(LIST)
        new["deals"][0].update(deal)
        if change:
            change(new)
        return check(new, old, TODAY)

    def bad(self, words, *args, **kw):
        found = self.problems(*args, **kw)
        self.assertTrue(any(words in p for p in found), f"{words!r} not in {found}")

    def test_the_real_list(self):
        self.assertEqual(check(json.loads((ROOT / "deals.json").read_text())), [])

    def test_a_good_list(self):
        self.assertEqual(self.problems(old=LIST), [])

    def test_only_known_fields(self):
        for k in ("person", "status", "myNotes", "typedFields", "time", "referralValue"):
            self.bad(f"{k} isn't an allowed field", **{k: "x"})
        self.bad("fee.minutes isn't", fee={"monthly": 0, "minutes": 5})
        self.bad("source.sheetRows isn't", source={**DEAL["source"], "sheetRows": [3]})
        self.bad("isn't an allowed field", fee={"avoid": [{"type": "estatements", "who": "x"}]})
        self.bad("isn't allowed at the top", lambda n: n.update(people=["x"]))

    def test_nothing_disappears(self):
        self.bad("is gone", lambda n: n["deals"].pop(), old=LIST)
        self.bad("the list is empty", lambda n: n["deals"].clear())
        self.bad("changed between personal and business", old=LIST, business=True)

    def test_bad_values(self):
        self.bad("bonus should be a number", bonus="300")
        self.bad("bonus should be a number", bonus=-5)
        self.bad("bonus should be a number", bonus=300000)
        self.bad("expires should be a date", expires="2027-02-30")
        self.bad("expires should be a date", expires="1/31/27")
        self.bad("ended should be true or left out", ended=False)
        self.bad("states should be a list", states=["Indiana"])
        self.bad("updated is in the future", lambda n: n.update(updated="2027-06-01"))
        self.bad("updated went backwards", lambda n: n.update(updated="2026-12-01"), old=LIST)
        self.bad("format should be 1", lambda n: n.update(format=2))
        self.bad("the id is used twice", id="doc_two")

    def test_links_and_text(self):
        for url in ("http://bank.example.com/", "javascript:alert(1)", "https://user:pw@bank.example.com/", "https://bank.example.com/\"onclick="):
            self.bad("should be an https link", source={**DEAL["source"], "bank": url})
        self.bad("notes should be plain text", notes="<b>hi</b>")
        self.bad("notes should be plain text", notes="write to someone@example.com")
        self.bad("notes should be plain text", notes="x" * 701)
        self.bad("source needs a link", source={"read": "2026-12-26"})
        self.bad("isn't a term", source={**DEAL["source"], "quotes": {"person": "x"}})


if __name__ == "__main__":
    unittest.main()
