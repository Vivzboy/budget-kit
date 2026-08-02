#!/usr/bin/env python3
"""Bank statement PDF -> signed transactions JSON.

    python3 scripts/parse_statement.py budget/docs/statement.pdf budget/statements/txns.json

Why this is not trivial: most bank PDFs put the amount and the running balance
in separate columns, and PDF text extraction throws the column structure away.
You end up with two numbers on a line and no reliable way to tell a R500 debit
from a R500 credit.

The fix is to ignore the amount column entirely and derive the signed amount
from the change in the running balance:

    amount = balance_now - balance_previous

Negative is money out, positive is money in, and it is correct by construction
because the bank's own balance column has already done the arithmetic.

Caveats worth knowing, all covered in skills/statement-parsing/SKILL.md:
  - The first transaction of each account has no previous balance, so it comes
    out with amount null and needs a manual sign.
  - Multi-account statements must be tracked per account section, or the delta
    between the last row of one account and the first of the next is nonsense.
  - Statements often span several months. Divide by the number of months before
    comparing to a monthly budget.
"""
import argparse
import json
import re
import sys
from pathlib import Path

try:
    import pdfplumber
except ImportError:
    sys.exit(
        "pdfplumber is not installed.\n"
        "  python3 -m venv .venv && ./.venv/bin/pip install pdfplumber\n"
        "then run this with ./.venv/bin/python"
    )

# A date at the start of a line is what marks a transaction row.
DATE_PATTERNS = [
    re.compile(r"^(\d{4}-\d{2}-\d{2})\s+(.*)$"),
    re.compile(r"^(\d{2}/\d{2}/\d{4})\s+(.*)$"),
    re.compile(r"^(\d{2}\s+\w{3}\s+\d{4})\s+(.*)$"),
]

# Money on the line, with or without a currency symbol.
MONEY = re.compile(r"[R$£€]?\s?-?[\d,]+\.\d{2}-?")

# Statements that cover several accounts announce each section.
ACCOUNT_HEADERS = [
    re.compile(r"Account type:\s*(.+?)\s+Account number:\s*(\w+)", re.I),
    re.compile(r"Account\s+Number\s*:?\s*(\w+)", re.I),
]


def to_float(token):
    s = token.strip()
    trailing_negative = s.endswith("-")
    for ch in "R$£€, ":
        s = s.replace(ch, "")
    s = s.rstrip("-")
    value = float(s)
    return -value if trailing_negative else value


def match_date(line):
    for pattern in DATE_PATTERNS:
        m = pattern.match(line)
        if m:
            return m.group(1), m.group(2)
    return None, None


def match_account(line):
    for pattern in ACCOUNT_HEADERS:
        m = pattern.search(line)
        if m:
            groups = m.groups()
            return (groups[0], groups[1]) if len(groups) > 1 else ("Account", groups[0])
    return None


def parse(path):
    with pdfplumber.open(path) as pdf:
        text = "\n".join(page.extract_text() or "" for page in pdf.pages)

    account_type, account_number = "Unknown", "Unknown"
    previous_balance = None
    transactions = []

    for line in text.split("\n"):
        line = line.strip()
        if not line:
            continue

        header = match_account(line)
        if header:
            account_type, account_number = header
            previous_balance = None          # never span the delta across accounts
            continue

        date, rest = match_date(line)
        if not date:
            continue

        amounts = MONEY.findall(rest)
        if not amounts:
            continue

        # The running balance is conventionally the last money value on the row.
        balance = to_float(amounts[-1])
        first_money = MONEY.search(rest)
        description = rest[: first_money.start()].strip() if first_money else rest

        signed = None if previous_balance is None else round(balance - previous_balance, 2)
        previous_balance = balance

        transactions.append(
            {
                "date": date,
                "description": description,
                "amount": signed,
                "balance": balance,
                "account_type": account_type,
                "account_number": account_number,
            }
        )

    return transactions


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("pdf")
    ap.add_argument("out")
    args = ap.parse_args()

    txns = parse(args.pdf)
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(json.dumps(txns, indent=2) + "\n")

    unsigned = [t for t in txns if t["amount"] is None]
    money_out = sum(-t["amount"] for t in txns if t["amount"] and t["amount"] < 0)
    money_in = sum(t["amount"] for t in txns if t["amount"] and t["amount"] > 0)
    dates = sorted(t["date"] for t in txns)

    print(f"{len(txns)} transactions -> {args.out}")
    if dates:
        print(f"covering {dates[0]} to {dates[-1]}")
    print(f"money in  {money_in:>14,.2f}")
    print(f"money out {money_out:>14,.2f}")

    if unsigned:
        print(f"\n{len(unsigned)} row(s) are the first of an account and have no signed amount.")
        print("Set these by hand before categorising:")
        for t in unsigned:
            print(f"  {t['date']}  {t['description'][:50]:50}  balance {t['balance']:,.2f}")
    if not txns:
        print("\nNothing parsed. Your bank's layout probably differs.")
        print("Read skills/statement-parsing/SKILL.md before adjusting the patterns.")


if __name__ == "__main__":
    main()
