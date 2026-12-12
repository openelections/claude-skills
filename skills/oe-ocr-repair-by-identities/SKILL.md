---
name: oe-ocr-repair-by-identities
description: Repair OCR digit errors in scanned election-result tables (precinct x candidate grids, canvass/statement-of-votes PDFs) by forcing the report's own arithmetic identities to hold, using an integer program. Use when OCR'd precinct results don't sum to the printed totals, when several OCR reads of the same cell disagree, or when converting scanned canvass PDFs to OpenElections CSVs. Pair with oe-reconcile-totals for the final gate.
---

# Repair OCR'd tables from the report's own identities

OCR of dense numeric tables fails on single digits (3/8, 1/7, 5/6, dropped digits). A scanned election report is highly redundant: every row and column has a printed total. That redundancy is enough to choose the right value for nearly every cell, without eyeballing images.

## Method

1. **Read each cell more than once.** Different OCR variants/DPIs/crops, or row-band and per-cell digit-only passes. Collect all reads per cell: `cells = {key: [reads...]}`. More distinct reads mean better candidate values; reads are votes, not truth.
2. **Write the identities** the printed report guarantees, each as `{cell: coefficient}` meaning `sum(coef*value) == 0`:
   - candidates + write-ins = Total Votes Cast (per precinct)
   - TVC + over votes + under votes = Contest Totals / ballots cast
   - each column of precincts = the printed Totals row (and each row = its row total)
   - printed vote % consistent with the votes
   - Contest Totals = N x Ballots Cast where every voter can vote in the contest
   - registered voters >= ballots cast
3. **Solve.** `scripts/grid_solver.py` picks one value per cell, minimizing cost, where a read value is cheaper the more often it was read. A cell may also take a one-digit misread of a read value (or an implied value if `implied=True`). It uses `scipy.optimize.milp`.
4. **Gate the write.** Run `oe-reconcile-totals` against the certified county file. Only write contests that pass.

```python
from grid_solver import solve
sol = solve(cells, constraints, time_limit=60, wide=True, implied=False, fixed={"t_tvc": 414})
# returns {cell: value} or None if infeasible
```

See `scripts/demo.py` for a runnable 2x2 example in which the majority OCR read (83) is wrong and the identities select the right value (85). Needs `scipy` and `numpy` (`uv run --with scipy --with numpy python3 demo.py`).

## Parameters and behavior

- `wide=True` widens each cell's domain to one-digit alternatives of every read. Turn it off for big grids to cut solve time; turn it on when reads are poor.
- `implied=True` also allows the value an identity implies from the other cells' most-read values. Useful when a cell was never read correctly.
- `fixed` pins cells you read by eye from the page image. Keep these in a clearly named dict (`MANUAL`, `OVERRIDES`) in the parser so hand corrections are auditable.
- `time_limit` is per solve; hard grids are slow. Solve one contest/table at a time, not the whole document.
- Returns `None` when the identities are inconsistent with every allowed value. That usually means a wrong identity (a contest where not every voter can vote, a row that isn't part of the total) or a cell that needs `fixed`. Don't loosen constraints silently.

## Do not trust the solver blindly

- **Underdetermined grids**: with few identities many assignments tie. Check that the solution matches any independent anchor (county total, printed %).
- **Typos in the source itself**: if the printed number is wrong, the printed totals are usually wrong in the same way, so identities hold and the error is invisible. Only an independent source catches this (see `oe-reconcile-totals`).
- **Shared misreads**: if every read agrees on a wrong digit, the solver prefers it unless an identity contradicts it. Run more diverse reads (different DPI, crop, engine) before concluding.
- Report every cell the solver changed from its majority read; those are your review list.

## Related practices from this project

- **Take candidate names from a totals-join, not OCR of rotated/vertical headers.** Within a contest, a candidate's county total uniquely identifies its column. Match precinct-table columns to county rows by their Totals-row values (precinct pages often order candidates differently than the summary).
- **Repair scope**: when a county partly verifies, re-run only the mismatched contests so a run can add verified data but never regress it.
- **Cache OCR output** per page keyed by the PDF basename so repair iterations are free; run writers sequentially since concurrent processes race on the CSVs.
- **Orientation**: some scans are rotated 90 degrees, and a few are rotated 180 degrees opposite the rest of the same set. Confirm orientation before extracting.
- **Precinct names with unquoted commas** ("Dist. 1, Bellemont Precinct"): never parse model/OCR CSV text with a fixed field-count split; anchor on the office label or a known candidate name.
- **Models drop zero-vote candidates and Over/Under rows** in LLM extraction. Include them in the identities so a dropped row shows up as an infeasible or mismatched sum.

## OCR backend

This skill is backend-agnostic: it consumes reads, however obtained. Check the target repo's CLAUDE.md for its designated OCR engine before choosing one (several repos mandate PaddleOCR, one uses tesseract, one uses a vision-LLM ladder). Don't introduce a different engine without approval.
