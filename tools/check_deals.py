#!/usr/bin/env python3
"""Check the deal list before anyone's app reads it.

    python3 -I tools/check_deals.py NEW.json [--old OLD.json]

The list is public and every copy of the app takes it as it is, so this only
lets through what is known: the fields below, in the right shape. Any other
field fails, so nothing personal can arrive as a new kind of field. With --old,
no deal may disappear (one that is over is marked "ended") and none may turn
from personal to business or back.

Prints each problem and exits 1 if there are any.
"""
import datetime as dt
import json
import re
import sys

FORMAT = 1
NUMBERS = {"bonus": 20000, "directDepositTotal": 1000000, "nbDeposits": 60, "daysToCompleteReq": 1100, "minBalance": 1000000,
           "minBalDays": 1100, "keepOpenDays": 1500, "monthsTillReopen": 240, "reopenLimit": 20}
DATES = ("expires", "checked", "reopenChecked", "newOfferChecked")
TEXTS = {"institution": 80, "additionalRequirements": 1500, "avoidFees": 400, "bonusTiming": 200, "notes": 700}
TRUE_ONLY = ("business", "ended", "needsVerification", "requiresMultipleDeposits")
CHOICES = {"reopenRule": ("wait", "once"), "reopenFrom": ("closed", "opened", "paid")}
FIELDS = {"id", "fee", "states", "source", "churnable", *NUMBERS, *DATES, *TEXTS, *TRUE_ONLY, *CHOICES}
FEE = {"monthly": 500, "graceMonths": 60, "earlyCloseFee": 1000, "earlyCloseDays": 1100}
AVOID = {"balance": {"kind", "amount", "combined"}, "deposit": {"kind", "amount", "count"}, "purchases": {"count", "minAmount"},
         "activity": {"count", "text"}, "age": {"kind", "age"}, "estatements": set(), "product": {"text"}, "other": {"text"}}
KINDS = {"balance": ("daily", "average", "statement"), "deposit": ("total", "single", "count"), "age": ("under", "over")}
QUOTED = (FIELDS | {"fee." + k for k in (*FEE, "avoid")}) - {"id", "fee", "source", "notes"}


def number(v, top):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and 0 <= v <= top


def date(v):
    if not isinstance(v, str) or not re.fullmatch(r"20\d\d-\d\d-\d\d", v):
        return False
    try:
        return bool(dt.date.fromisoformat(v))
    except ValueError:
        return False


def text(v, longest):
    """Plain words: no markup, no control characters, no email address."""
    return (isinstance(v, str) and v == v.strip() and 0 < len(v) <= longest and not re.search(r"[<>\x00-\x1f\x7f\u200b-\u200f\u2028-\u202e]", v)
            and not re.search(r"\S@\S+\.\w", v))


def link(v):
    return isinstance(v, str) and len(v) <= 500 and bool(re.fullmatch(r"https://[A-Za-z0-9.-]+\.[a-z]{2,}(/[^\s\"'<>\\]*)?", v))


def extra(d, allowed):
    return sorted(set(d) - set(allowed))


def check_deal(d):
    out = [f"{k} isn't an allowed field" for k in extra(d, FIELDS)]
    for k in ("institution", "fee", "source", "notes"):
        if k not in d:
            out.append(f"no {k}")
    for k, top in NUMBERS.items():
        if k in d and not number(d[k], top):
            out.append(f"{k} should be a number from 0 to {top}")
    for k in DATES:
        if k in d and not date(d[k]):
            out.append(f"{k} should be a date like 2026-12-31")
    for k, longest in TEXTS.items():
        if k in d and not text(d[k], longest):
            out.append(f"{k} should be plain text, {longest} characters at most")
    for k in TRUE_ONLY:
        if k in d and d[k] is not True:
            out.append(f"{k} should be true or left out")
    for k, choices in CHOICES.items():
        if k in d and d[k] not in choices:
            out.append(f"{k} should be one of {', '.join(choices)}")
    if "churnable" in d and not isinstance(d["churnable"], bool):
        out.append("churnable should be true or false")
    if "states" in d and not (isinstance(d["states"], list) and d["states"] and all(isinstance(s, str) and re.fullmatch("[A-Z]{2}", s) for s in d["states"])):
        out.append('states should be a list like ["IN", "OH"], or left out')
    if "fee" in d:
        out += check_fee(d["fee"])
    if "source" in d:
        out += check_source(d["source"])
    return out


def check_fee(f):
    if not isinstance(f, dict):
        return ["fee should be an object"]
    out = [f"fee.{k} isn't an allowed field" for k in extra(f, {*FEE, "avoid"})]
    out += [f"fee.{k} should be a number from 0 to {top}" for k, top in FEE.items() if k in f and not number(f[k], top)]
    avoid = f.get("avoid", [])
    if not isinstance(avoid, list):
        return out + ["fee.avoid should be a list"]
    for w in avoid:
        t = w.get("type") if isinstance(w, dict) else None
        if t not in AVOID:
            out.append(f"fee.avoid type should be one of {', '.join(AVOID)}")
            continue
        out += [f"fee.avoid {t}: {k} isn't an allowed field" for k in extra(w, {"type", *AVOID[t]})]
        for k in ("amount", "count", "minAmount", "age"):
            if k in w and not number(w[k], 1000000):
                out.append(f"fee.avoid {t}: {k} should be a number")
        if "kind" in w and w["kind"] not in KINDS.get(t, ()):
            out.append(f"fee.avoid {t}: kind should be one of {', '.join(KINDS.get(t, ()))}")
        if "combined" in w and not isinstance(w["combined"], bool):
            out.append(f"fee.avoid {t}: combined should be true or false")
        if "text" in w and not text(w["text"], 300):
            out.append(f"fee.avoid {t}: text should be plain text")
    return out


def check_source(s):
    if not isinstance(s, dict):
        return ["source should be an object"]
    out = [f"source.{k} isn't an allowed field" for k in extra(s, ("doc", "bank", "read", "quotes"))]
    out += [f"source.{k} should be an https link" for k in ("doc", "bank") if k in s and not link(s[k])]
    if not ("doc" in s or "bank" in s):
        out.append("source needs a link to the bank's page or the post")
    if not date(s.get("read")):
        out.append("source.read should be the date the terms were read")
    q = s.get("quotes", {})
    if not isinstance(q, dict):
        return out + ["source.quotes should be an object"]
    for k, v in q.items():
        if k not in QUOTED:
            out.append(f"source.quotes: {k} isn't a term")
        elif not text(v, 600):
            out.append(f"source.quotes.{k} should be one sentence of plain text")
    return out


def check(new, old=None, today=None):
    today = today or dt.date.today()
    if not isinstance(new, dict) or not isinstance(new.get("deals"), list):
        return ["the file should be an object with a list of deals"]
    out = [f"{k} isn't allowed at the top" for k in extra(new, ("format", "updated", "scope", "deals"))]
    if new.get("format") != FORMAT:
        out.append(f"format should be {FORMAT}")
    if not text(new.get("scope"), 200):
        out.append("scope should say who the list is for")
    if not date(new.get("updated")):
        out.append("updated should be a date")
    elif new["updated"] > (today + dt.timedelta(days=1)).isoformat():
        out.append("updated is in the future")
    if not new["deals"]:
        out.append("the list is empty")
    by = {}
    for i, d in enumerate(new["deals"]):
        if not isinstance(d, dict) or not isinstance(d.get("id"), str) or not re.fullmatch(r"[\w-]{3,80}", d["id"], re.A):
            out.append(f"deal {i + 1} has no usable id")
            continue
        who = f"{d.get('institution')} ({d['id']})"
        if d["id"] in by:
            out.append(f"{who}: the id is used twice")
        by[d["id"]] = d
        out += [f"{who}: {p}" for p in check_deal(d)]
    if old is not None:
        for d in old["deals"]:
            n = by.get(d["id"])
            if n is None:
                out.append(f"{d['institution']} ({d['id']}) is gone. Mark it ended instead")
            elif n.get("business") != d.get("business"):
                out.append(f"{d['institution']} ({d['id']}) changed between personal and business")
        if date(new.get("updated")) and new["updated"] < old["updated"]:
            out.append("updated went backwards")
    return out


def main(argv):
    args = argv[1:]
    old = None
    if "--old" in args:
        i = args.index("--old")
        with open(args[i + 1]) as f:
            old = json.load(f)
        del args[i:i + 2]
    try:
        with open(args[0] if args else "deals.json") as f:
            new = json.load(f)
    except ValueError as e:
        print(f"problem: not valid JSON: {e}")
        return 1
    problems = check(new, old)
    for p in problems:
        print("problem:", p)
    print(f"{len(new['deals'])} deals, no problems" if not problems else f"{len(problems)} problem(s)")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
