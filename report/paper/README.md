# `report/paper/`: the technical report (IEEE conference format)

**Owner:** A (assembly) · **Section owners:** see the table below · **Output:** `paper.pdf` (committed)

## Build

```bash
brew install pandoc tectonic poppler     # once (macOS); Linux: pandoc + tectonic from their releases
bash report/paper/build.sh               # -> report/paper/paper.pdf, prints the page count
```

Each section is a Markdown file in `sections/`, built in file-name order. Citations use `[@key]` with keys from
`references.bib`. Pandoc numbers them `[1]`, `[2]`, … in order of first citation (IEEE CSL), and builds the
reference list. Figures: `![Caption.](models/name.png){width=100%}` (looked up in `report/figures/`).

## IEEE style used (and where it was confirmed)

| Item | Rule | Source |
|---|---|---|
| Class and layout | `IEEEtran` (v1.8b), **conference** mode, US letter, 10 pt, two columns, Times | IEEEtran documentation: conference mode; "10pt is used by the vast majority of papers"; IEEE "primarily uses US letter" |
| Front matter | Title, author block, **Abstract** (one paragraph, **150-250 words**, no numbered citations, equations or footnotes), then **Index Terms** | IEEE Editorial Style Manual |
| Headings | First level: Roman numerals, small caps (I. INTRODUCTION). Second: A., B. (italic). Third: 1), 2) run-in. References and Acknowledgment are **not numbered** | IEEE Editorial Style Manual |
| Citations | Numbered in square brackets, on the line, inside punctuation: "… outages [3]." One source per number. Up to six authors listed, then "et al." | IEEE Reference Style Guide |
| References | IEEE format (CSL "IEEE Reference Guide version 11.29.2023"); DOI where available; online sources with "Accessed:" date and URL | IEEE Reference Style Guide; `ieee.csl` |
| Figures / tables | "Fig. 1." caption below the figure; "TABLE I" label above the table | IEEE Editorial Style Manual |
| Equations | Numbered consecutively, number at the right; cite as "(1)" | IEEE Editorial Style Manual |
| AI disclosure | IEEE puts AI-use disclosure in the **Acknowledgment**. The course brief (§9) also requires an AI-use declaration at the end, so we have both | IEEE Editorial Style Manual; course brief §9 |

**Length:** the brief asks for **~8-12 pages**. In IEEE two-column format that is a lot of text, so aim for the
lower end and move long derivations and extra tables to the Appendix.

## Sections

| File | Section | Status |
|---|---|---|
| `01_introduction.md` | I. Introduction | final |
| `02_related_work.md` | II. Related Work | final |
| `03_problem_formulation.md` | III. Problem Formulation and Cost Matrix (TABLE I) | final |
| `04_data_pipeline.md` | IV. Data and Pipeline (TABLES II-III) | final |
| `05_methods.md` | V. Methods (TABLE IV) | final |
| `06_results.md` | VI. Results and Diagnostics (TABLE V, Fig. 1) | final |
| `07_discussion_ethics.md` | VII. Discussion and Ethical and Fairness Review (TABLE VI) | final |
| `08_limitations.md` | VIII. Limitations | final |
| `09_conclusion.md` | IX. Conclusion | final |
| `metadata.yaml` (abstract) | Abstract (249 words; IEEE limit 150-250) | final |
| `10_reproducibility.md` | X. Reproducibility Statement | final |
| `11_ai_declaration.md` | AI-Use Declaration (unnumbered) | final |
| `12_references.md` | References (unnumbered, generated) | — |
| `13_appendix_logreg.md` | Appendix A: derivation of logistic regression | final |
| `14_appendix_tree.md` | Appendix B: decision trees and the Gini criterion (TABLE VII) | final |

Order follows the brief: ... Reproducibility, AI-use declaration, References, Appendix. Files are joined in
name order, so the appendices come after the references.

**Tables:** two-column IEEE layout cannot use pandoc's default (long) tables; write tables as a raw LaTeX `table` block (see TABLE I in `03_problem_formulation.md`), caption above. **Equations:** use `\begin{equation} … \label{eq:name} \end{equation}` so they are numbered.

**Converting a draft:** replace "(Author, Year)" with `[@key]`; refer to sections as "Section III"; drop
repo-only notes (owners, TODO lists, file paths) unless they help a reader reproduce the work; keep every
number traceable to `report/tables/` or `evidence/`. Add any new reference to `references.bib` only after
checking it against the original source.
