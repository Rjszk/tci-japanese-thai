# TCI: Translation Cost Index for Japanese I-Adjectives (Japanese–Thai)

Dataset and reference implementation for the **Translation Cost Index (TCI)**, a
lightweight metric that flags Japanese i-adjectives warranting special care in
Thai translation.

```
TCI(w) = D(w) × log₁₀ F(w)
```

- **D(w)** — number of sense divisions for word *w* in Sanseido's *Super Daijirin*
  (semantic dimensionality)
- **F(w)** — frequency of *w* in the BCCWJ Short Unit Word List v1.1

Both inputs are corpus- and dictionary-derived, so TCI scales to large
vocabularies without manual annotation.

---

## What's here

| Path | Contents |
|---|---|
| `data/tci_word_level.csv` | 200 Japanese i-adjectives: sense count D, BCCWJ frequency F, TCI, semantic category |
| `data/tci_sense_level.csv` | 751 sense entries with their Japanese–Thai translation mappings |
| `data/thai_translation_collisions.csv` | Thai expressions that two or more distinct Japanese adjectives map onto |
| `src/tci.py` | Core metric, threshold logic, collision detection |
| `src/reproduce_paper.py` | Regenerates every table and statistic reported in the paper |
| `results/` | Output of `reproduce_paper.py --save` |

## Quick start

Python 3.10+ standard library only — no installation required.

```bash
git clone https://github.com/<OWNER>/tci-japanese-thai.git
cd tci-japanese-thai
python src/reproduce_paper.py --save
```

Using the metric on your own data:

```python
from src.tci import tci, load, flag_words, collisions

tci(15, 40495)          # -> 69.11   (takai / 高い)

ds = load()
flagged = flag_words(ds.scored, k=0.5)   # translation-consideration words
print(len(flagged))                       # -> 45
```

## Dataset construction

**Semantic dimensionality (D).** Sense divisions ①②③… assigned to each headword
in *Super Daijirin* (digital edition, Apple Dictionary, macOS 26.5.2) were counted
as semantic dimensions. **The verbatim sense definitions and example sentences
from Daijirin are not redistributed here**, as they are copyrighted by Sanseido.
Only the derived sense *counts* and *sense numbers* are published; readers with
access to Daijirin can align the sense numbers with the source entries.

**Frequency (F).** BCCWJ (Balanced Corpus of Contemporary Written Japanese) Short
Unit Word List, Version 1.1, published by NINJAL.

**Japanese–Thai mappings.** Each of the 751 sense entries was passed, together
with its Daijirin definition text as prompt context, to three large language
models (ChatGPT, Gemini, Claude). The first author then selected the
best-fitting Thai equivalent from the resulting candidates.

> ⚠️ **These mappings are a pilot resource, not a validated lexicon.** They were
> produced by automated generation with single-annotator adjudication. They have
> not been verified by native Thai speakers, and no inter-annotator agreement
> (e.g. Fleiss' κ) has been computed. Treat them accordingly.

## Notes on reproduction

- **σ is the population standard deviation** (`ddof=0`, σ = 11.78). Using the
  sample standard deviation (11.81) moves one borderline word at the μ+1.0σ cutoff.
- **The correlation reported in the paper is between D and log₁₀F** (r = 0.497,
  R² = 0.247), not between D and raw F (r = 0.146). Since TCI multiplies D by
  log₁₀F, the log scale is the one on which redundancy matters.
- **One word is excluded from TCI**: 生っ白い (*namacchiroi*) has zero BCCWJ
  frequency, leaving n = 199 scored words out of 200.
- **A translation collision is counted at the word level**: a Thai expression
  counts once regardless of how many senses of the same adjective route to it.
  Counted at the sense level instead, the figure is 144.
- **Semantic category** is taken from the word's *first* Daijirin sense
  (`category_ja` / `category_en`, 12 categories). The `representative_category_ja`
  column preserves the coarser 9-category labelling from the source spreadsheet.

## Citation

If you use this dataset or code, please cite the paper and the archived release:

```bibtex
@inproceedings{suzuki2026tci,
  author    = {Suzuki, Ryoji and Uraki, Asako and Takahashi, Yusuke
               and Miyabe, Yusuke and Moriya, Shigehiro},
  title     = {Quantitative Identification of Translation-Consideration Words
               in Japanese I-Adjectives via Semantic Dimensionality:
               Proposal of the Translation Cost Index (TCI)},
  booktitle = {Proc. iCAST-ES},
  year      = {2026}
}
```

See `CITATION.cff` for the archived-dataset citation, including its Zenodo DOI.

## License

- **Code** (`src/`) — [MIT](LICENSE)
- **Data** (`data/`, `results/`) — [CC BY 4.0](LICENSE-DATA)

Derived sense counts, frequency values, and TCI scores are facts and derived
measurements; the underlying Daijirin definition text remains © Sanseido and is
not included in this repository. BCCWJ frequency data is © NINJAL and is used
here in derived form under the terms of its published word list.

## Contact

Ryoji Suzuki — Faculty of Data Science, Musashino University (MIDS)
ORCID: [0009-0001-1130-2122](https://orcid.org/0009-0001-1130-2122)
