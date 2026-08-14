#!/usr/bin/env python3
"""
reproduce_paper.py — Regenerate every table and statistic reported in the paper.

Usage:
    python src/reproduce_paper.py            # print to stdout
    python src/reproduce_paper.py --save     # also write results/ files

No third-party packages are required (Python 3.10+ standard library only).
"""

from __future__ import annotations

import argparse
import csv
import math
import statistics
from collections import defaultdict
from pathlib import Path

import tci as T

ROOT = Path(__file__).resolve().parent.parent
RESULTS = ROOT / "results"


def rule(title: str) -> None:
    print("\n" + "=" * 72)
    print(title)
    print("=" * 72)


def main(save: bool = False) -> None:
    ds = T.load()
    scored = ds.scored
    scores = [w["tci"] for w in scored]

    rule("DATASET")
    print(f"words                 : {len(ds.words)}")
    print(f"sense entries         : {len(ds.senses)}")
    print(f"words with F > 0      : {len(scored)}")
    excluded = [w["romanization"] for w in ds.words if w["tci"] is None]
    print(f"excluded (F = 0)      : {', '.join(excluded) or 'none'}")

    # ---- Table I: distribution of dimension counts -----------------------
    rule("TABLE I  Distribution of Dimension Counts (n=200)")
    dims = [w["sense_count_D"] for w in ds.words]
    bins = [("1", 1, 1), ("2", 2, 2), ("3", 3, 3), ("4", 4, 4),
            ("5-6", 5, 6), ("7-9", 7, 9), ("10-15", 10, 15)]
    print(f"mean = {statistics.mean(dims):.2f}, SD = {statistics.pstdev(dims):.2f}, "
          f"min = {min(dims)}, max = {max(dims)}")
    for label, lo, hi in bins:
        n = sum(1 for d in dims if lo <= d <= hi)
        print(f"  {label:>6} : {n:>3} ({n / len(dims) * 100:5.1f}%)")

    # ---- Table II: category means ----------------------------------------
    rule("TABLE II  Dimension Counts and Maturity by Category")
    overall = statistics.mean(dims)
    by_cat: dict[str, list[int]] = defaultdict(list)
    for w in ds.words:
        by_cat[w["category_en"] or w["category_ja"]].append(w["sense_count_D"])
    print(f"maturity threshold = overall mean = {overall:.2f}")
    for cat in sorted(by_cat, key=lambda c: c.split(".")[0].zfill(2)):
        v = by_cat[cat]
        m = statistics.mean(v)
        print(f"  {cat:<34} n={len(v):>3}  mean={m:5.2f}  "
              f"{'Mature' if m > overall else 'Low'}")

    # ---- Table III: translation collisions -------------------------------
    rule("TABLE III  Thai Translation Collisions")
    col = T.collisions(ds.senses)
    print(f"distinct Thai expressions used : "
          f"{len({(s['thai_translation'] or '').strip() for s in ds.senses if s['thai_translation'].strip()})}")
    print(f"collisions (>= 2 adjectives)   : {len(col)}")
    print("top 5:")
    for thai, adjs in col[:5]:
        print(f"  {thai:<14} {len(adjs)}  {', '.join(adjs)}")

    # ---- Table IV: top TCI words -----------------------------------------
    rule("TABLE IV  Top 10 TCI Words")
    top = sorted(scored, key=lambda w: -w["tci"])
    print(f"mean = {statistics.mean(scores):.2f}, "
          f"SD(population) = {statistics.pstdev(scores):.2f}, "
          f"SD(sample) = {statistics.stdev(scores):.2f}, "
          f"max = {max(scores):.2f}")
    print(f"{'rank':>4}  {'word':<14}{'D':>3}{'F':>9}{'TCI':>8}")
    for i, w in enumerate(top[:10], 1):
        print(f"{i:>4}  {w['romanization']:<14}{w['sense_count_D']:>3}"
              f"{w['bccwj_freq_F']:>9}{w['tci']:>8.2f}")

    # ---- Section IV-C: threshold sensitivity -----------------------------
    rule("SECTION IV-C  Threshold sensitivity analysis")
    top10 = {w["romanization"] for w in top[:10]}
    print(f"{'k':>6}{'mu+k*sigma':>12}{'flagged':>9}{'%':>8}   top-10 all retained?")
    for k in (0.0, 0.25, 0.5, 0.75, 1.0):
        t = T.threshold(scores, k)
        flagged = T.flag_words(scored, k)
        names = {w["romanization"] for w in flagged}
        print(f"{k:>6.2f}{t:>12.2f}{len(flagged):>9}{len(flagged) / len(scored) * 100:>7.1f}%"
              f"   {'yes' if top10 <= names else 'NO'}")
    print("\nRanking is threshold-independent: the threshold selects a prefix of the\n"
          "TCI-sorted list, so the Top-10 is identical at every level tested.")

    # ---- Section V-A: non-redundancy of the two components ---------------
    rule("SECTION V-A  Non-redundancy of D and F")
    D = [w["sense_count_D"] for w in scored]
    F = [w["bccwj_freq_F"] for w in scored]
    LF = [math.log10(f) for f in F]
    r_log = T.pearson_r(D, LF)
    r_raw = T.pearson_r(D, F)
    print(f"Pearson r (D, log10 F) = {r_log:.3f}   R^2 = {r_log ** 2:.3f}   n = {len(scored)}"
          "   <- reported in the paper")
    print(f"Pearson r (D, raw F)   = {r_raw:.3f}   R^2 = {r_raw ** 2:.3f}")
    print(f"On the log scale: shared variance {r_log ** 2 * 100:.1f}%, "
          f"non-overlapping {100 - r_log ** 2 * 100:.1f}%")
    print("Note: TCI multiplies D by log10(F), so log10(F) is the quantity whose\n"
          "redundancy with D actually matters.")

    # ---- optional file output --------------------------------------------
    if save:
        RESULTS.mkdir(exist_ok=True)
        with open(RESULTS / "tci_ranked.csv", "w", newline="", encoding="utf-8") as f:
            wtr = csv.writer(f)
            wtr.writerow(["rank", "word_jp", "romanization", "D", "F", "TCI",
                          "flagged_at_mu+0.5sigma"])
            cut = T.threshold(scores, 0.5)
            for i, w in enumerate(top, 1):
                wtr.writerow([i, w["word_jp"], w["romanization"], w["sense_count_D"],
                              w["bccwj_freq_F"], f"{w['tci']:.2f}",
                              "yes" if w["tci"] > cut else "no"])
        with open(RESULTS / "threshold_sensitivity.csv", "w", newline="", encoding="utf-8") as f:
            wtr = csv.writer(f)
            wtr.writerow(["k", "threshold", "n_flagged", "pct_flagged"])
            for k in (0.0, 0.25, 0.5, 0.75, 1.0):
                t = T.threshold(scores, k)
                n = len(T.flag_words(scored, k))
                wtr.writerow([k, f"{t:.2f}", n, f"{n / len(scored) * 100:.1f}"])
        print(f"\nWrote results to {RESULTS}/")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--save", action="store_true", help="also write CSVs to results/")
    main(**vars(ap.parse_args()))
