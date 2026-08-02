---
name: statement-parsing
description: >
  How to get clean, correctly-signed transactions out of a bank statement PDF.
  Read this before writing or adjusting a parser, and when parse_statement.py
  returns nothing or returns amounts with the wrong sign.
triggers:
  - parse statement
  - statement pdf
  - transactions
  - parser not working
---

# Getting transactions out of a statement

## Never retype figures off a rendered page

Use a library, always. Transcription errors in financial data are silent, they
survive every downstream check, and they compound. `pdfplumber` for text PDFs,
`PyMuPDF` (`fitz`) when pdfplumber struggles with layout.

## The core problem: PDF extraction destroys columns

A statement row looks like this on screen:

```
2026-03-14   WOOLWORTHS SANDTON        1,240.50            18,320.10
```

The amount is in the debit column and the balance in the balance column. Text
extraction flattens that to a single string, and now you have two numbers and no
way to know whether 1,240.50 was money in or money out. Some banks add a
trailing minus, some use brackets, some rely purely on which column it sat in,
which you no longer have.

## The fix: derive the sign from the running balance

```
amount = balance_this_row - balance_previous_row
```

Negative is money out, positive is money in. This is correct by construction,
because the bank's own balance column already did the arithmetic. It works
regardless of how that particular bank marks debits.

This is what `scripts/parse_statement.py` does.

### Three things that break it

**The first row of each account has no previous balance.** It comes back with
`amount: null` and needs a manual sign. The script lists these at the end so
they are not silently dropped.

**Multi-account statements.** If the statement covers a cheque account, a credit
card and two savings accounts, you must reset the previous balance at each
account boundary. Otherwise the delta between the last row of one account and
the first row of the next is a meaningless number, often enormous. The script
watches for `Account type:` / `Account number:` headers; if the owner's bank
words it differently, add the pattern.

**Rows out of order.** A few banks list newest first. The balance delta then
gives every sign backwards, which is easy to miss because the totals still look
plausible. Check: if the first row's balance is higher than the last row's and
the account is not being drained, they are probably reversed.

## Verify before trusting

Always run at least one of these:

- **Closing balance check.** Opening balance plus the sum of all signed amounts
  should equal the closing balance printed on the statement. If it does not, the
  parse is wrong. This is the single best check and it takes one line.
- **Eyeball the largest ten.** Sort by absolute amount and look. The biggest
  transactions are the ones you would recognise, and a sign error on a salary
  or bond payment is immediately obvious.
- **Count.** If the statement says 214 transactions and you parsed 189, find the
  missing 25 before proceeding.

## Other things that bite

- **Multi-month statements.** Very common. Check the date range and divide
  before comparing to a monthly budget.
- **Dates without years.** Some layouts print `14 Mar`. Infer the year from the
  statement header, and handle the December-to-January rollover, or a third of
  the transactions land in the wrong year.
- **Amounts split across lines.** Long merchant descriptions sometimes wrap.
  If a line has a date but no money on it, look at the next line before
  discarding it.
- **Scanned statements.** If `extract_text()` returns nothing, it is an image.
  That needs OCR (`pytesseract`), and OCR on financial figures needs checking
  digit by digit. Ask the owner for a text PDF from their banking app first; it
  is nearly always available and always better.
- **Card numbers in descriptions.** Some banks embed a masked card number in
  every line. Strip it, or the merchant map will never match.

## Adding support for a new bank

1. Extract the raw text and look at it before writing any code.
2. Find the transaction row pattern (usually a leading date) and the account
   section header.
3. Add both to the pattern lists at the top of `parse_statement.py`.
4. Run the closing balance check.
5. **Write down what was different about that bank, here, in this file.** The
   next person parsing the same bank should not have to rediscover it.

## Bank quirks seen so far

Add to this table as you meet them. It starts empty on purpose.

| Bank | Quirk | Fix |
|---|---|---|
| | | |
