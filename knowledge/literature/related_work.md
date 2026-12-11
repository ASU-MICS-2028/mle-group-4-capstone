# Related work (LO7)

**Owner:** A · **Reviewer:** C · Due Mon 21:00 (table), Tue 18:00 (report section)

Rule: every paper is tied to a **design choice we actually made**.

| # | Paper (full citation) | Topic | Method | What we borrow → where in our project |
|---|---|---|---|---|
| 1 | Klugman, N., Adkins, J., Paszkiewicz, E., Hickman, M. G., Podolsky, M., Taneja, J., & Dutta, P. (2021). Watching the grid: Utility-independent measurements of electricity reliability in Accra, Ghana. *IPSN '21*, ACM, pp. 341-356. https://doi.org/10.1145/3412382.3458276 ✅ read (full text) | Customer-level outage measurement in Accra (our data source) | Distributed plug-in sensors; outages detected when several sensors at a site lose power together; spatio-temporal clustering of outages | **Site as the prediction unit** (a site ≈ homes under one transformer; outage = all ≥ 2 devices off) → D-006, QC-10; sites placed near planned new transformers → Limitations |
| 1b | Abeberese, A. B., Ackah, C. G., & Asuming, P. O. (2021). Productivity losses and firm responses to electricity shortages: Evidence from Ghana. *The World Bank Economic Review*, 35(1), 1-18. https://doi.org/10.1093/wber/lhz027 ✅ verified 2026-12-11 (published citation; figures from the authors' 2017 IGC working paper, published abstract confirms the effect) | Cost of outages to Ghanaian firms | 885 small and medium manufacturers in Accra, Tema, Kumasi and Sekondi-Takoradi; variation from the 2012-2015 rationing programme | ~10 outage days/month → zero would raise labour and total factor productivity ~10 %; generators unable to insulate firms → **cost matrix: why a missed outage costs more than a wasted visit** (report §3.5) |
| 1c | Amoah, A., Ferrini, S., & Schaafsma, M. (2019). Electricity outages in Ghana: Are contingent valuation estimates valid? *Energy Policy*, 135, 110996. https://doi.org/10.1016/j.enpol.2019.110996 ✅ verified 2026-12-11 (abstract) | Household value of reliable electricity, Ghana | Contingent valuation survey, with tests for hypothetical bias, WTP-WTA disparity and income effects | WTP GHS 67 ($17)/month = 7 % of income; authors find the estimates robust despite the method being *"under wide scrutiny"* → **cost matrix** (report §3.5); keep the caveat in the report |
| 1d | Crispolti, V. (2026). *Ghana's energy sector: From fiscal vulnerability to a platform for sustained growth* (IMF Selected Issues Paper No. SIP/2026/086). International Monetary Fund. https://doi.org/10.5089/9798229056366.018 ✅ verified 2026-12-11 (footnote 5), citing World Bank (2024), PAD4401, ¶16 | Value of reliable power in Ghana | Policy review | WTP US$0.15/kWh vs US$0.10/kWh production cost (World Bank appraisal) → **cost matrix** (report §3.5). Grey literature: support only, not a methods choice |
| 2 | _to find_ | GRU / LSTM for time series | | GRU baseline design (C) |
| 3 | _to find_ | Tree models on tabular data | | Why LightGBM is a strong baseline (C) |
| 4 | Gebru et al., "Datasheets for Datasets", *Communications of the ACM*, 2021 | Dataset documentation | | `docs/datasheet.md` structure (B) |
| 5 | Mitchell et al., "Model Cards for Model Reporting", *FAT\* 2019* | Model documentation | | `docs/model_card.md` structure (D) |

Verify every citation from the original source before it goes in the report. ✅ = checked against the original source (full text or abstract, as noted).

**Grey literature used for context (not counted as related work):** nLine blog posts *Estimating SAIDI* (Bariya, Hickman & Flaspohler, 2023) and *Lessons from the Ghana Power Compact* (Wall, 2024); MCC (2024) learning note on the line bifurcation evaluation (https://nline.io/docs/mcc_learning24.pdf): GridWatch data to *"prioritize investments … by targeting the areas with highest needs"* → decision framing (report §3.1).

**Still to find:** rows 2-3 (GRU/LSTM and tree models; C's choices). The brief needs 3-5 methodological choices backed by literature: rows 1, 4, 5 cover the label unit and documentation; rows 1b-1d support the cost matrix.
