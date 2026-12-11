# How we work

## Daily rhythm

- **09:00 stand-up (15 min):** what I finished, what I do today, what blocks me.
- **20:00 checkpoint (20 min):** were today's handoffs delivered? Update [PROGRESS.md](PROGRESS.md). Decide cuts if behind
  (cut order: foundation model → 1D-CNN → GRU extras; never cut fairness, the app or the reproducible repo).

## Git

- Never commit to `main` directly. Branch per task: `a/cost-matrix`, `b/ingest`, `c/lgbm`, `d/fairness-plan`.
- One pull request per task, reviewed by your **review partner**: A ↔ C, B ↔ D.
- Before opening a PR: `python -m pytest` passes; notebooks re-run top to bottom; no outputs larger than 1 MB.
- Commit messages: imperative, what and why (`Add outage event detection with offline-gap rule`).

## Code

- Reusable logic goes in `src/outage/`; notebooks only call it and show results.
- Every team decision lives in `params.yaml`, never hard-coded. If you change one, add an entry to
  [`knowledge/decisions/`](knowledge/decisions/).
- Stages talk through **files with fixed columns** (see `src/outage/schemas.py`). Changing a schema = bump
  `artifacts.features_version` and tell the team.
- Model inputs start with `f_`. Anything else in the feature table is an ID, group or target column.
- Fix seeds with `outage.utils.seed.set_seed(params["seed"])`.

## Data rules (licence CC BY-NC 4.0 + privacy)

- **Never commit** raw data, Parquet files, model files, `.env` or API keys (`.gitignore` covers them; check `git status`).
- Never upload GridWatch data or any personal data to an AI tool.
- Share data only through the team's Drive folder, not public links.

## AI use

Record every use of an AI tool (date, who, tool, purpose, what you checked) in the team's AI-use log, which is
kept outside the repository; it feeds the AI-use declaration in each deliverable. You must be able to explain and reproduce your work without AI at the defence.

## Knowledge and learnings

- Learned a fact about the domain, data or a method? → [`knowledge/`](knowledge/)
- Hit a problem, mistake or surprise, or found something that worked well? → [`learnings/log.md`](learnings/log.md)
