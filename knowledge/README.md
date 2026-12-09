# `knowledge/`: what the team knows

The shared memory of the project: facts, methods and decisions anyone can read before the defence.
Every member must be able to explain the whole system, and this folder is where to learn the parts you didn't build.

| Folder / file | What goes in it | Main contributor |
|---|---|---|
| [domain/](domain/) | Ghana's power sector, outages in Accra, how utility crews plan | A |
| [dataset/](dataset/) | What GridWatch measures, raw layout, quirks found while working with it | B |
| [methods/](methods/) | How and why we do things: outage events, leakage, temporal validation, metrics | B, C |
| [literature/](literature/) | Related-work table: paper → method → what we borrow | A |
| [decisions/](decisions/) | Decision log: every team decision with options, choice and reason | all |
| [glossary.md](glossary.md) | Terms used in code, report and slides | all |

## Rules

- **Knowledge vs learnings:** knowledge = *what is true / how something works*;
  [`learnings/`](../learnings/) = *what happened to us and what we'd do differently*.
- Mark anything not yet verified with **(to verify)** and add the source once checked.
- Cite sources (paper, official site, dataset docs). No unsourced claims in the report.
- Short notes beat long essays. Link instead of copying.
