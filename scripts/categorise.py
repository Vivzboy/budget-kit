#!/usr/bin/env python3
"""Apply the merchant map to parsed transactions, and report what it could not place.

    python3 scripts/categorise.py budget/statements/txns.json budget/statements/txns_categorised.json

This is deliberately only half automatic. The map handles the merchants you have
already seen; everything else it hands back to you, because only you know
whether the supermarket run was groceries or a birthday present. Add the
newcomers to data/merchant_map.json and re-run. The map gets better every month
and the manual pile shrinks.

Anything matching an exclusion rule in config.json is dropped rather than
categorised: transfers between your own accounts, credit-card repayments and
salary are not spending. Counting a card repayment as spend double-counts every
purchase on that card.
"""
import argparse
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def load_json(path, fallback=None):
    p = Path(path)
    if not p.exists():
        if fallback is not None:
            return fallback
        sys.exit(f"Missing {p}")
    return json.loads(p.read_text())


def load_map():
    """merchant_map.json if you have one, otherwise the shipped example."""
    live = ROOT / "data" / "merchant_map.json"
    example = ROOT / "data" / "merchant_map.example.json"
    if live.exists():
        return json.loads(live.read_text()), live
    print(f"No data/merchant_map.json yet, using the example. Copy it to start your own.")
    return json.loads(example.read_text()), example


def is_excluded(description, rules):
    upper = description.upper()
    return any(r.upper() in upper for r in rules if not r.startswith("_comment"))


def categorise(description, mapping):
    """First matching pattern wins, so put specific rules above general ones."""
    upper = description.upper()
    for category, patterns in mapping.items():
        if category.startswith("_"):
            continue
        for pattern in patterns:
            if pattern.upper() in upper:
                return category
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("txns")
    ap.add_argument("out")
    args = ap.parse_args()

    txns = load_json(args.txns)
    mapping, map_path = load_map()
    config = load_json(ROOT / "config.json", fallback=load_json(ROOT / "config.example.json"))
    exclusions = config.get("statement_parsing", {}).get("exclude_from_spend", [])

    out, unmatched, excluded = [], [], 0
    for t in txns:
        if t.get("amount") is None:
            continue
        if is_excluded(t["description"], exclusions):
            excluded += 1
            continue
        category = categorise(t["description"], mapping)
        t = dict(t, category=category)
        out.append(t)
        if category is None and t["amount"] < 0:
            unmatched.append(t)

    Path(args.out).write_text(json.dumps(out, indent=2) + "\n")

    placed = [t for t in out if t["category"] and t["amount"] < 0]
    by_category = defaultdict(float)
    for t in placed:
        by_category[t["category"]] += -t["amount"]

    print(f"{len(out)} transactions -> {args.out}")
    print(f"{excluded} excluded as transfers, card repayments or salary")
    print(f"{len(placed)} categorised, {len(unmatched)} still need a home\n")

    for category, total in sorted(by_category.items(), key=lambda kv: -kv[1]):
        print(f"  {category:22} {total:>12,.2f}")

    if unmatched:
        unmatched_total = sum(-t["amount"] for t in unmatched)
        print(f"\nUncategorised spend: {unmatched_total:,.2f} across {len(unmatched)} transactions.")
        print(f"Add the recurring ones to {map_path.name} and re-run.\n")

        merged = defaultdict(lambda: [0, 0.0])
        for t in unmatched:
            key = re.sub(r"\s+", " ", t["description"])[:40].strip()
            merged[key][0] += 1
            merged[key][1] += -t["amount"]
        for desc, (count, total) in sorted(merged.items(), key=lambda kv: -kv[1][1])[:25]:
            print(f"  {total:>10,.2f}  x{count:<3}  {desc}")


if __name__ == "__main__":
    main()
