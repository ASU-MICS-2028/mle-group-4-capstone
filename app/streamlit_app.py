"""Streamlit app: a utility planner picks a district and a date and sees
outage risk for the next 24 hours, what it means, and the model's limitations.

Run from the repository root:
    streamlit run app/streamlit_app.py

Data: the newest predictions_vN.parquet in the models folder (params.yaml `paths.models`,
or the OUTAGE_PREDICTIONS env var for one specific file). Without it, the app runs on
clearly labelled synthetic demo data with the same columns.
"""
from __future__ import annotations

import sys
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent))
import predictions as P  # noqa: E402

# --------------------------------------------------------------------------- look & feel
BAND_COLORS = {"High": "#B42318", "Elevated": "#B54708", "Normal": "#475467"}
ACCENT, MUTED = "#0E7490", "#D0D5DD"
_ST_VERSION = tuple(int(x) for x in st.__version__.split(".")[:2])
FULL_WIDTH = {"width": "stretch"} if _ST_VERSION >= (1, 46) else {"use_container_width": True}

st.set_page_config(page_title="GridWatch Outage Risk", page_icon="⚡", layout="wide")
st.markdown(
    """
    <style>
      .block-container {padding-top: 2rem; padding-bottom: 3rem; max-width: 1280px;}
      .badge {display:inline-block; padding:.2rem .75rem; border-radius:999px; color:#fff;
              font-weight:600; font-size:1.5rem; line-height:1.6;}
      .kpi-label {font-size:.875rem; color:#475467; margin-bottom:.25rem;}
      .kpi-note {font-size:.8rem; color:#667085; margin-top:.35rem;}
      .subtitle {color:#475467; font-size:1.05rem; margin-top:-.75rem;}
    </style>
    """,
    unsafe_allow_html=True,
)


def badge(band: str) -> str:
    if band == "Normal":  # nothing to act on: deliberately quiet
        return ('<span class="badge" style="background:#F2F4F7;color:#475467;'
                'border:1px solid #D0D5DD">Normal</span>')
    return f'<span class="badge" style="background:{BAND_COLORS[band]}">{band}</span>'


def kpi_html(label: str, body: str, note: str = "") -> None:
    st.markdown(
        f'<div class="kpi-label">{label}</div>{body}'
        + (f'<div class="kpi-note">{note}</div>' if note else ""),
        unsafe_allow_html=True,
    )


def fit(chart: alt.TopLevelMixin) -> alt.TopLevelMixin:
    """Size to the container *including* axes and labels (otherwise Vega clips them)."""
    return chart.properties(autosize=alt.AutoSizeParams(type="fit-x", contains="padding"))


def fmt_score(x: float, as_prob: bool) -> str:
    return f"{x:.0%}" if as_prob else f"{x:.3g}"


# --------------------------------------------------------------------------- data
@st.cache_data(show_spinner="Loading predictions…")
def get_data():
    params, models_dir = P.load_settings()
    df, source, warnings = P.load(params, models_dir)
    budget = int(params.get("decision", {}).get("alert_budget_per_day", 10))
    df = P.add_alerts(df, budget)
    df["band"] = P.site_band(df)
    return params, df, P.district_day(df), source, warnings, budget


@st.cache_data(show_spinner=False)
def get_quality(model: str):
    """How well the crew list worked for this model, overall and per district (evaluation period)."""
    return P.performance(preds, model, BUDGET), P.district_reliability(preds, model)


params, preds, dd, source, load_warnings, BUDGET = get_data()
label_cfg = params.get("label", P.DEFAULT_PARAMS["label"])
X_MIN = int(label_cfg.get("min_outage_minutes", 60))
HORIZON = int(label_cfg.get("horizon_hours", 24))
CUTOFF_HOUR = int(label_cfg.get("cutoff_hour", 6))
_first = int(str(label_cfg.get("first_label_date", "2019"))[:4])
_last = pd.Timestamp(params.get("splits", P.DEFAULT_PARAMS["splits"])["train_end"]).year - 1
TRAIN_YEARS = f"{_first}–{_last}" if _last > _first else str(_first)
_sites = preds.groupby("district")["site_id"].nunique().sort_values()
MIN_SITES = 5  # below this many reporting sites a district average is mostly noise
SPARSE = (", ".join(f"{d}: {n}" for d, n in _sites[_sites < MIN_SITES].items())
          or f"fewer than {MIN_SITES} sites")

# --------------------------------------------------------------------------- sidebar
with st.sidebar:
    st.header("Planner controls")
    site_counts = preds.groupby("district")["site_id"].nunique().sort_values(ascending=False)
    district = st.selectbox(
        "District", site_counts.index.tolist(),
        format_func=lambda d: f"{d}  ({site_counts[d]} sites)",
    )
    min_d, max_d = preds["date"].min().date(), preds["date"].max().date()
    day = st.date_input("Date", value=max_d, min_value=min_d, max_value=max_d,
                        help=f"Forecast made at {CUTOFF_HOUR:02d}:00 on this day for the next {HORIZON} h.")
    models = P.model_order(preds["model"].unique())
    model = st.selectbox("Model", models, format_func=P.model_label, disabled=len(models) == 1,
                         help="LightGBM is shown by default. Random forest and logistic regression scored within about "
                              "one point of it on the 2023 test, so the three are equally good choices. The "
                              "persistence rules are the simple 'recent outages' yardsticks.")
    hindsight = st.toggle(
        "Show what actually happened", value=False,
        help="Reveal the observed outcome for the selected day. A planner would not know this at 06:00.",
    )
    st.divider()
    st.caption(f"Dates available: {min_d:%d %b %Y} – {max_d:%d %b %Y}")
    with st.expander("About the data"):
        st.caption(f"**Source:** {source.label}")
        if source.meta.get("files"):
            st.caption("Files: " + ", ".join(f"`{f}`" for f in source.meta["files"]))
        if source.meta.get("git_commit"):
            st.caption(f"Model code commit: `{source.meta['git_commit']}`")
        if source.hidden_splits:
            st.caption(f"Not shown: {', '.join(source.hidden_splits)} period (the model learned from it, "
                       "so its scores there look better than real use).")

day = pd.Timestamp(day)
perf, rel = get_quality(model)
m_preds = preds[preds["model"] == model]
as_prob = P.scores_are_probabilities(m_preds)
m_dd = dd[dd["model"] == model]
today = m_dd[m_dd["date"] == day]
row = today[today["district"] == district]

# --------------------------------------------------------------------------- header
st.title("⚡ Outage risk · next 24 hours")
end = day + pd.Timedelta(hours=CUTOFF_HOUR + HORIZON)
st.markdown(
    f'<div class="subtitle"><b>{district}</b> · {day:%a %d %b %Y}, {CUTOFF_HOUR:02d}:00 → '
    f'{end:%a %H:%M} (Ghana time) · outages of {X_MIN}+ minutes</div>',
    unsafe_allow_html=True,
)
st.write("")
if source.is_demo:
    st.warning(
        "**Demo mode: synthetic data.** No model predictions file was found, so these numbers are "
        "generated for illustration only and say nothing about real outages.", icon="🧪",
    )
else:
    years = sorted({d.year for d in (preds["date"].min(), preds["date"].max())})
    period = "–".join(str(y) for y in years)
    shows_2022 = "val" in set(preds["split"])
    st.info(
        f"**Replay of {period}.** These are the model's forecasts for past days it was not trained on. "
        "They show how a planner would have used it; this is **not a live forecast** for today."
        + (" 2022 was used to choose the model's settings, so its 2022 results are slightly flattering; "
           "2023 is the fair test." if shows_2022 else ""),
        icon="⏪",
    )
if source.is_baseline:
    st.info(
        "**Baseline predictions only.** These are real GridWatch outcomes scored by a simple rule "
        "(*an outage recently means an outage soon*). No trained model is connected yet, so the "
        "scores rank sites but are not probabilities.", icon="📏",
    )
for w in load_warnings:
    st.error(w)

if row.empty:
    st.info(f"No sensors in **{district}** reported on {day:%d %b %Y}, so there is no forecast. "
            "Pick another date or district.", icon="📭")
    st.stop()

r = row.iloc[0]
hist = m_dd[(m_dd["district"] == district) & (m_dd["date"] < day) & (m_dd["date"] >= day - pd.Timedelta(days=30))]
baseline = hist["mean_score"].mean() if not hist.empty else float("nan")
total_sites = int(site_counts[district])
d_sites = m_preds[(m_preds["district"] == district) & (m_preds["date"] == day)].sort_values("citywide_rank")

# --------------------------------------------------------------------------- KPI row
c1, c2, c3, c4 = st.columns(4)
with c1, st.container(border=True):
    pct = float(r["percentile"])
    kpi_html("District risk level", badge(r["band"]),
             f"Riskier than {pct:.0%} of all district-days" if pct >= 0.5
             else f"In the lowest {max(1, round(pct * 100))}% of district-days")
with c2, st.container(border=True):
    delta = None
    if pd.notna(baseline):
        diff = r["mean_score"] - baseline
        delta = f"{diff * 100:+.1f} pts vs 30-day avg" if as_prob else f"{diff:+.3g} vs 30-day avg"
    st.metric("Average site risk" if as_prob else "Average risk score",
              fmt_score(r["mean_score"], as_prob), delta=delta, delta_color="inverse",
              help="Mean model score across the district's reporting sites.")
with c3, st.container(border=True):
    st.metric("Crew alerts in district", f"{int(r['alerts'])} of {BUDGET}",
              help=f"Each day the {BUDGET} highest-risk sites across all monitored sites are flagged "
                   "for crews (params.yaml: decision.alert_budget_per_day).")
with c4, st.container(border=True):
    st.metric("Sites reporting", f"{int(r['sites'])} of {total_sites}",
              help="Sites whose sensors sent data for this forecast. Silent sites get no forecast.")

# --------------------------------------------------------------------------- what this means
rank_today = today.sort_values("mean_score", ascending=False)["district"].tolist()
position = rank_today.index(district) + 1
band_text = {
    "High": "an unusually risky day: among the top 10 % of all district-days",
    "Elevated": "a riskier-than-usual day: in the top 30 % of district-days",
    "Normal": "a normal day for this district",
}[r["band"]]
lines = [
    f"**{district}** is ranked **#{position} of {len(rank_today)}** districts for "
    f"{day:%d %b}. The model sees {band_text}.",
]
if int(r["alerts"]) > 0:
    top = ", ".join(d_sites[d_sites["alert"]]["site_id"].head(5))
    lines.append(f"**{int(r['alerts'])}** of today's {BUDGET} crew alerts are here; start with **{top}**.")
else:
    lines.append(f"None of today's {BUDGET} crew alerts fall in {district}; crews are better used elsewhere.")
if as_prob:
    gap = perf.get("calibration_gap", float("nan"))
    trust = (f" Over the replay period, predicted chances matched how often outages really happened to within about "
             f"{gap * 100:.0f} percentage points, so the % can be read at face value."
             if pd.notna(gap) and gap <= 0.03 else " (if the model is well calibrated).")
    lines.append(f"On average, a reporting site here has about a **{r['mean_score']:.0%}** chance of "
                 f"a {X_MIN}+ minute outage before {end:%H:%M} tomorrow.{trust}")
note = P.district_note(rel, district, perf.get("recall", float("nan"))) if perf else None
if note and not source.is_demo:
    lines.append(f"🎯 {note}")
if r["sites"] < MIN_SITES:
    lines.append(f"⚠️ Only **{int(r['sites'])}** site(s) reporting: treat this district's number as very uncertain.")
if hindsight:
    hit = int(d_sites["y"].sum())
    lines.append(f"**In hindsight:** {hit} of {int(r['sites'])} sites had a {X_MIN}+ minute outage.")
st.info("  \n".join(lines), icon="💬")

# --------------------------------------------------------------------------- how good is it?
if perf and not source.is_demo:
    period = {"test": "2023, a year never used to build or choose the model",
              "val": "2022, the year used to choose the model's settings (slightly flattering)"}[perf["split"]]
    with st.container(border=True):
        st.markdown(f"#### How reliable is the crew list? ({P.model_label(model)})")
        q1, q2, q3 = st.columns(3)
        q1.metric("Alerts that hit a real outage", f"{perf['hits_per_10']:.1f} in 10",
                  help=f"Of the {BUDGET} sites alerted each day, how many had a {X_MIN}+ minute outage.")
        q2.metric("Picking sites at random", f"{perf['random_per_10']:.1f} in 10",
                  help="What 10 randomly chosen sites would hit: the share of site-days with an outage.")
        miss = 1 - perf["recall"]
        q3.metric("Outages on the alert list", f"{perf['recall']:.0%}",
                  help="Share of all outages that were among the day's crew alerts.")
        st.caption(f"Measured on {period}: {perf['days']} days, {perf['outages']:,} outages. "
                   f"The list is far better than chance, but about **{miss:.0%} of outages are not on it**, "
                   "because most outages give no warning sign in the data. Treat it as a way to prioritise, "
                   "not as a forecast of every outage.")

# --------------------------------------------------------------------------- charts
left, right = st.columns([3, 2], gap="large")
with left:
    st.subheader("Recent trend")
    win = m_dd[(m_dd["district"] == district) & (m_dd["date"] <= day)
               & (m_dd["date"] > day - pd.Timedelta(days=60))].copy()
    series = [win.assign(value=win["mean_score"],
                         series="Predicted risk (avg score)" if as_prob else "Average risk score")]
    obs = win if hindsight else win[win["date"] < day]  # past outcomes are known at the cutoff
    def _dt(t: pd.Timestamp) -> alt.DateTime:
        return alt.DateTime(year=t.year, month=t.month, date=t.day)
    x_dom = alt.Scale(domain=[_dt(day - pd.Timedelta(days=59)), _dt(day)])
    rule = alt.Chart(pd.DataFrame({"date": [day]})).mark_rule(strokeDash=[4, 4], color="#667085").encode(x="date:T")

    def line_chart(data, fmt, height, colors, legend=True):
        return alt.Chart(data).mark_line(point=alt.OverlayMarkDef(size=18), strokeWidth=2).encode(
            x=alt.X("date:T", title=None, axis=alt.Axis(format="%d %b"), scale=x_dom),
            y=alt.Y("value:Q", title=None, axis=alt.Axis(format=fmt)),
            color=alt.Color("series:N", title=None,  # pin colours to series, not to alphabetical order
                            scale=alt.Scale(domain=list(dict.fromkeys(data["series"])), range=colors),
                            legend=alt.Legend(orient="top", labelLimit=0) if legend else None),
            tooltip=[alt.Tooltip("date:T", format="%a %d %b %Y"), "series:N",
                     alt.Tooltip("value:Q", format=".1%" if fmt == "%" else ".3g")],
        ).properties(height=height)

    observed = obs.assign(value=obs["observed_rate"], series="Observed share of sites with outage")
    if as_prob:  # same scale: draw predicted and observed together
        long = pd.concat([series[0], observed])
        st.altair_chart(fit(line_chart(long, "%", 300, [ACCENT, "#F79009"]) + rule), **FULL_WIDTH)
    else:        # different scales: score on top, observed outcomes below
        st.altair_chart(fit(line_chart(series[0], "~g", 190, [ACCENT]) + rule), **FULL_WIDTH)
        st.altair_chart(fit(line_chart(observed, "%", 130, ["#F79009"]) + rule), **FULL_WIDTH)
    if as_prob:
        st.caption("**How to read it:** each dot is one day in this district over the last 60 days. "
                   "**Blue** = the model's average predicted chance of an outage for a site here. "
                   "**Orange** = the share of sites here that really had an outage that day (known the next morning). "
                   "Orange jumps around because a district has only a few sites: one outage at 1 of 8 sites is 12.5%. "
                   "What matters is that blue tends to rise when orange has been spiking. "
                   "The dashed line on the right is the selected day.")
    else:
        st.caption("**How to read it:** each dot is one day in this district over the last 60 days. "
                   "Top: the model's average risk score. Bottom: the share of sites that really had an outage. "
                   "The dashed line on the right is the selected day.")

with right:
    st.subheader("All districts today")
    bars = today.assign(selected=today["district"] == district, sparse=today["sites"] < MIN_SITES)
    bar_ch = alt.Chart(bars).mark_bar(cornerRadiusEnd=3).encode(
        x=alt.X("mean_score:Q", title="Average risk", axis=alt.Axis(format="%" if as_prob else "~g"),
                scale=alt.Scale(domain=[0, float(bars["mean_score"].max()) * 1.12 or 1], nice=False)),
        y=alt.Y("district:N", sort="-x", title=None),
        color=alt.condition("datum.selected", alt.value(ACCENT), alt.value(MUTED)),
        opacity=alt.condition("datum.sparse", alt.value(0.35), alt.value(1.0)),
        tooltip=["district:N", "band:N",
                 alt.Tooltip("mean_score:Q", title="avg risk", format=".1%" if as_prob else ".3g"),
                 alt.Tooltip("alerts:Q", title="crew alerts"), alt.Tooltip("sites:Q", title="sites reporting")],
    )
    labels = bar_ch.mark_text(align="left", dx=4, color="#344054").encode(
        text=alt.Text("alerts:Q", format="d"), color=alt.value("#344054"))
    st.altair_chart(fit((bar_ch + labels).properties(height=max(300, 26 * len(bars)))), **FULL_WIDTH)
    note = (f" Faded bars: fewer than {MIN_SITES} sites reporting, so their average is unreliable."
            if bars["sparse"].any() else "")
    st.caption("**How to read it:** one bar per district, sorted from highest to lowest average risk today. "
               "Longer bar = higher risk. Your district is the dark bar. "
               "The number at the end is how many of today's crew alerts land in that district, "
               "so a long bar can still show 0: its sites ranked just below the city-wide top list." + note)

# --------------------------------------------------------------------------- site table
st.subheader(f"Sites in {district}, highest risk first")
table = pd.DataFrame({
    "Site": d_sites["site_id"],
    "Risk": d_sites["score"] * 100 if as_prob else d_sites["score"],
    "Priority": d_sites["band"],
    "Crew alert": d_sites["alert"],
    "Overall rank": d_sites["citywide_rank"],
})
if hindsight:
    table["Outage happened"] = d_sites["y"].astype(bool)
risk_col = (st.column_config.ProgressColumn("Risk", format="%.0f%%", min_value=0.0, max_value=100.0)
            if as_prob else st.column_config.NumberColumn("Risk score", format="%.3f"))
st.dataframe(
    table, hide_index=True, height=min(420, 38 + 35 * len(table)), **FULL_WIDTH,
    column_config={
        "Risk": risk_col,
        "Crew alert": st.column_config.CheckboxColumn("Crew alert", help=f"In today's top {BUDGET} across all monitored sites"),
        "Priority": st.column_config.TextColumn(
            "Priority", help="Compared with all site-days for this model. On a quiet day a crew-alert "
                             "site can still be Normal: it is among today's riskiest, not unusual overall."),
        "Overall rank": st.column_config.NumberColumn("Overall rank", help="1 = riskiest monitored site today"),
    },
)

# --------------------------------------------------------------------------- limitations
UNEQUAL = "The model may be more accurate in some districts than others."
if perf and not source.is_demo and len(rel):
    big = rel[rel["outages"] >= P.MIN_DISTRICT_OUTAGES]
    strong = ", ".join(big.loc[big["recall"] >= 1.5 * perf["recall"], "district"])
    weak = ", ".join(big.loc[big["recall"] < big["recall_baseline"] - 0.01, "district"])
    UNEQUAL = " ".join(filter(None, [
        f"It works best in {strong}." if strong else "",
        f"It catches fewer outages than the simple *recent outages* rule in {weak}." if weak else "",
    ])) or UNEQUAL
with st.container(border=True):
    st.markdown("#### ⚠️ Limitations: read before acting")
    st.markdown(
        f"""
- **A risk estimate, not a guarantee.** {f"Only about {perf['recall']:.0%} of outages were on the crew alert list over the replay period, and about {10 - perf['hits_per_10']:.0f} in 10 alerts were false alarms." if perf and not source.is_demo else "Many outages will come on days marked *Normal*, and many *High* days pass without one."}
- **Old data.** The model learned from GridWatch sensors in {TRAIN_YEARS}. The grid, demand and load-shedding schedules may have changed since.
- **Limited coverage.** {preds['district'].nunique()} districts and {preds['site_id'].nunique():,} sensor sites. A district's number reflects *its sensor sites*, not every customer. Districts with few sites ({SPARSE}) are very uncertain.
- **Silent sensors are invisible.** A site that stops reporting gets no forecast; that can happen during long outages.
- **Unequal accuracy across districts.** {UNEQUAL} See the fairness review in the report before using it to allocate resources.
- **Decision support only.** Use alongside feeder data, crew knowledge and customer reports. Do not use it to decide who receives power.
"""
    )

with st.expander("How this works"):
    st.markdown(
        f"""
- Each morning at **{CUTOFF_HOUR:02d}:00**, the model scores every reporting sensor site using only past data
  (recent outages at the site and in its district, voltage, time patterns). Every reporting site gets a score,
  even one with patchy sensors or a short history: the model does not need a long unbroken run of days.
- The **score** estimates the chance of an outage lasting **{X_MIN}+ minutes** in the next **{HORIZON} hours**
  (all devices at the site unpowered).
- **Crew alerts:** the {BUDGET} highest-scoring sites across all monitored sites each day; this is the list a crew could realistically visit.
- **Risk level** compares today's district average with all district-days for this model:
  top 10 % = *High*, next 20 % = *Elevated*, the rest = *Normal*.
- Data: nLine GridWatch (CC BY-NC 4.0). No raw readings or personal data are shown in this app.
"""
    )
