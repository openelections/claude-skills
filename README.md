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

## Origin

Distilled from the CLAUDE.md files and tooling of the `openelections-data-{al,az,ca,mi,ms,or,...}` repositories, notably AL's OCR toolchain, AZ's `grid_solver.py`, and OR's `verify_precinct_totals.py`.
