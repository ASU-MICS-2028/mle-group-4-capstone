"""EDA stage runner (step 6): tables, figures, docs/eda_summary.md and evidence.

    python -m outage.pipeline eda

Reads: interim/hourly/site_hourly.parquet (step 5), interim/events/site_events.parquet (step 4),
       interim/device_days_*.parquet (step 2). Writes aggregates only:
    report/tables/eda/*.csv     report/figures/eda/*.png
    docs/eda_summary.md         evidence/step06_eda/<date>_eda_summary.md
"""
from __future__ import annotations

import sys
from datetime import date, datetime

import polars as pl

from ..config import REPO_ROOT, Paths
from ..features.labels import site_day_labels
from . import coverage, label_sensitivity, outages, plots, signals


def _md(df: pl.DataFrame, digits: int = 3) -> str:
    def fmt(v):
        if v is None or (isinstance(v, float) and v != v):   # null or NaN
            return "-"
        if isinstance(v, float):
            return f"{v:.{digits}f}" if abs(v) < 10 else f"{v:,.0f}"
        if isinstance(v, int):
            return f"{v:,}"
        return str(v)
    rows = df.rows()
    return "\n".join(["| " + " | ".join(df.columns) + " |", "|" + "---|" * len(df.columns)]
                     + ["| " + " | ".join(fmt(v) for v in r) + " |" for r in rows])


def run_eda(params: dict, paths: Paths) -> dict:
    x = int(params["label"]["min_outage_minutes"])
    thr = float(params["quality"]["min_label_coverage"])
    # Categorical -> plain strings: polars 1.17 panics on n_unique/filter over Categorical in group_by
    panel = pl.read_parquet(paths.hourly_dir / "site_hourly.parquet").with_columns(
        pl.col("site_id", "district").cast(pl.Utf8))
    events = pl.read_parquet(paths.events_dir / "site_events.parquet").with_columns(
        pl.col("site_id", "district").cast(pl.Utf8))
    device_days = pl.concat([pl.read_parquet(f) for f in sorted(paths.interim.glob("device_days_*.parquet"))])
    tables, figs = paths.tables / "eda", paths.figures / "eda"
    tables.mkdir(parents=True, exist_ok=True)
    t = {}

    print("  labels + coverage", file=sys.stderr)
    labels = site_day_labels(panel, events, params)
    t["monthly_sites"] = coverage.monthly_sites(panel)
    t["coverage_loss"] = coverage.coverage_loss(panel, events, params, [float(v) for v in params["eda"]["coverage_grid"]])
    t["group_counts"] = coverage.group_counts(labels, coverage.site_groups_from_device_days(device_days))
    print("  label sensitivity", file=sys.stderr)
    t["label_sensitivity"] = label_sensitivity.label_sensitivity(
        panel, events, params, [int(v) for v in params["label"]["sensitivity_grid"]])
    print("  outages, persistence, signals", file=sys.stderr)
    t["durations"] = outages.duration_summary(events)
    timing = outages.timing_profile(events, x)
    for k, v in timing.items():
        t[f"outage_starts_by_{k}"] = v
    t["monthly_pos_rate"] = outages.monthly_rates(labels)
    t["lockdown_effect"] = outages.period_effect(labels, *params["eda"]["lockdown"])
    t["persistence"] = outages.persistence(labels)
    t["signal_lift"] = signals.signal_lift(labels, panel, params)
    t["label_status_by_year"] = (labels.with_columns(pl.col("cutoff_ts").dt.year().cast(pl.Utf8).alias("year"))
                                       .group_by("year", "label_status").agg(pl.len().alias("site_days"),
                                                                             pl.col("y").mean().alias("pos_rate"))
                                       .sort("year", "label_status"))
    for name, df in t.items():
        df.write_csv(tables / f"{name}.csv")

    print("  figures", file=sys.stderr)
    made = _figures(t, figs, params)
    summary = _summary(t, labels, params, made)
    (REPO_ROOT / "docs" / "eda_summary.md").write_text(summary, encoding="utf-8")
    if not paths.suffix:
        ev = REPO_ROOT / "evidence" / "step06_eda" / f"{date.today()}_eda_summary.md"
        ev.parent.mkdir(parents=True, exist_ok=True)
        ev.write_text(summary.replace("](../", "](../../"), encoding="utf-8")
        print(f"evidence -> {ev.relative_to(REPO_ROOT)}", file=sys.stderr)
    print(f"tables -> {tables} ({len(t)}) | figures -> {figs} ({len(made)}) | docs/eda_summary.md")
    return t


# ----------------------------------------------------------------------------- figures
def _period(t: dict) -> str:
    """Data period from the label-status table, e.g. "2018-2023" (was hard-coded to 2018-2020)."""
    years = t["label_status_by_year"]["year"].cast(pl.Int32)
    return f"{years.min()}-{years.max()}"


def _figures(t: dict, out, params: dict) -> list[str]:
    made = []
    x = int(params["label"]["min_outage_minutes"])

    # 1. usable sites per month by district
    fig, ax = plots.figure()
    ms = t["monthly_sites"]
    for d in plots.DISTRICTS:
        s = ms.filter(pl.col("district") == d).sort("month")
        if s.height:
            ax.plot(s["month"], s["sites_usable"], color=plots.DISTRICT_COLOR[d], label=d)
            plots.label_line_end(ax, s["month"][-1], s["sites_usable"][-1], d, plots.DISTRICT_COLOR[d])
    ax.set_title("Sites with >= 2 devices reporting (usable for the label), per month")
    ax.set_ylabel("sites")
    ax.legend(loc="upper center", ncols=5, fontsize=8, bbox_to_anchor=(0.5, -0.08))
    made.append(plots.save(fig, out, "sites_usable_monthly").name)

    # 2. label sensitivity: positive rate vs X by year
    fig, ax = plots.figure(6.5, 3.6)
    ls = t["label_sensitivity"].filter(pl.col("by") == "year")
    for y in sorted(ls["value"].unique()):
        s = ls.filter((pl.col("value") == y) & (pl.col("labelled") > 0)).sort("x_min")
        if s.height and (s["positives"].sum() or 0) > 0:
            c = plots.YEAR_COLOR.get(int(y), plots.SERIES[2])
            ax.plot(s["x_min"], s["pos_rate"] * 100, "-o", ms=5, color=c, label=y)
            plots.label_line_end(ax, s["x_min"][-1], s["pos_rate"][-1] * 100, y, c)
    ax.axvline(x, color=plots.TEXT_2, lw=1, ls="--")
    ax.annotate(f"chosen X = {x}", (x, ax.get_ylim()[1] * 0.92), xytext=(4, 0), textcoords="offset points",
                fontsize=9, color=plots.TEXT_2)
    ax.set_xscale("log")
    ax.set_xticks([int(v) for v in params["label"]["sensitivity_grid"]],
                  labels=[str(v) for v in params["label"]["sensitivity_grid"]])
    ax.set_xlabel("minimum outage length X (minutes, log scale)")
    ax.set_ylabel("site-days positive (%)")
    ax.set_title("Positive rate of the label for different X")
    ax.legend(loc="upper right")
    made.append(plots.save(fig, out, "label_sensitivity").name)

    # 3. outage starts by hour
    fig, ax = plots.figure(7.5, 3.2)
    h = t["outage_starts_by_hour"]
    ax.bar(h["hour"], h["outages"], width=0.8, color=plots.SERIES[0])
    ax.set_xticks(range(0, 24, 2))
    ax.set_xlabel("hour the outage started (Accra time)")
    ax.set_ylabel("outages")
    ax.set_title(f"Site outages >= {x} min by start hour, {_period(t)}")
    ax.grid(axis="x", visible=False)
    made.append(plots.save(fig, out, "outage_starts_by_hour").name)

    # 4. monthly positive rate by district (months with >= 100 labelled site-days)
    fig, ax = plots.figure()
    mr = t["monthly_pos_rate"].filter(pl.col("site_days") >= 100)
    lo, hi = (datetime.fromisoformat(v).date() for v in params["eda"]["lockdown"])
    ax.axvspan(lo, hi, color=plots.GRID, lw=0)
    for d in plots.DISTRICTS:
        s = mr.filter(pl.col("district") == d).sort("month")
        if s.height >= 2:
            ax.plot(s["month"], s["pos_rate"] * 100, color=plots.DISTRICT_COLOR[d], label=d)
            plots.label_line_end(ax, s["month"][-1], s["pos_rate"][-1] * 100, d, plots.DISTRICT_COLOR[d])
    ax.set_ylabel("site-days positive (%)")
    ax.annotate("lockdown", (lo, ax.get_ylim()[1]), xytext=(2, -12), textcoords="offset points", fontsize=8,
                color=plots.TEXT_2)
    ax.set_title(f"Monthly positive rate (outage >= {x} min) by district")
    ax.legend(loc="upper center", ncols=5, fontsize=8, bbox_to_anchor=(0.5, -0.08))
    made.append(plots.save(fig, out, "monthly_pos_rate_by_district").name)

    # 5. signal lift: positive rate in the highest vs lowest bin
    sl = t["signal_lift"]
    agg = (sl.group_by("signal", "description")
             .agg(pl.col("lift").sort_by("bin").first().alias("lowest bin"),
                  pl.col("lift").sort_by("bin").last().alias("highest bin"))
             .sort("highest bin"))
    fig, ax = plots.figure(7.5, 3.8)
    yy = range(agg.height)
    ax.barh([i + 0.2 for i in yy], agg["highest bin"], height=0.38, color=plots.SERIES[1], label="highest 20 %")
    ax.barh([i - 0.2 for i in yy], agg["lowest bin"], height=0.38, color=plots.SERIES[0], label="lowest 20 %")
    ax.axvline(1, color=plots.TEXT_2, lw=1)
    ax.set_yticks(list(yy), labels=agg["description"].to_list())
    ax.set_xlabel("lift = positive rate in the bin / overall rate (1 = no signal)")
    end = params["eda"]["signals_end"]
    fig.suptitle(f"Past-24 h signals vs next-day outage (site-days before {end})", x=0.01, ha="left",
                 fontsize=11, fontweight="bold", color=plots.TEXT)
    ax.legend(loc="lower right")
    ax.grid(axis="y", visible=False)
    made.append(plots.save(fig, out, "signal_lift").name)
    return made


# ----------------------------------------------------------------------------- summary
def _summary(t: dict, labels: pl.DataFrame, params: dict, figs: list[str]) -> str:
    x = int(params["label"]["min_outage_minutes"])
    thr = float(params["quality"]["min_label_coverage"])
    status = t["label_status_by_year"]
    ls = t["label_sensitivity"]
    cl = t["coverage_loss"].filter(pl.col("district") == "all").sort("min_coverage", "year")
    sl = t["signal_lift"]
    lift = (sl.group_by("signal", "description")
              .agg(pl.col("lift").sort_by("bin").first().round(2).alias("lift_lowest_bin"),
                   pl.col("lift").sort_by("bin").last().round(2).alias("lift_highest_bin"),
                   pl.col("bin").max().alias("bins"))
              .sort("lift_highest_bin", descending=True))
    fig_links = "\n".join(f"- ![{f}](../report/figures/eda/{f})" for f in figs)
    return f"""# EDA summary (step 6)

Generated by `python -m outage.pipeline eda` on {date.today()} from {_period(t)} data. All numbers are
aggregates; the full tables are in `report/tables/eda/`. Label used: D-006 (site level, X = {x} min,
06:00 windows, coverage >= {thr:.0%}, censoring rule in `src/outage/features/labels.py`).

## Q1. Is 2018 usable? Label status by year

{_md(status)}

## Q2. What the coverage rule costs (all districts)

`share_kept` = share of site-days kept; `pos_rate_dropped_known` = positive rate among dropped rows whose
label is still knowable (if it differs a lot from `pos_rate_kept`, dropping biases the label).

{_md(cl)}

By district: `report/tables/eda/coverage_loss.csv`.

## Q3. Label sensitivity (coverage >= {thr:.0%})

{_md(ls.filter(pl.col("by") != "district"))}

By district: `report/tables/eda/label_sensitivity.csv`.

## Q4. What outages look like

Duration (minutes) by year, complete vs censored events:

{_md(t["durations"])}

Lockdown ({params["eda"]["lockdown"][0]} to {params["eda"]["lockdown"][1]}) vs the same length before and after:

{_md(t["lockdown_effect"])}

Starts by weekday (outages >= {x} min):

{_md(t["outage_starts_by_weekday"])}

## Q5. Groups (input for D's fairness plan; labelled site-days)

{_md(t["group_counts"])}

## Q6. Is yesterday predictive? (persistence)

{_md(t["persistence"])}

## Q7. Early-warning signals (site-days before {params["eda"]["signals_end"]} only)

Lift = positive rate in the bin / overall rate. Base rate {sl["base_rate"][0]:.3f} over {sl["n_site_days"][0]:,} site-days.
Full table: `report/tables/eda/signal_lift.csv`.

{_md(lift, 2)}

## Figures

{fig_links}

## Findings

Hand-written interpretation and decisions: [eda_findings.md](eda_findings.md) (not overwritten by this script).
"""
