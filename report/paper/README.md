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

## Sections, owners and page budget

| File | Section | Owner | Source draft | Pages |
|---|---|---|---|---|
| `01_introduction.md` | I. Introduction | A | converted ✅ (TODO: test result in contribution 4) | 1 |
| `02_related_work.md` | II. Related Work | A | converted ✅ | 0.5 |
| `03_problem_formulation.md` | III. Problem Formulation and Cost Matrix | A | converted ✅ (TABLE I, eqs. 1-2) | 1 |
| `04_data_pipeline.md` | IV. Data and Pipeline | B | converted ✅ (TABLES II-III; from `B_data_pipeline_technical_report.md`) | 1.5 |
| `05_methods.md` | V. Methods (two derivations) | C, with A | `report/draft/C_methods_results.md`, `A_logreg_derivation.md` | 2 |
| `06_results.md` | VI. Results and Diagnostics | C | `C_methods_results.md`, `report/tables/models/` | 2 |
| `07_discussion_ethics.md` | VII. Discussion and Ethical and Fairness Review | A + D | `docs/model_card.md`, `docs/datasheet.md` | 1.5 |
| `08_limitations.md` | VIII. Limitations | A | converted ✅ (TODO: C's test result) | 1 |
| `09_conclusion.md` | IX. Conclusion | A | drafted ✅ | 0.25 |
| `metadata.yaml` (abstract) | Abstract | A | drafted ✅ (249 words; IEEE limit 150-250) | — |
| `10_reproducibility.md` | X. Reproducibility Statement | A | converted ✅ (B's clean-machine test added, 11 Dec) | 0.5 |
| `10b_appendix_logreg.md` | Appendix A: derivation of logistic regression | A (C checks) | converted ✅ (eqs. 3-7) | appendix |
| `11_ai_declaration.md` | AI-Use Declaration (unnumbered) | D | `docs/ai_use_log.md` (final text) | 0.25 |
| `12_references.md` | References (unnumbered, generated) | — | `references.bib` | — |

**Tables:** two-column IEEE layout cannot use pandoc's default (long) tables; write tables as a raw LaTeX `table` block (see TABLE I in `03_problem_formulation.md`), caption above. **Equations:** use `\begin{equation} … \label{eq:name} \end{equation}` so they are numbered.

**Converting a draft:** replace "(Author, Year)" with `[@key]`; refer to sections as "Section III"; drop
repo-only notes (owners, TODO lists, file paths) unless they help a reader reproduce the work; keep every
number traceable to `report/tables/` or `evidence/`. Add any new reference to `references.bib` only after
checking it against the original source.
