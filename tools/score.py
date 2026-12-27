#!/usr/bin/env python3
"""Score a deal-scrape run against the hand-labeled test set.

    python3 -I tools/score.py RUN.json [LABELS.json]

RUN.json is what a blind run of RULES.md wrote for
tests/eval/cases.json: {"cases": [{"id", "action", "offers": [...]}]}.
Prints how often the run picked the right action (add, changed, unchanged,
skip), how many offer fields it got right, and every miss.

A label of "*" means the post itself is unclear, so any answer counts, and a
list means any of its values counts.
A label of needsVerification: true has to be matched; false or "*" is free.
"""
import json
import re
import sys
from pathlib import Path

LABELS = Path(__file__).resolve().parents[1] / "tests" / "eval" / "labels.json"
TOP = ("institution", "business", "bonus", "directDepositTotal", "minBalance", "minBalDays",
       "daysToCompleteReq", "states", "expires", "nbDeposits", "keepOpenDays", "churnable",
       "monthsTillReopen", "reopenRule", "reopenFrom")
FEE = ("monthly", "earlyCloseFee", "earlyCloseDays")
ANY = "*"


def _empty(v):
    return v is None or v == "" or v == []


def _name(v):
    words = re.sub(r"[^a-z0-9 ]", " ", str(v or "").lower().replace(".", "").replace("&", " ")).split()
    drop = {"bank", "credit", "union", "cu", "fcu", "the", "n", "a", "na", "federal", "checking"}
    return [w for w in words if w not in drop] or words


def same(field, want, got):
    if want == ANY:
        return True
    if isinstance(want, list) and field != "states":
        return any(same(field, w, got) for w in want)
    if field == "institution":
        a, b = _name(want), _name(got)
        return bool(a) and bool(b) and (a[: len(b)] == b or b[: len(a)] == a)
    if field == "states":
        return sorted(want or []) == sorted(got or [])
    if _empty(want) or _empty(got):
        return _empty(want) and _empty(got)
    if isinstance(want, bool) or isinstance(got, bool):
        return want is got
    if isinstance(want, (int, float)) and isinstance(got, (int, float)):
        return abs(want - got) < 0.01
    return str(want).strip().lower() == str(got).strip().lower()


def compare(want, got):
    """(right, total, misses) for one labeled offer against one run offer."""
    right = total = 0
    misses = []
    checks = [(f, want.get(f), got.get(f)) for f in TOP if f in want]
    wf, gf = want.get("fee") or {}, got.get("fee") or {}
    # With no closing fee there's no window: 0 and empty both say so.
    if wf.get("earlyCloseFee") == 0 and _empty(wf.get("earlyCloseDays")) and gf.get("earlyCloseDays") == 0:
        gf = {**gf, "earlyCloseDays": None}
    checks += [(f"fee.{f}", wf.get(f), gf.get(f)) for f in FEE if f in wf]
    for f, w, g in checks:
        total += 1
        if same(f.split(".")[-1], w, g):
            right += 1
        else:
            misses.append(f"{f}: wanted {w!r}, got {g!r}")
    if want.get("needsVerification") is True:
        total += 1
        if got.get("needsVerification") is True:
            right += 1
        else:
            misses.append("needsVerification: wanted true (the post contradicts itself or leaves a figure out)")
    return right, total, misses


def match_offers(wanted, got):
    """Pair each labeled offer with the run offer that agrees with it most."""
    pairs, left = [], list(range(len(got)))
    for w in wanted:
        best = max(left, key=lambda i: compare(w, got[i])[0], default=None)
        if best is None:
            pairs.append((w, None))
        else:
            left.remove(best)
            pairs.append((w, got[best]))
    return pairs, len(left)


def score(run, labels):
    by_id = {c.get("id"): c for c in run.get("cases", [])}
    out = {"cases": 0, "actionRight": 0, "fieldsRight": 0, "fields": 0,
           "keptRight": 0, "kept": 0, "skippedRight": 0, "skipped": 0, "misses": []}
    for lab in labels["cases"]:
        cid, want = lab["id"], lab["action"]
        allowed = want if isinstance(want, list) else [want]
        got = by_id.get(cid, {})
        act = got.get("action")
        out["cases"] += 1
        if allowed == ["skip"]:
            out["skipped"] += 1
            out["skippedRight"] += act == "skip"
        elif "skip" not in allowed:
            out["kept"] += 1
            out["keptRight"] += act not in (None, "skip")
        if act in allowed:
            out["actionRight"] += 1
        else:
            out["misses"].append(f"{cid}: action should be {' or '.join(allowed)}, got {act!r}")
        if act in (None, "skip"):
            continue
        pairs, extra = match_offers(lab.get("offers", []), got.get("offers") or [])
        for w, g in pairs:
            if g is None:
                n = compare(w, {})[1]
                out["fields"] += n
                out["misses"].append(f"{cid}: missing an offer ({w.get('institution')} ${w.get('bonus')})")
                continue
            r, n, m = compare(w, g)
            out["fieldsRight"] += r
            out["fields"] += n
            out["misses"] += [f"{cid}: {x}" for x in m]
        if extra > lab.get("optionalExtraOffers", 0):
            out["misses"].append(f"{cid}: {extra} offer(s) more than the post has")
    return out


def pct(a, b):
    return f"{a}/{b} ({100 * a / b:.0f}%)" if b else "0/0"


def main(argv):
    if not argv:
        print(__doc__)
        return 2
    run = json.loads(Path(argv[0]).read_text())
    labels = json.loads(Path(argv[1] if len(argv) > 1 else LABELS).read_text())
    s = score(run, labels)
    print(f"Right action:          {pct(s['actionRight'], s['cases'])}")
    print(f"Bank posts kept:       {pct(s['keptRight'], s['kept'])}")
    print(f"Other posts skipped:   {pct(s['skippedRight'], s['skipped'])}")
    print(f"Offer fields right:    {pct(s['fieldsRight'], s['fields'])}")
    if s["misses"]:
        print("\nMisses:")
        for m in s["misses"]:
            print(f"  - {m}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
