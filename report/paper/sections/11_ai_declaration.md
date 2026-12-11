# AI-Use Declaration {-}

We used two generative-AI tools. Claude Code (Anthropic) helped write and test the code for the data
pipeline, models, evaluation, fairness analysis and app; drafted documentation and slides; drafted parts of
this paper from members' own drafts and result tables (Sections IV to VII, the Abstract and the Conclusion);
and helped check references against publisher and registry records. ChatGPT (OpenAI) supported the neural
experiments with planning, notebook drafting, debugging and interpretation.

Every AI-drafted text was checked against the result tables and revised before inclusion, and every number
in the paper comes from code the team ran. All design decisions, analysis and writing were reviewed and owned
by the team. Each use is listed, with what the member
checked or changed, in the AI-use log in our repository.

Code ran on our own machines. The tools saw code, data schemas, aggregate outputs and a few rows of
site-level prediction files (site number, district, date, label and score). Respondent identifiers and
coordinates are removed at ingestion, so no personal data reached the tools, with one exception: on 7 December
2026, while inspecting the raw file format, a few raw GridWatch rows, including one with a respondent
identifier and coordinates, were shown to Claude Code, as recorded in the log. The neural experiments' report
states that no private or personal data were uploaded to ChatGPT.
