#!/usr/bin/env python3
"""Actual versus expected, per category. This is the point of the repo.

    python3 scripts/budget_compare.py budget/statements/txns_categorised.json --months 3

Two things this gets right that a naive comparison does not:

1. It compares against the BANK-EXPECTED budget, not the total budget. Payslip
   deductions never appear on a statement, so including them makes every month
   look like a large underspend. build_budget.py computes the split for you.

2. It divides by the number of months the statement actually covers. Three-month
   statements are common and comparing a quarter of spending to a monthly budget
   produces alarming nonsense.

Optionally filter to one person with --person, for the very common case where
partners bank separately and the statement only covers one of you.
"""
import argparse
import json
import sys
from collections import defaultdict
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BASELINE = ROOT / "budget" / "budget_baseline.json"
LINE_ITEMS = ROOT / "budget" / "budget_lineitems.json"

DATE_FORMATS = ["%Y-%m-%d", "%d/%m/%Y", "%d %b %Y"]


def parse_date(s):
    for fmt in DATE_FORMATS:
        try:
            return datetime.strptime(s, fmt)
        except ValueError:
            continue
    return None


def months_covered(txns):
    """Distinct calendar months present, which beats dividing by 30 days."""
    months = set()
    for t in txns:
        d = parse_date(t["date"])
        if d:
            months.add((d.year, d.month))
    return max(1, len(months))


def expected_by_category(person=None):
    if not BASELINE.exists():
        sys.exit("Run scripts/build_budget.py first.")
    if person:
        items = json.loads(LINE_ITEMS.read_text())["line_items"]
        out = defaultdict(float)
        for it in items:
            if it["source"] == "bank" and it["person"].lower() == person.lower():
                out[it["category"]] += it["amount"]
        if not out:
            sys.exit(f"No bank-source budget lines for person {person!r}.")
        return dict(out)
    return json.loads(BASELINE.read_text())["bank_expected_by_category"]


def bar(pct, width=20):
    """A crude gauge. Full bar at 100% of budget, one arrow per further 100%,
    so 120% and 350% do not look the same."""
    if pct <= 100:
        filled = int(round(width * pct / 100))
        return "#" * filled + "." * (width - filled)
    overflow = min(6, int((pct - 100) // 100) + 1)
    return "#" * width + ">" * overflow


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("txns")
    ap.add_argument("--months", type=int, help="override the detected month count")
    ap.add_argument("--person", help="compare against one person's bank lines only")
    ap.add_argument("--json", dest="json_out", help="also write the result as JSON")
    args = ap.parse_args()

    txns = [t for t in json.loads(Path(args.txns).read_text()) if t.get("amount") is not None]
    spend_txns = [t for t in txns if t["amount"] < 0]
    n_months = args.months or months_covered(txns)

    actual = defaultdict(float)
    for t in spend_txns:
        actual[t.get("category") or "Uncategorised"] += -t["amount"]
    monthly_actual = {k: v / n_months for k, v in actual.items()}

    expected = expected_by_category(args.person)

    rows = []
    for category in sorted(set(expected) | set(monthly_actual)):
        exp = expected.get(category, 0.0)
        act = monthly_actual.get(category, 0.0)
        variance = act - exp
        pct = (act / exp * 100) if exp else (float("inf") if act else 0.0)
        rows.append(
            {
                "category": category,
                "expected": round(exp, 2),
                "actual": round(act, 2),
                "variance": round(variance, 2),
                "pct_of_budget": round(pct, 1) if pct != float("inf") else None,
            }
        )

    total_exp = sum(r["expected"] for r in rows)
    total_act = sum(r["actual"] for r in rows)

    scope = f" ({args.person} only)" if args.person else ""
    print(f"\nActual vs expected, per month{scope}")
    print(f"Statement covers {n_months} month(s); actuals divided accordingly.\n")
    print(f"  {'Category':22} {'Budget':>11} {'Actual':>11} {'Variance':>11}  {'% of budget':>11}  gauge")
    print("  " + "-" * 88)

    for r in sorted(rows, key=lambda r: -abs(r["variance"])):
        pct = r["pct_of_budget"]
        pct_s = "no budget" if pct is None else f"{pct:.0f}%"
        gauge = bar(pct) if pct is not None else ""
        flag = "  <-- over" if r["variance"] > 0.005 * max(total_exp, 1) else ""
        print(
            f"  {r['category'][:22]:22} {r['expected']:>11,.0f} {r['actual']:>11,.0f} "
            f"{r['variance']:>+11,.0f}  {pct_s:>11}  {gauge}{flag}"
        )

    print("  " + "-" * 88)
    print(f"  {'TOTAL':22} {total_exp:>11,.0f} {total_act:>11,.0f} {total_act - total_exp:>+11,.0f}")

    if total_exp:
        pct = total_act / total_exp * 100
        verdict = "under budget" if total_act < total_exp else "over budget"
        print(f"\n  Overall you are {abs(total_act - total_exp):,.0f} {verdict} per month ({pct:.0f}% of plan).")

    unbudgeted = [r for r in rows if r["expected"] == 0 and r["actual"] > 0]
    if unbudgeted:
        print("\n  Spending in categories with no budget line at all:")
        for r in sorted(unbudgeted, key=lambda r: -r["actual"]):
            print(f"    {r['category']:22} {r['actual']:>11,.0f} per month")
        print("  Either add a budget line for these, or find out what they are.")

    if args.json_out:
        Path(args.json_out).write_text(
            json.dumps(
                {"months": n_months, "person": args.person, "rows": rows,
                 "total_expected": round(total_exp, 2), "total_actual": round(total_act, 2)},
                indent=2,
            )
            + "\n"
        )
        print(f"\n  Written to {args.json_out}")


if __name__ == "__main__":
    main()
