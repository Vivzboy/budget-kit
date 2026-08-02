#!/usr/bin/env python3
"""budget.csv -> budget_lineitems.json + budget_baseline.json

You maintain the CSV, because a spreadsheet is the right tool for editing a
budget. Everything downstream reads the JSON.

    python3 scripts/build_budget.py

The split that matters is `source`: payslip lines never appear on a bank
statement, so comparing bank actuals against a budget that includes them makes
you look thousands under. See skills/budget/SKILL.md.
"""
import csv
import json
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CSV_IN = ROOT / "budget" / "budget.csv"
ITEMS_OUT = ROOT / "budget" / "budget_lineitems.json"
BASE_OUT = ROOT / "budget" / "budget_baseline.json"

TRUE = {"yes", "y", "true", "1", "x"}


def parse_amount(raw):
    """Accept 1234.56, 1 234.56, R1,234.56 — people paste from anywhere."""
    s = str(raw).strip().replace(",", "").replace(" ", "")
    for symbol in ("R", "$", "£", "€"):
        s = s.replace(symbol, "")
    return float(s) if s else 0.0


def load(path):
    if not path.exists():
        sys.exit(
            f"No {path.relative_to(ROOT)} yet.\n"
            f"  cp budget/budget.template.csv budget/budget.csv\n"
            f"then fill it in."
        )
    items, problems = [], []
    with path.open() as f:
        for n, row in enumerate(csv.DictReader(f), start=2):
            if not (row.get("category") or "").strip():
                continue
            try:
                amount = parse_amount(row.get("amount", 0))
            except ValueError:
                problems.append(f"  line {n}: cannot read amount {row.get('amount')!r}")
                continue
            source = (row.get("source") or "bank").strip().lower()
            if source not in ("bank", "payslip"):
                problems.append(f"  line {n}: source must be bank or payslip, got {source!r}")
                continue
            items.append(
                {
                    "category": row["category"].strip(),
                    "person": (row.get("person") or "Me").strip(),
                    "description": (row.get("description") or "").strip(),
                    "amount": amount,
                    "discretionary": (row.get("discretionary") or "").strip().lower() in TRUE,
                    "source": source,
                    "notes": (row.get("notes") or "").strip(),
                }
            )
    if problems:
        sys.exit("Fix these rows first:\n" + "\n".join(problems))
    return items


def summarise(items):
    by_category = defaultdict(float)
    by_source = defaultdict(float)
    by_person = defaultdict(float)
    bank_by_category = defaultdict(float)
    discretionary = 0.0

    for it in items:
        by_category[it["category"]] += it["amount"]
        by_source[it["source"]] += it["amount"]
        by_person[it["person"]] += it["amount"]
        if it["source"] == "bank":
            bank_by_category[it["category"]] += it["amount"]
        if it["discretionary"]:
            discretionary += it["amount"]

    total = sum(by_category.values())
    return {
        "period": "monthly",
        "line_count": len(items),
        "total": round(total, 2),
        "by_category": {k: round(v, 2) for k, v in sorted(by_category.items())},
        "by_person": {k: round(v, 2) for k, v in sorted(by_person.items())},
        "by_source": {k: round(v, 2) for k, v in sorted(by_source.items())},
        "bank_expected_by_category": {
            k: round(v, 2) for k, v in sorted(bank_by_category.items())
        },
        "bank_expected_total": round(by_source.get("bank", 0.0), 2),
        "payslip_deducted_total": round(by_source.get("payslip", 0.0), 2),
        "discretionary_total": round(discretionary, 2),
        "discretionary_pct_of_total": round(100 * discretionary / total, 1) if total else 0.0,
        "note": (
            "Compare bank statement actuals against bank_expected_by_category, "
            "never against by_category. Payslip lines never touch the account."
        ),
    }


def main():
    items = load(CSV_IN)
    baseline = summarise(items)
    ITEMS_OUT.write_text(json.dumps({"line_items": items}, indent=2) + "\n")
    BASE_OUT.write_text(json.dumps(baseline, indent=2) + "\n")

    print(f"{len(items)} budget lines -> {ITEMS_OUT.relative_to(ROOT)}")
    print(f"Monthly total       {baseline['total']:>12,.2f}")
    print(f"  of which bank     {baseline['bank_expected_total']:>12,.2f}   <- compare actuals to this")
    print(f"  of which payslip  {baseline['payslip_deducted_total']:>12,.2f}")
    print(
        f"  discretionary     {baseline['discretionary_total']:>12,.2f}"
        f"   ({baseline['discretionary_pct_of_total']}% of total)"
    )


if __name__ == "__main__":
    main()
