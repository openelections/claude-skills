# claude-skills

Claude Code skills for converting and verifying OpenElections results data. Each skill lives in `skills/<name>/` with a `SKILL.md` and any bundled scripts.

| Skill | Purpose |
|---|---|
| `oe-reconcile-totals` | Verify precinct CSVs against county/statewide/printed totals; classify and report discrepancies. |
| `oe-ocr-repair-by-identities` | Repair OCR'd digit errors in scanned result tables using the report's own sum identities (integer program). |

## Install

Copy or symlink a skill into `~/.claude/skills/` (all projects) or `<repo>/.claude/skills/` (one repo):

```bash
ln -s "$PWD/skills/oe-reconcile-totals" ~/.claude/skills/oe-reconcile-totals
```

## Usage

Once installed, Claude picks a skill up from its description, so you can just ask in plain language. Example prompts:

- *"I just converted the Apache County precinct PDF to CSV. Check it against the county file before I commit."* → `oe-reconcile-totals`
- *"Cross-check `counties/` against the statewide precinct file and write a discrepancy report."* → `oe-reconcile-totals`
- *"These OCR'd canvass tables don't sum to the printed totals. Fix the digit errors."* → `oe-ocr-repair-by-identities`, then `oe-reconcile-totals` as the final gate

### Running the bundled scripts directly

**Reconcile** precinct files against a county-level or statewide reference (stdlib only; exit code 0 = clean, 1 = differences, 2 = input error):

```bash
# a directory of county precinct files vs. the certified county CSV
python3 skills/oe-reconcile-totals/scripts/reconcile.py \
  --precinct 2024/counties --reference 2024/20241105__xx__general__county.csv

# one county, with a markdown discrepancy report
python3 skills/oe-reconcile-totals/scripts/reconcile.py \
  --precinct 2024/counties/*apache*.csv \
  --reference 2024/20241105__xx__general__precinct.csv \
  --county Apache --report discrepancies.md
```

Other flags: `--ignore-party`, `--tolerance N`, `--keep-total-rows`, `--reference-keys-only`. Run with `--help` for details.

**OCR repair** solves for the cell values that satisfy the report's row/column sum identities, given several OCR reads per cell. Run the worked example, where the majority read (83) is wrong and the identities select 85:

```bash
cd skills/oe-ocr-repair-by-identities/scripts
uv run --with scipy --with numpy python3 demo.py
```

In your own code, `from grid_solver import solve` and call `solve(cells, constraints, fixed=...)`. See `demo.py` for the input shapes.

## Origin

Distilled from the CLAUDE.md files and tooling of the `openelections-data-{al,az,ca,mi,ms,or,...}` repositories, notably AZ's `grid_solver.py`, and OR's `verify_precinct_totals.py`.
