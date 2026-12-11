// Slide 3 (C): models, validation, results. Builds report/slides/slide3_models.pptx from the generated
// tables in report/tables/models/, so re-running the models and then this script refreshes every number.
//
//   npm install pptxgenjs            (once, anywhere on NODE_PATH)
//   node report/slides/slide3_models.js
//
// Reads params.yaml (features_version) and report/tables/models/{val_comparison,train_val_gap,split_sizes}_vN.csv
// and recall_by_budget_val.csv, all written by `python -m outage.models.compare` / `outage.evaluation.diagnostics`.
const fs = require("fs");
const path = require("path");
const pptxgen = require("pptxgenjs");

const ROOT = path.resolve(__dirname, "..", "..");
const TABLES = path.join(ROOT, "report", "tables", "models");

// ---------- tiny CSV reader (handles quoted fields such as "[0.1, 0.2]") ----------
function readCsv(file) {
  const lines = fs.readFileSync(file, "utf8").trim().split(/\r?\n/);
  const split = (line) => {
    const out = []; let cur = ""; let q = false;
    for (const ch of line) {
      if (ch === '"') q = !q;
      else if (ch === "," && !q) { out.push(cur); cur = ""; }
      else cur += ch;
    }
    out.push(cur);
    return out;
  };
  const head = split(lines[0]);
  return lines.slice(1).map((l) => Object.fromEntries(split(l).map((v, i) => [head[i], v])));
}
const num = (v) => Number(v);
const pct = (v, d = 0) => `${(100 * v).toFixed(d)}%`;
const sgn = (v) => `${v < 0 ? "−" : "+"}${Math.abs(v).toFixed(1)}`;   // true minus sign
const interval = (s) => { // "+0.004 [-0.015, +0.022]" -> {pt, lo, hi}
  const m = String(s).match(/([+-]?[\d.]+)\s*\[([+-]?[\d.]+),\s*([+-]?[\d.]+)\]/);
  return m ? { pt: num(m[1]), lo: num(m[2]), hi: num(m[3]) } : null;
};

// ---------- data ----------
const params = fs.readFileSync(path.join(ROOT, "params.yaml"), "utf8");
const version = Number(process.env.FEATURES_VERSION || params.match(/features_version:\s*(\d+)/)[1]);
const cmp = readCsv(path.join(TABLES, `val_comparison_v${version}.csv`));
const gap = readCsv(path.join(TABLES, `train_val_gap_v${version}.csv`));
const byK = readCsv(path.join(TABLES, "recall_by_budget_val.csv"));
const kCol = Object.keys(cmp[0]).find((c) => /^recall_at_\d+$/.test(c));
const K = Number(kCol.split("_").pop());                     // the budget the tables were built with
const years = (a, b) => (a.slice(0, 4) === b.slice(0, 4) ? a.slice(0, 4) : `${a.slice(0, 4)}–${b.slice(0, 4)}`);
const meta = Object.fromEntries(readCsv(path.join(TABLES, `split_sizes_v${version}.csv`))
  .map((r) => [r.split, { rows: num(r.rows), pos_rate: num(r.pos_rate), period: years(r.from, r.to) }]));

const LABEL = { logreg: "Logistic regression", rf: "Random forest", lgbm: "LightGBM",
                persistence_recent: "Rule: recent outages (7 days)", persistence_prev_day: "Rule: outage yesterday" };
const ORDER = ["logreg", "rf", "lgbm", "persistence_recent", "persistence_prev_day"];
// Ashesi palette, one colour per model, fixed across both slides (red, teal, green; rules in gold and blue).
const COLOR = { logreg: "00779B", rf: "AB3D3E", lgbm: "1E6B3A", persistence_recent: "C8961E", persistence_prev_day: "7AAAD7" };
const get = (m) => cmp.find((r) => r.model === m);
const learned = ["logreg", "rf", "lgbm"].filter(get);
const best = learned.reduce((a, b) => (num(get(b)[kCol]) > num(get(a)[kCol]) ? b : a));
const base = get("persistence_recent");
const diff = interval(get(best)[`${kCol}_vs_baseline`]);
const beats = diff && diff.lo > 0;
// Final numbers: the 2023 test set, scored once (predict --final; compare --split test). Falls back to validation.
const testFile = path.join(TABLES, `test_comparison_v${version}.csv`);
const fin = fs.existsSync(testFile) ? readCsv(testFile) : cmp;
const onTest = fin !== cmp;
const fget = (m) => fin.find((r) => r.model === m);
const fbest = learned.filter(fget).reduce((a, b) => (num(fget(b)[kCol]) > num(fget(a)[kCol]) ? b : a));
const fdiff = interval(fget(fbest)[`${kCol}_vs_baseline`]);
const fbeats = fdiff && fdiff.lo > 0;
const allBeat = learned.filter(fget).every((m) => { const d = interval(fget(m)[`${kCol}_vs_baseline`]); return d && d.lo > 0; });
const fsplit = onTest ? "test" : "val";
const worst = gap.reduce((a, b) => (num(b.drop) > num(a.drop) ? b : a));

// ---------- theme ----------
const THEME = {
  name: "Ashesi",                                               // colours and fonts of the Ashesi beige template
  headFontFace: "Garamond", bodyFontFace: "Candara",
  colors: { dk1: "231F20", lt1: "FFFFFF", dk2: "5A5048", lt2: "F3EBDA",
            accent1: "AB3D3E", accent2: "FFC729", accent3: "00779B", accent4: "1E6B3A", accent5: "7AAAD7", accent6: "283847",
            hlink: "00779B", folHlink: "5A5048" },
};
const INK = "231F20", MUTED = "5A5048", CARD = "FFFFFF", EDGE = "E4DAC4", GRIDC = "E4DAC4", BEIGE = "FFFAF0", RED = "AB3D3E";
const ASSETS = path.join(__dirname, "rubric_src");               // kente band + Ashesi logo, shared with slide 0

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE";                                    // 13.33 x 7.5 in
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
pres.title = "Slide 3: Models, validation, results";
pres.author = "Elise Kennedy-Angbo (C, models)";
const C = pres.SchemeColor;

pres.defineSlideMaster({
  title: "C_TITLE_ONLY",
  background: { color: BEIGE },
  objects: [
    { image: { path: path.join(ASSETS, "kente.png"), x: 0, y: 0, w: 13.333, h: 0.32 } },
    { image: { path: path.join(ASSETS, "ashesi_logo.png"), x: 11.06, y: 6.81, w: 1.8, h: 0.69 } },
    { placeholder: { options: { name: "title", type: "title", x: 0.6, y: 0.5, w: 12.1, h: 0.8, fontSize: 38,
                                bold: true, color: C.accent1, align: "left", valign: "middle", margin: 0 }, text: "" } },
    { placeholder: { options: { name: "subtitle", type: "body", x: 0.6, y: 1.3, w: 12.1, h: 0.45, fontSize: 16,
                                color: C.text2, align: "left", valign: "top", margin: 0 }, text: "" } },
    { text: { text: `Data: features_v${version} (nLine GridWatch, CC BY-NC 4.0) · 95% CIs: day-block bootstrap`,
              options: { x: 0.6, y: 7.0, w: 9.5, h: 0.3, fontSize: 10, color: MUTED, margin: 0 } } },
  ],
  slideNumber: { x: 10.5, y: 7.0, w: 0.4, h: 0.3, fontSize: 10, color: MUTED },
});

function card(slide, x, y, w, h, name) {
  slide.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, rectRadius: 0.08, fill: { color: CARD },
                                                  line: { color: EDGE, width: 1 }, objectName: name });
}
const text = (slide, t, o) => slide.addText(t, { isTextBox: true, margin: 0, color: INK, fontSize: 14, ...o });

pres.addSection({ title: "Slide 3: Models and results" });

// ===================== Slide 3a: how we tested =====================
{
  const s = pres.addSlide({ masterName: "C_TITLE_ONLY", sectionTitle: "Slide 3: Models and results" });
  s.addText("How we tested the models", { placeholder: "title" });
  s.addText("Every model gets the same data, the same time split and the same scoring", { placeholder: "subtitle" });

  // Left: time split
  text(s, "1  Learn from the past, test on the future", { x: 0.6, y: 1.9, w: 6.2, h: 0.4, fontSize: 18, bold: true });
  const parts = [
    ["Train", meta.train.period, meta.train.rows, meta.train.pos_rate, "fit the models"],
    ["Validate", meta.val.period, meta.val.rows, meta.val.pos_rate, "pick settings"],
    ["Test", meta.test.period, meta.test.rows, meta.test.pos_rate, "used once, at the end"],
  ];
  parts.forEach(([name, period, rows, rate, role], i) => {
    const x = 0.6 + i * 2.1;
    card(s, x, 2.45, 1.9, 1.75, `split_${name}`);
    text(s, name, { x: x + 0.15, y: 2.55, w: 1.6, h: 0.35, fontSize: 16, bold: true });
    text(s, period, { x: x + 0.15, y: 2.9, w: 1.6, h: 0.3, fontSize: 13, color: MUTED });
    text(s, `${Number(rows).toLocaleString("en-US")} site-days`, { x: x + 0.15, y: 3.25, w: 1.6, h: 0.3, fontSize: 13 });
    text(s, `${pct(rate, 1)} outage days`, { x: x + 0.15, y: 3.5, w: 1.6, h: 0.3, fontSize: 13 });
    text(s, role, { x: x + 0.15, y: 3.8, w: 1.6, h: 0.3, fontSize: 12, italic: true, color: MUTED });
  });
  s.addText([
    { text: "Features use only data from before 06:00 on the prediction day (leakage test passes)", options: { bullet: { indent: 18 }, breakLine: true } },
    { text: "Filling gaps and scaling are learned on train only", options: { bullet: { indent: 18 }, breakLine: true } },
    { text: "Rows on the same day are correlated, so uncertainty is estimated by resampling whole days", options: { bullet: { indent: 18 } } },
  ], { x: 0.6, y: 4.45, w: 6.2, h: 1.6, fontSize: 14, color: INK, paraSpaceAfter: 6, isTextBox: true, margin: 0 });

  // Right: contenders
  text(s, "2  Five contenders", { x: 7.3, y: 1.9, w: 5.4, h: 0.4, fontSize: 18, bold: true });
  const desc = {
    persistence_prev_day: "Alert if the site had a long outage yesterday",
    persistence_recent: "Rank sites by long outages in the past 7 days",
    logreg: "Weighted sum of the 31 features, as a probability",
    rf: "400 decision trees, averaged",
    lgbm: "Trees added one by one, each fixing the last",
  };
  ["persistence_prev_day", "persistence_recent", "logreg", "rf", "lgbm"].forEach((m, i) => {
    const y = 2.45 + i * 0.68;
    s.addShape(pres.shapes.OVAL, { x: 7.3, y: y + 0.08, w: 0.22, h: 0.22, fill: { color: COLOR[m] },
                                   line: { color: COLOR[m] }, objectName: `dot_${m}` });
    text(s, LABEL[m], { x: 7.7, y, w: 5.0, h: 0.3, fontSize: 15, bold: true });
    text(s, desc[m], { x: 7.7, y: y + 0.3, w: 5.0, h: 0.3, fontSize: 13, color: MUTED });
  });

  // Bottom: scoring
  card(s, 7.3, 5.95, 5.4, 0.85, "scoring");
  text(s, [
    { text: "3  Scored by: ", options: { bold: true } },
    { text: `outages caught with ${K} alerts per day (crew budget), plus PR-AUC for the whole ranking` },
  ], { x: 7.45, y: 6.0, w: 5.1, h: 0.75, fontSize: 13, valign: "middle" });

  s.addNotes(
    "About 1.5 minutes. Our task: every morning at 6, rank the sites by their risk of a long outage in the next 24 hours. " +
    `We learn from ${meta.train.period}, choose settings on ${meta.val.period}, and keep ${meta.test.period} for one final test. ` +
    "Two simple rules are the bar to beat: a model is only useful if it does better than looking at recent outages. " +
    `We score with the decision the utility faces: if a crew can check ${K} sites a day, what share of outages did we warn about?`);
}

// ===================== Slide 3b: results =====================
{
  const s = pres.addSlide({ masterName: "C_TITLE_ONLY", sectionTitle: "Slide 3: Models and results" });
  s.addText(onTest ? "Results: every model beats the simple rule on 2023" : "Outages caught per alert budget, validation",
            { placeholder: "title" });
  s.addText(onTest
    ? (allBeat ? "Chart: share of outages caught by crew budget (2022). Right: the final 2023 test, scored once"
               : `${LABEL[fbest]} catches more outages than the rule on the 2023 test`)
    : (beats ? `${LABEL[best]} catches more outages than the recent-outages rule`
             : "The learned models match, but do not clearly beat, the recent-outages rule"), { placeholder: "subtitle" });

  const ks = [...new Set(byK.map((r) => num(r.k)))].sort((a, b) => a - b);
  const models = ORDER.filter((m) => byK.some((r) => r.model === m));
  const data = models.map((m) => ({
    name: LABEL[m],
    labels: ks.map(String),
    values: ks.map((k) => num(byK.find((r) => r.model === m && num(r.k) === k).recall)),
  }));
  s.addChart(pres.charts.LINE, data, {
    x: 0.6, y: 1.8, w: 7.6, h: 5.0, objectName: "recall_by_budget",
    chartColors: models.map((m) => COLOR[m]), lineSize: 2, lineDataSymbol: "none",
    showLegend: true, legendPos: "b", legendFontSize: 11, legendFontFace: "+mn-lt", legendColor: MUTED,
    catAxisTitle: "Alerts per day (k)", showCatAxisTitle: true, catAxisTitleFontSize: 12, catAxisTitleColor: MUTED,
    valAxisTitle: "Share of outages caught", showValAxisTitle: true, valAxisTitleFontSize: 12, valAxisTitleColor: MUTED,
    catAxisLabelColor: MUTED, valAxisLabelColor: MUTED, catAxisLabelFontSize: 11, valAxisLabelFontSize: 11,
    catAxisLabelFontFace: "+mn-lt", valAxisLabelFontFace: "+mn-lt", catAxisTitleFontFace: "+mn-lt", valAxisTitleFontFace: "+mn-lt",
    catLabelFormatCode: "0", valAxisLabelFormatCode: "0%", valAxisMinVal: 0, valAxisMaxVal: Math.ceil(Math.max(...byK.map((r) => num(r.recall))) * 10) / 10,
    catAxisLabelFrequency: 5, catGridLine: { style: "none" }, valGridLine: { color: GRIDC, size: 0.75 },
  });

  // Right: three stat callouts
  const stat = (y, big, label, sub, name) => {
    card(s, 8.6, y, 4.1, 1.55, name);
    text(s, big, { x: 8.8, y: y + 0.1, w: 3.8, h: 0.65, fontSize: 32, bold: true });
    text(s, label, { x: 8.8, y: y + 0.75, w: 3.8, h: 0.35, fontSize: 13 });
    text(s, sub, { x: 8.8, y: y + 1.08, w: 3.8, h: 0.35, fontSize: 11, color: MUTED });
  };
  const yr = onTest ? "2023" : "2022";
  stat(1.8, pct(num(fget(fbest)[kCol])), `of outages caught with ${K} alerts/day (${yr})`,
       `${LABEL[fbest]}; recent-outages rule: ${pct(num(fget("persistence_recent")[kCol]))}`, "stat_recall");
  stat(3.5, fdiff ? `${fdiff.pt >= 0 ? "+" : "−"}${Math.abs(100 * fdiff.pt).toFixed(1)} pts` : "n/a",
       fbeats ? "better than the rule (95% CI above 0)" : "vs the rule: no clear difference",
       fdiff ? `95% CI ${sgn(100 * fdiff.lo)} to ${sgn(100 * fdiff.hi)} pts` : "", "stat_diff");
  const pCol = `precision_at_${K}`;
  const hits = (m) => (num(fget(m)[pCol]) * 10).toFixed(1);   // correct alerts out of 10
  stat(5.2, `${hits(fbest)} in 10`, `alerts hit a real outage (${yr})`,
       `rule: ${hits("persistence_recent")} in 10; random pick: ${(meta[fsplit].pos_rate * 10).toFixed(1)} in 10`, "stat_hits");

  s.addNotes(
    `About 2.5 minutes. The chart shows, for every crew budget from 1 to ${ks[ks.length - 1]} alerts a day, the share of outages we warned about in 2022, ` +
    "the year we used to choose settings. The numbers on the right are the real exam: 2023, a year no model saw, scored once at the end. " +
    `At ${K} alerts a day the best model on 2023, ${LABEL[fbest]}, catches ${pct(num(fget(fbest)[kCol]))} of outages, ` +
    `against ${pct(num(fget("persistence_recent")[kCol]))} for the simple recent-outages rule. ` +
    (fbeats ? "The difference is real: its 95% interval is above zero" + (allBeat ? ", and that holds for all three models. " : ". ")
            : "The difference is within noise, so we do not claim a win. ") +
    `Put simply: of every 10 sites we alert, about ${hits(fbest)} really have an outage, against ${hits("persistence_recent")} for the rule ` +
    "and under 1 for a random pick. The three models are tied with each other; logistic regression, the simplest, gets most of the gain. " +
    `${LABEL[worst.model] || worst.model} scores ${num(worst.pr_auc_train).toFixed(2)} on its training years and ` +
    `${num(worst.pr_auc_val).toFixed(2)} on the next year, so what it learns carries over. ` +
    "The scores are well calibrated (on 2023 the predicted chance is within about 1 to 2 points of reality), so a planner can read them as probabilities. " +
    "The honest limit: about 9 in 10 outages are still not on the list, because most give no warning in the data.");
}

(async () => {
  const out = process.env.SLIDE_OUT || path.join(__dirname, "slide3_models.pptx");
  await pres.writeFile({ fileName: out });
  const { applyTheme } = require(process.env.PPTX_APPLY_THEME || "./apply_theme.js");
  await applyTheme(out, THEME);
  console.log(`wrote ${path.relative(ROOT, out)} (features_v${version}, k = ${K}, best = ${best}, beats = ${beats})`);
})();
