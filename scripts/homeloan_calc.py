#!/usr/bin/env python3
"""Home loan modelling, and specifically what a lump sum actually buys you.

    # What does a 100,000 lump sum do if you keep paying the same installment?
    python3 scripts/homeloan_calc.py --balance 1500000 --rate 10.5 --installment 15000 --capital 100000

    # Same lump sum, but take the lower installment instead
    python3 scripts/homeloan_calc.py --balance 1500000 --rate 10.5 --years-left 18 --capital 100000 --mode installment

    # Just work out the installment
    python3 scripts/homeloan_calc.py --balance 1500000 --rate 10.5 --years-left 20 --installment-only

The one thing most people get wrong: paying a lump sum and KEEPING the
installment usually saves several times more interest than paying the same lump
sum and taking the lower installment. The first shortens the loan; the second
just makes this month easier. Both are valid, they answer different questions,
and the difference is large enough to be worth showing someone before they
choose.

Before you run this for real, look up the current prime rate. It moves with the
central bank and a stale rate silently invalidates every number below.
"""
import argparse


def installment_for(balance, annual_rate_pct, years):
    r = annual_rate_pct / 100 / 12
    n = int(round(years * 12))
    if r == 0:
        return balance / n
    return balance * r * (1 + r) ** n / ((1 + r) ** n - 1)


def amortise(balance, annual_rate_pct, installment, capital_at_month=None,
             capital_amount=0.0, max_months=1200):
    """Run the loan to zero. Returns (months, total_interest)."""
    r = annual_rate_pct / 100 / 12
    bal = float(balance)
    total_interest = 0.0
    month = 0

    if installment <= bal * r and capital_amount == 0:
        raise SystemExit(
            f"An installment of {installment:,.2f} does not cover the monthly interest "
            f"of {bal * r:,.2f}. The balance would grow forever. Check your inputs."
        )

    while bal > 0.01 and month < max_months:
        month += 1
        interest = bal * r
        total_interest += interest
        bal += interest - min(installment, bal + interest)
        if capital_at_month and month == capital_at_month:
            bal = max(0.0, bal - capital_amount)
    return month, total_interest


def term(months):
    return f"{months // 12}y {months % 12}m"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--balance", type=float, required=True, help="outstanding balance")
    ap.add_argument("--rate", type=float, required=True, help="annual rate %%, e.g. 10.5")
    ap.add_argument("--installment", type=float, help="current monthly installment")
    ap.add_argument("--years-left", type=float, help="remaining term, if you don't know the installment")
    ap.add_argument("--capital", type=float, default=0.0, help="lump sum to model")
    ap.add_argument("--capital-month", type=int, default=1, help="month the lump sum is paid")
    ap.add_argument("--mode", choices=["term", "installment"], default="term",
                    help="term: keep paying the same, finish sooner. installment: keep the term, pay less monthly.")
    ap.add_argument("--installment-only", action="store_true")
    ap.add_argument("--symbol", default="R")
    args = ap.parse_args()

    S = args.symbol

    def money(x):
        return f"{S}{x:,.0f}"

    if args.installment_only:
        if not args.years_left:
            raise SystemExit("--installment-only needs --years-left")
        pay = installment_for(args.balance, args.rate, args.years_left)
        print(f"Installment on {money(args.balance)} at {args.rate}% over {args.years_left:g} years: {money(pay)}")
        return

    installment = args.installment or installment_for(args.balance, args.rate, args.years_left or 20)

    base_months, base_interest = amortise(args.balance, args.rate, installment)
    print(f"\nBalance {money(args.balance)} at {args.rate}% a year, paying {money(installment)} a month")
    print(f"  Paid off in       {term(base_months)}")
    print(f"  Total interest    {money(base_interest)}")

    if not args.capital:
        print("\n(Pass --capital to model a lump sum.)")
        return

    print(f"\nAdding a {money(args.capital)} lump sum in month {args.capital_month}:\n")

    keep_months, keep_interest = amortise(
        args.balance, args.rate, installment,
        capital_at_month=args.capital_month, capital_amount=args.capital,
    )
    saved_interest = base_interest - keep_interest
    saved_months = base_months - keep_months

    print("  Option A — keep the installment, finish earlier")
    print(f"    Paid off in     {term(keep_months)}   ({saved_months} months sooner)")
    print(f"    Interest saved  {money(saved_interest)}")

    remaining_years = base_months / 12
    lower = installment_for(max(args.balance - args.capital, 0.01), args.rate, remaining_years)
    _, lower_interest = amortise(args.balance - args.capital, args.rate, lower)
    monthly_relief = installment - lower
    lower_saved = base_interest - lower_interest

    print("\n  Option B — keep the term, lower the installment")
    print(f"    New installment {money(lower)}   ({money(monthly_relief)} a month freed up)")
    print(f"    Interest saved  {money(lower_saved)}")

    print()
    if saved_interest > lower_saved and lower_saved > 0:
        ratio = saved_interest / lower_saved
        print(f"  Option A saves {ratio:.1f}x more interest than option B.")
    print("  A is the better financial answer. B is the better answer if cash flow is tight")
    print("  right now, and there is no shame in that. Just choose it knowingly.")
    print("\n  Rates move. Re-check prime before acting on any of this.\n")


if __name__ == "__main__":
    main()
