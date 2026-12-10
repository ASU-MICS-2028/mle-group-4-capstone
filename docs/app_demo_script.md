# Demo script: slide 5 (about 3 minutes)

**Presenter:** D drives the app · **Supports:** B explains how it is built · **Fallback:** screenshots in the slide

## Before the session

- [ ] The app runs on the presenting laptop from the README instructions; open http://localhost:8501 before you start.
- [ ] It shows the real model predictions (no yellow "Demo mode" or blue "Baseline" banner; sidebar says *predictions v2*).
      Synthetic numbers must never be presented.
- [ ] Model menu on **LightGBM** (best calibrated on validation). Rehearse the two days below.
- [ ] If the alert budget changes (PR #8 proposes 10/day instead of 20) or C releases test-period predictions,
      re-check the numbers in the table below: they were read from the app on predictions v2, LightGBM, budget 20.
- [ ] Zoom the browser to 110–125 % so the room can read it; close other tabs; "Show what actually happened" is **off**.
- [ ] Screenshots of both days are in the slide in case the laptop or projector fails.

| Demo day | District · date | What the app shows (validation 2022, LightGBM) |
|---|---|---|
| **Typical** | Kaneshie · Sun 18 Dec 2022 | Typical, 0 crew alerts; in hindsight 0 of 43 sites had an outage |
| **High** | Mampong · Mon 14 Feb 2022 | High, 17 of 20 citywide alerts; in hindsight 7 of 35 sites had an outage (2.5× the usual rate), 2 of the 17 alerted sites |

Honest headline, if asked how good it is: across 2022, **about 1 in 4 alerted sites (23 %) had an outage, versus 8 % of
all sites**, so the list is roughly 3× better than picking sites at random, but most alerts are still false alarms.

## Script

| Time | Do | Say |
|---|---|---|
| 0:00 | App open, Typical day | "This is the tool a planner at ECG would open at 6 in the morning. The question it answers: *where should today's crews go?*" |
| 0:20 | Point at the four boxes | "For this district, today is a *Typical* day: no crew alerts here. The model's 20 daily alerts are where a crew can realistically go, so the app also says when **not** to send people." |
| 0:45 | Switch to the High day | "Now a *High* day in Mampong. Risk is well above the 30-day average, and 17 of the 20 citywide alerts are in this district." |
| 1:05 | Read "What this means" | "Every number is turned into one plain paragraph, including which sites to visit first." |
| 1:25 | Trend chart, then bar chart | "Is today unusual? The trend shows the model's risk with the outages that actually happened before today. The bars compare all districts." |
| 1:50 | Site table | "This is the work list: sites by risk, with the alert tick." |
| 2:05 | Turn on **Show what actually happened** | "Because this is a past day, we can check: 7 of 35 sites had a 60-minute outage, two and a half times the usual rate. But only 2 of them were on our alert list: the model finds the risky *area* better than the exact *site*. A planner would not have this switch." |
| 2:25 | Scroll to Limitations | "We put the limits on the page itself: trained on 2019–21 data, uneven sensor coverage (some districts have 1–3 sensors, which we fade out), uneven accuracy across districts (see our fairness review), and decision support only." |
| 2:45 | B | "Under the hood: it reads the model's predictions file, never raw data, and the whole page is reproducible from the repo with one command." |

## Likely questions

- *Why 20 alerts?* It is the crew budget from our cost matrix (`params.yaml → decision.alert_budget_per_day`).
- *Are the percentages real probabilities?* Only if the model is calibrated; our calibration results are in the report.
  Risk levels are rank-based, so they do not depend on calibration.
- *What about districts with few sensors?* Districts with fewer than 5 reporting sites (e.g. Asesewa, Swedru, Suhum) are faded
  in the district chart and get a warning; their average is mostly noise.
- *Why is a crew-alert site marked Typical?* Alerts are today's top 20 in Accra; Priority compares with all past days. On a quiet
  day the riskiest sites can still be ordinary.
- *Does it ever miss?* Yes, e.g. Kaneshie on 3 Dec 2022: 0 alerts, but 8 of 41 sites had an outage.
