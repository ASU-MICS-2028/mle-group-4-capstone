# Outage Risk app: a one-page guide for utility planners

**What it is for.** Each morning, the app helps you decide **where to send inspection or repair crews in the next
24 hours**. It ranks districts and sensor sites (GridWatch sites in Greater Accra and nearby towns) by how likely they are to have a power outage of
**60 minutes or more** between 06:00 today and 06:00 tomorrow.

**What it is not.** It does not predict exactly when or where the power will go off, and it does not replace
feeder data, crew knowledge or customer reports. It must not be used to decide who receives power.

## How to use it (2 minutes)

1. **Pick a district and a date** in the left panel. The forecast is the one made at 06:00 that day.
2. **Read the four boxes at the top:**
   - **District risk level:** *High* (top 10 % of days), *Elevated* (next 20 %) or *Normal*, compared with all past days.
   - **Average site risk:** the average score of the district's sensor sites, and whether it is up or down on the last 30 days.
     With a trained model this is roughly the chance of an outage; with the simple baseline it is only a ranking score.
   - **Crew alerts in district:** each day the app flags the **10 riskiest of all monitored sites**, the number a crew can
     realistically visit. This box says how many of those 10 are in your district.
   - **Sites reporting:** how many sensor sites sent data. Few sites means a less reliable number.
3. **Read "What this means"**: one paragraph that says where the district ranks today and which sites to visit first.
4. **Check the charts**: the trend shows whether today is unusual for this district (with the outages that actually
   happened on past days); the bar chart compares all districts today.
5. **Use the site table** to plan the route: sites are listed from highest to lowest risk, with a tick for crew alerts.

## How to read the risk levels

| Level | Meaning | Suggested action |
|---|---|---|
| **High** | One of the riskiest 10 % of days seen for any district | Send crews to the alerted sites first; pre-position spare equipment |
| **Elevated** | Riskier than usual (top 30 %) | Check alerted sites if crews are free |
| **Normal** | A normal day | No special action; crews are better used where alerts are |

## Things to keep in mind

- **It will be wrong sometimes.** Outages happen on *Normal* days, and many *High* days pass without one.
- **It learned from 2019–2021 data** from about 440 GridWatch sensor sites in 21 districts. The grid may have changed since.
- **Districts with very few sensors** (1–4 sites) are faded in the district chart: their average can swing on one sensor.
- **About 3 in 10 alerted sites have an outage** (2022 check), versus 8 % of all sites. The list is a big improvement on
  guessing, but most alerts will still be false alarms.
- **A silent sensor gets no forecast.** If many sites stop reporting, that can itself be a sign of trouble.
- **Accuracy may differ between districts.** The project's fairness review reports this per district; read it before
  relying on the app for one area.
- **"Show what actually happened"** reveals the real outcome for past dates. Use it to judge how well the app did,
  never as if it were known at 06:00.

*Data: nLine GridWatch (CC BY-NC 4.0). The app shows no personal data or raw readings.*
