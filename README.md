# budget-kit

**A personal finance brain you run yourself.** Hand it three months of bank
statements and a budget, and it tells you where the money actually went versus
where you said it would go, in plain language, with the awkward bits included.

It is built for South Africa (rands, SARS tax tables, prime-linked home loans)
but nothing except the tax skill is country-specific.

## You need two repos

This one is the **workspace**: the budget model, the scripts, and the knowledge
of how to do the analysis properly. It has no brain of its own.

The brain comes from **[loopling](https://github.com/Vivzboy/loopling)**, a
reusable agent runtime that supplies memory, scheduling, browser automation,
research and a Telegram channel so you can ask it things from your phone.

```bash
git clone https://github.com/Vivzboy/loopling.git    ~/agent-apps/loopling
git clone https://github.com/Vivzboy/budget-kit.git  ~/agent-apps/budget-kit
```

Point your loopling at this folder and it becomes your finance brain. It also
works with Claude Code opened directly in here, without loopling, if you only
want the monthly review and not an always-on agent.

---

## What it actually does

- **Actual versus expected.** Parses your statements, categorises every
  transaction, and compares real spend against your budget per category. This is
  the core loop and the reason the repo exists.
- **Catches the things you would not.** Subscriptions you forgot, categories
  that drift up quietly every month, duplicate cover, the gap between what you
  think you spend on eating out and what you spend on eating out.
- **Models your home loan.** What a lump-sum payment actually saves, and the
  answer to the question most people get wrong: keep the installment and finish
  early, or lower the installment.
- **Scores you against your own principles**, not generic advice. You write down
  what you care about once, and every review is judged against that.
- **Draws it.** Generates a standalone HTML dashboard you can open in a browser.
- **Lets you keep the budget wherever you think.** A real Excel workbook with live
  summary formulas, or a CSV that diffs cleanly in git. Both feed the same model.

## You do not have to fill in the templates by hand

The files in here are a starting shape, not a form to complete. The faster route
is to hand your agent everything you have and let it build them for you.

Open the folder with your agent and say something like:

```
You're operating in the budget-kit workspace. Read AGENT.md.
I'm setting up for the first time. Here's everything I've got.
```

Then dump it. Whatever exists, in whatever state:

- The budget spreadsheet you already keep, however messy, in any format
- Bank statements and payslips, dropped into `budget/docs/`
- Policy schedules, loan statements, retirement fund statements
- What you are actually trying to do with your money, in your own words. Paying
  off the car, buying a place, stopping the feeling that it evaporates by the
  20th, retiring before you are too tired to enjoy it
- What you already suspect is wrong, even if you cannot prove it

The agent turns that into `profile.md`, a populated budget, and a merchant map
that already knows your shops. If something is missing it asks rather than
inventing a number.

If you would rather be interviewed than write, say so and it will ask you the
questions instead.

## It gets more useful the longer you run it

The first month is the worst one. The merchant map has never seen your shops, so
the categoriser hands back a pile it cannot place, and the analysis is thinner
than it will be. That is expected, not a fault.

What changes with use:

- **The merchant map learns your life.** Two or three months and the manual pile
  is nearly empty.
- **`profile.md` accumulates.** Every review writes back what it learned, so the
  agent stops asking you things you have already told it.
- **Trends appear.** A single month cannot show drift. Three can, and drift is
  where money actually leaks: the category that creeps up 6% a month until it is
  double, invisible in any one statement.
- **The advice narrows.** Early reviews state the obvious because that is all
  the data supports. Later ones know your patterns, your principles and what you
  have already decided not to do.

Reshape it as you go. Change the categories, rewrite the skills, replace the
dashboard, add scripts for whatever you care about that nobody else would. It is
MIT and it is yours the moment you clone it. The version you are running in a
year should not look much like this one.

## What it deliberately does not do

- Connect to your bank. You hand it files. Nothing of yours leaves your machine
  except what your agent runtime sends to its model.
- Give you regulated financial advice. It is a very good analyst and it is not
  an adviser. Tax figures change every February.
- Judge you. It reports what the numbers say. What you do about it is yours.

---

## Quick start

```bash
cd ~/agent-apps/budget-kit
cp config.example.json config.json
python3 -m venv .venv && ./.venv/bin/pip install pdfplumber
```

Drop your statements into `budget/docs/`, then tell your agent:

```
You're operating in the budget-kit workspace. Read AGENT.md.
I'm setting up for the first time. Here's everything I've got.
```

It builds the rest with you. Prefer to set it up by hand? Full walkthrough in
**[SETUP.md](SETUP.md)**.

## What is in here

```
AGENT.md                     ← how an agent operates in this workspace (it reads this first)
SETUP.md                     ← first-run guide, written for a human
config.example.json          ← currency, savings target, category list, household members
profile.template.md          ← your financial profile and principles (the agent's memory)
budget/
  budget.template.csv        ← one row per budget line, the input you actually maintain
  budget.xlsx                ← optional Excel version, generated, if you prefer a spreadsheet
  docs/                      ← drop statements and payslips here (gitignored)
  statements/                ← parsed transactions land here (gitignored)
  analyses/                  ← monthly write-ups (gitignored)
scripts/
  build_budget.py            ← your budget (.csv or .xlsx) → the JSON the tools consume
  make_budget_xlsx.py        ← generate the Excel workbook, with live summary formulas
  parse_statement.py         ← statement PDF → signed transactions
  categorise.py              ← transactions → categories, using a merchant map you grow
  budget_compare.py          ← the actual-versus-expected engine
  homeloan_calc.py           ← bond and lump-sum modelling
  make_dashboard.py          ← standalone HTML dashboard
data/
  merchant_map.example.json  ← seed merchant → category mappings
skills/
  budget/SKILL.md            ← the monthly review process and how to think about it
  statement-parsing/SKILL.md ← hard-won parsing gotchas, read before writing a parser
  sa-tax/SKILL.md            ← SA tax reference, re-verify every February
```

## Privacy

`.gitignore` already excludes every file that would contain your data:
statements, payslips, your filled-in budget, your profile, parsed transactions,
analyses and dashboards. The committed files are templates and examples only.

If you fork this and push it somewhere, check `git status` before your first
commit anyway. It takes ten seconds and it is the one mistake that cannot be
undone.

## Licence

MIT. Do what you like with it.
