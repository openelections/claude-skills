---
name: oe-reconcile-totals
description: Verify OpenElections precinct results against county-level, statewide, or printed totals before committing or merging. Use when converting election results to the OpenElections CSV format, checking a parsed precinct file, auditing OCR/PDF-derived data, cross-checking county files against a statewide file, or investigating why precinct sums disagree with county figures. Also use to write a discrepancy report.
---

# Reconcile precinct totals

A parser that "runs" has proven nothing. Every precinct file must be tied to an independent total before it is written or merged. Never write unverified rows into the data repo.

## The verification hierarchy (strongest first)

1. **Certified county-level CSV** for the same election (`..__county.csv`). Ground truth; needs no OCR.
2. **Statewide consolidated file**: group county precinct files by `(county, office, district, candidate)` and sum `votes`; must equal the statewide file restricted to that county.
3. **Printed totals in the source** (TOTAL row/column of the PDF, Clarity summary, "Statement of Votes Cast" summary). Proves internal consistency only.
4. **Report identities** (candidates + write-ins = total votes cast; TVC + over + under = ballots cast). Use these to *repair* OCR (see `oe-ocr-repair-by-identities`), not as the sole proof.

Prefer 1 or 2. Use 3 only when nothing else exists, and say so.

## Run it

```bash
python3 <skill>/scripts/reconcile.py \
  --precinct 2024/counties \
  --reference 2024/20241105__xx__general__county.csv \
  [--county Apache] [--ignore-party] [--reference-keys-only] [--tolerance N] [--report discrepancies.md]
```

- `--precinct` takes files, globs, or directories (recursive). `--reference` is a county-level *or* statewide file; both work since votes are summed by key.
- Keys are normalized: case, punctuation, whitespace, leading zeros on districts, duplicated district text (`Position 1 Position 1`).
- `--ignore-party` when party is blank on one side (many general files). `--reference-keys-only` when the reference omits local contests the precinct files include; otherwise they flood the output as `NOT_IN_REFERENCE`.
- Exit 0 clean, 1 differences. Wire it in as a gate: no write unless clean.
- Rows with non-numeric votes (`****` privacy suppression, `*`) are skipped and listed; those cells are **unverified**, so state that.

## Reading the output

| Output | Usual cause |
|---|---|
| `MISMATCH ... exactly 2x` | duplicated rows, or two source columns merged into one candidate |
| `MISMATCH ... precinct sum is 0` | contest dropped by the parser (continuation page, new table) |
| small `diff` on one candidate | OCR digit noise or a typo'd source cell |
| `NOT_IN_PRECINCTS` | missing contest or page; candidate name drift |
| `NOT_IN_REFERENCE` | local/nonpartisan contest the reference omits, or a misspelled candidate (check for a paired NOT_IN_PRECINCTS with a similar name) |
| both a `NOT_IN_*` pair with near-identical names | name normalization issue; fix names, don't treat as vote errors |

Seen in practice: precinct sums legitimately fall short when a county prints unattributable rows (Luna NM), or when privacy-suppressed rows are excluded (Maricopa AZ). Document these rather than "fixing" them.

## Classify every difference, then report

Each remaining difference is one of:

- **Parser error**: fix the parser and re-run.
- **Source discrepancy**: the sources disagree with each other (e.g. county summary registered 53,303 vs SOS 53,295; a summary that is 1 higher than the sum of its own precinct pages). Do not "correct" it.

Convention: keep the certified source's printed value, even when it is demonstrably a typo, unless a corrected value has a real source. A matching printed TOTAL proves a crosstab right even when precinct sums disagree. A typo'd crosstab cell has a consistently wrong TOTAL too, so internal TOTAL reconciliation cannot catch it; only an independent source can.

Write findings to `YYYYMMDD-<state>-<topic>-discrepancies.md` alongside the data (`--report` gives a skeleton grouped by county) instead of leaving them in chat. For each item record: contest, candidate, expected vs actual, which source, classification, and decision.

## When writing a new parser

Include the verification step in the parser itself and print mismatches with context (contest, candidate, expected vs actual). Gate writes on it. When fixing a failing county, scope the fix to the mismatched contests only so a run can add verified data but never regress it.

## Also run the format tests

Reconciliation checks the numbers, not the format. Still run the four `openelections-data-tests` suites (`file_format`, `duplicate_entries`, `missing_values`, `vote_breakdown_totals`, pinned `v2.2.0`), with `--files` for just the changed CSVs.
