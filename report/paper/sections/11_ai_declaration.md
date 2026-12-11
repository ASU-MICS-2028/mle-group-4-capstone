# AI-Use Declaration {-}

We used two generative-AI tools. Claude Code (Anthropic) helped write and test the code for the data
pipeline, models, evaluation, fairness analysis and app; drafted documentation and slides; drafted parts of
this paper from members' own drafts and result tables (Sections IV to VII, the Abstract and the Conclusion);
and helped check references against publisher and registry records. ChatGPT (OpenAI) supported the neural
experiments with planning, notebook drafting and debugging.

Every AI-drafted text was checked against the result tables and revised before inclusion, and every number
in the paper comes from code the team ran. All design decisions, analysis and writing were reviewed and owned
by the team. Each member recorded every use and what they checked or changed.

Code ran on our own machines. The tools saw code, data schemas, aggregate outputs and a few rows of
site-level prediction files (site number, district, date, label and score). Respondent identifiers and
coordinates are removed at ingestion, so no personal data reached the tools, except a few raw rows shown once
on 7 December 2026 while inspecting the file format.
