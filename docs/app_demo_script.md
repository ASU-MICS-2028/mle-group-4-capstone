# Demo script: slide 5 (about 3 minutes)

**Presenter:** D drives the app · **Supports:** B explains how it is built · **Fallback:** screenshots in the slide

## Before the session

- [ ] The app runs on the presenting laptop from the README instructions; open http://localhost:8501 before you start.
- [ ] It shows the **final** model's predictions (no yellow "Demo mode" banner). Synthetic numbers must never be presented.
- [ ] Pick and rehearse two dates from the **test** period: one **High** day and one **Typical** day.
      Write them here: High day `____` (district `____`) · Typical day `____` (district `____`).
- [ ] Zoom the browser to 110–125 % so the room can read it; close other tabs; "Show what actually happened" is **off**.
- [ ] Screenshots of both days are in the slide in case the laptop or projector fails.

## Script

| Time | Do | Say |
|---|---|---|
| 0:00 | App open, Typical day | "This is the tool a planner at ECG would open at 6 in the morning. The question it answers: *where should today's crews go?*" |
| 0:20 | Point at the four boxes | "For this district, today is a *Typical* day: no crew alerts here. The model's 20 daily alerts are where a crew can realistically go, so the app also says when **not** to send people." |
| 0:45 | Switch to the High day | "Now a *High* day. Risk is well above the 30-day average, and `__` of the 20 citywide alerts are in this district." |
| 1:05 | Read "What this means" | "Every number is turned into one plain paragraph, including which sites to visit first." |
| 1:25 | Trend chart, then bar chart | "Is today unusual? The trend shows the model's risk with the outages that actually happened before today. The bars compare all districts." |
| 1:50 | Site table | "This is the work list: sites by risk, with the alert tick." |
| 2:05 | Turn on **Show what actually happened** | "Because this is a past day, we can check: `__` of these sites really had a 60-minute outage. A planner would not have this switch." |
| 2:25 | Scroll to Limitations | "We put the limits on the page itself: 2019–20 data, sensor coverage, uneven accuracy across districts (see our fairness review), and decision support only." |
| 2:45 | B | "Under the hood: it reads the model's predictions file, never raw data, and the whole page is reproducible from the repo with one command." |

## Likely questions

- *Why 20 alerts?* It is the crew budget from our cost matrix (`params.yaml → decision.alert_budget_per_day`).
- *Are the percentages real probabilities?* Only if the model is calibrated; our calibration results are in the report.
  Risk levels are rank-based, so they do not depend on calibration.
- *What about districts with few sensors?* The app warns when fewer than 5 sites report (e.g. Kwabenya).
