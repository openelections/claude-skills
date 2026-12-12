#!/usr/bin/env python3
"""Reconcile OpenElections precinct CSVs against a reference CSV (county-level or statewide).

Sums `votes` by (county, office, district, party, candidate) on both sides and reports every difference.
Stdlib only. Exit code 0 = clean, 1 = differences, 2 = usage/input error.

Examples:
  reconcile.py --precinct 2024/counties --reference 2024/20241105__xx__general__county.csv
  reconcile.py --precinct 2024/counties/*apache*.csv --reference 2024/20241105__xx__general__precinct.csv --county Apache
  reconcile.py --precinct 2026/counties --reference 2026/20260519__al__primary__county.csv --report out.md
"""
import argparse, csv, glob, os, re, sys
from collections import defaultdict

PSEUDO_ROWS = {"total", "total votes cast", "contest totals"}


def norm_name(s):
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9 ]+", " ", s.lower())).strip()


def norm_district(s):
    out, seen = [], set()
    for p in s.split():          # collapses 'Position 1 Position 1'
        if p not in seen:
            out.append(p); seen.add(p)
    return " ".join(out).lstrip("0") or ""


def expand(paths):
    files = []
    for p in paths:
        if os.path.isdir(p):
            files += sorted(glob.glob(os.path.join(p, "**", "*.csv"), recursive=True))
        else:
            files += sorted(glob.glob(p)) or [p]
    return files


def load(files, args, stats):
    sums = defaultdict(int)
    for f in files:
        with open(f, newline="", encoding="utf-8-sig") as fh:
            for row in csv.DictReader(fh):
                if row.get("candidate", "").strip().lower() in PSEUDO_ROWS and not args.keep_total_rows:
                    continue
                county = row["county"].strip().lower()
                if args.county and county not in args.county:
                    continue
                v = (row.get("votes") or "").strip().replace(",", "")
                try:
                    n = int(v)
                except ValueError:
                    stats["non_numeric"][f] += 1     # '*', '****', blank: privacy-suppressed or missing
                    continue
                # office rows like 'Registered Voters' carry blank candidate: key still works
                key = (county, row["office"].strip().lower(), norm_district(row.get("district", "").strip().lower()),
                       "" if args.ignore_party else row.get("party", "").strip().upper(),
                       norm_name(row.get("candidate", "")))
                sums[key] += n
    return dict(sums)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--precinct", nargs="+", required=True, help="precinct CSV files, globs or directories")
    ap.add_argument("--reference", nargs="+", required=True, help="county-level or statewide CSV(s) to compare against")
    ap.add_argument("--county", action="append", type=str.lower, help="limit to county (repeatable)")
    ap.add_argument("--ignore-party", action="store_true", help="drop party from the key (blank on one side)")
    ap.add_argument("--keep-total-rows", action="store_true", help="don't skip candidate='Total' style rows")
    ap.add_argument("--tolerance", type=int, default=0, help="allowed absolute difference per row (default 0)")
    ap.add_argument("--reference-keys-only", action="store_true",
                    help="don't report precinct contests absent from the reference (e.g. local races the county file omits)")
    ap.add_argument("--report", help="also write a markdown report to this path")
    args = ap.parse_args()

    pf, rf = expand(args.precinct), expand(args.reference)
    missing = [f for f in pf + rf if not os.path.isfile(f)]
    if missing or not pf or not rf:
        print("input not found:", missing or "no files matched", file=sys.stderr); return 2

    stats = {"non_numeric": defaultdict(int)}
    mine, ref = load(pf, args, stats), load(rf, args, stats)

    mism, only_p, only_r = [], [], []
    for k in sorted(set(mine) | set(ref)):
        if k in mine and k in ref:
            if abs(mine[k] - ref[k]) > args.tolerance:
                mism.append((k, mine[k], ref[k]))
        elif k in mine:
            only_p.append((k, mine[k]))
        else:
            only_r.append((k, ref[k]))

    def fmt(k): return f"{k[0]} | {k[1]} {k[2]!r} {k[3]!r} {k[4]!r}"
    lines = []
    for k, p, r in mism:
        hint = ""
        if r and p == 2 * r: hint = "  <- exactly 2x: duplicated rows / merged columns?"
        elif p and r == 2 * p: hint = "  <- reference is 2x: precinct rows missing?"
        elif p == 0: hint = "  <- precinct sum is 0: contest dropped by parser?"
        lines.append(f"MISMATCH         {fmt(k)} | precinct={p} reference={r} diff={p - r:+d}{hint}")
    if args.reference_keys_only: only_p = []
    lines += [f"NOT_IN_REFERENCE {fmt(k)} | precinct={v}" for k, v in only_p]
    lines += [f"NOT_IN_PRECINCTS {fmt(k)} | reference={v}" for k, v in only_r]
    print("\n".join(lines))
    if stats["non_numeric"]:
        print("\nnote: skipped non-numeric votes (e.g. '****') - totals for these cells are not verified:")
        for f, n in stats["non_numeric"].items(): print(f"  {n:6d}  {f}")

    ok = len(set(mine) & set(ref)) - len(mism)
    summary = (f"{ok} keys match, {len(mism)} mismatches, {len(only_p)} only in precinct files, "
               f"{len(only_r)} only in reference")
    print("\nSummary:", summary)

    if args.report:
        by_county = defaultdict(list)
        for l in lines: by_county[l.split(None, 1)[1].split(" | ")[0]].append(l)
        with open(args.report, "w") as fh:
            fh.write(f"# Reconciliation report\n\n{summary}\n\n")
            fh.write("Classify each item below as **parser error** (fix) or **source discrepancy** "
                     "(document; keep the certified printed value unless a real source corrects it).\n\n")
            for c, ls in sorted(by_county.items()):
                fh.write(f"## {c}\n\n" + "\n".join(f"- `{l}`" for l in ls) + "\n\n")
    return 1 if (mism or only_p or only_r) else 0


if __name__ == "__main__":
    sys.exit(main())
