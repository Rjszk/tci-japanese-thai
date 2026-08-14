"""
tci.py — Core implementation of the Translation Cost Index (TCI).

TCI(w) = D(w) x log10(F(w))

  D(w) : number of Daijirin sense divisions for word w (semantic dimensionality)
  F(w) : BCCWJ (Short Unit Word List v1.1) frequency of word w

Reference:
  R. Suzuki, A. Uraki, Y. Takahashi, Y. Miyabe, and S. Moriya,
  "Quantitative Identification of Translation-Consideration Words in Japanese
   I-Adjectives via Semantic Dimensionality: Proposal of the Translation Cost
   Index (TCI)," iCAST-ES, 2026.
"""

from __future__ import annotations

import csv
import math
import statistics
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent.parent / "data"


# --------------------------------------------------------------------------
# Core metric
# --------------------------------------------------------------------------
def tci(sense_count: int, frequency: int) -> float | None:
    """Return TCI = D x log10(F), or None when F == 0 (undefined).

    The log transform is applied because word-frequency distributions follow a
    Zipfian power law; without it, a handful of very high-frequency words would
    dominate the index.
    """
    if frequency <= 0:
        return None
    return sense_count * math.log10(frequency)


def threshold(scores: list[float], k: float) -> float:
    """Return mu + k*sigma for the given TCI scores.

    sigma is the POPULATION standard deviation (ddof=0). This matches the value
    reported in the paper (sigma = 11.78); using the sample standard deviation
    (11.81) shifts the mu+1.0sigma cutoff enough to move one borderline word.
    """
    return statistics.mean(scores) + k * statistics.pstdev(scores)


def flag_words(rows: list[dict], k: float = 0.5) -> list[dict]:
    """Return the rows whose TCI exceeds mu + k*sigma (translation-consideration words)."""
    scored = [r for r in rows if r["tci"] is not None]
    t = threshold([r["tci"] for r in scored], k)
    return [r for r in scored if r["tci"] > t]


def pearson_r(xs: list[float], ys: list[float]) -> float:
    mx, my = statistics.mean(xs), statistics.mean(ys)
    num = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    den = math.sqrt(sum((x - mx) ** 2 for x in xs) * sum((y - my) ** 2 for y in ys))
    return num / den


# --------------------------------------------------------------------------
# Data loading
# --------------------------------------------------------------------------
@dataclass
class Dataset:
    words: list[dict]
    senses: list[dict]

    @property
    def scored(self) -> list[dict]:
        """Words with a defined TCI (i.e. BCCWJ frequency > 0)."""
        return [w for w in self.words if w["tci"] is not None]


def load(data_dir: Path | str = DATA_DIR) -> Dataset:
    data_dir = Path(data_dir)

    words = []
    with open(data_dir / "tci_word_level.csv", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            d = int(r["sense_count_D"])
            fq = int(r["bccwj_freq_F"])
            words.append(
                {
                    "word_jp": r["word_jp"],
                    "romanization": r["romanization"],
                    "sense_count_D": d,
                    "bccwj_freq_F": fq,
                    "tci": tci(d, fq),
                    # Category of the word's FIRST Daijirin sense. This is the
                    # 12-category taxonomy used for Table II in the paper.
                    "category_ja": r["category_ja"],
                    "category_en": r["category_en"],
                }
            )

    with open(data_dir / "tci_sense_level.csv", encoding="utf-8") as f:
        senses = list(csv.DictReader(f))

    return Dataset(words=words, senses=senses)


def collisions(senses: list[dict], min_adjectives: int = 2) -> list[tuple[str, list[str]]]:
    """Thai expressions that several distinct Japanese adjectives map onto.

    A 'translation collision' is counted at the WORD level: a Thai expression
    counts once no matter how many senses of the same adjective route to it.
    """
    buckets: dict[str, set[str]] = defaultdict(set)
    for s in senses:
        thai = (s["thai_translation"] or "").strip()
        if thai:
            buckets[thai].add(s["romanization"])
    out = [(t, sorted(a)) for t, a in buckets.items() if len(a) >= min_adjectives]
    return sorted(out, key=lambda x: (-len(x[1]), x[0]))
