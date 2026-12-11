// Full presentation deck (Ashesi theme, kente + Sankofa). Builds report/slides/gridwatch_deck.pptx.
//
//   NODE_PATH=<folder with pptxgenjs> PPTX_APPLY_THEME=<pptx skill>/scripts/apply_theme.js node report/slides/deck.js
//
// Numbers come from report/tables/models/*.csv (classical models, written by outage.models.compare) and, for
// the neural-network slide, from Micheal's handover report (report/draft/GridWatch_V2_Experiments_Team_Handover_Report.pdf),
// typed in below because his tables are not in the repo. Presenters are the team's proposal: confirm before the talk.
const fs = require("fs");
const path = require("path");
const pptxgen = require("pptxgenjs");

const ROOT = path.resolve(__dirname, "..", "..");
const TABLES = path.join(ROOT, "report", "tables", "models");
const FIG = path.join(ROOT, "report", "figures");
const ASSETS = path.join(__dirname, "rubric_src");

// ---------- data ----------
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
const num = Number;
const pct = (v, d = 0) => `${(100 * v).toFixed(d)}%`;
const interval = (s) => {
  const m = /([+-]?[\d.]+)\s*\[([+-]?[\d.]+),\s*([+-]?[\d.]+)\]/.exec(s || "");
  return m ? { pt: num(m[1]), lo: num(m[2]), hi: num(m[3]) } : null;
};
const sgn = (v, d = 1) => `${v < 0 ? "−" : "+"}${Math.abs(v).toFixed(d)}`;

const V = 2;
const val = readCsv(path.join(TABLES, `val_comparison_v${V}.csv`));
const test = readCsv(path.join(TABLES, `test_comparison_v${V}.csv`));
const costT = readCsv(path.join(TABLES, `cost_sensitivity_test_v${V}.csv`));
const splits = Object.fromEntries(readCsv(path.join(TABLES, `split_sizes_v${V}.csv`)).map((r) => [r.split, r]));
const byK = readCsv(path.join(TABLES, "recall_by_budget_val.csv"));
const byDist = readCsv(path.join(TABLES, "error_by_district_val.csv"));
const T = (m) => test.find((r) => r.model === m);
const Vv = (m) => val.find((r) => r.model === m);
const hits = (r) => (num(r.precision_at_10) * 10).toFixed(1);
const LEARNED = ["rf", "lgbm", "logreg"];
const best = LEARNED.reduce((a, b) => (num(T(b).recall_at_10) > num(T(a).recall_at_10) ? b : a));
const allBeat = LEARNED.every((m) => interval(T(m).recall_at_10_vs_baseline).lo > 0
                                   && interval(T(m).pr_auc_vs_baseline).lo > 0);
const rule = T("persistence_recent");
const saving = (ratio, m) => -interval(costT.find((r) => num(r.ratio_fn_fp) === ratio && r.model === m).vs_baseline).pt;
const cost10 = (m) => num(costT.find((r) => num(r.ratio_fn_fp) === 10 && r.model === m).cost_per_day);
const noAlerts10 = num(costT.find((r) => num(r.ratio_fn_fp) === 10).cost_no_alerts);
const extraHitsPerDay = (num(T(best).precision_at_10) - num(rule.precision_at_10)) * 10;

const LABEL = { logreg: "Logistic regression", rf: "Random forest", lgbm: "LightGBM",
                persistence_recent: "Rule: recent outages (7 days)", persistence_prev_day: "Rule: outage yesterday" };
const COLOR = { logreg: "00779B", rf: "AB3D3E", lgbm: "1E6B3A", persistence_recent: "C8961E", persistence_prev_day: "7AAAD7" };

// ---------- people (proposal; confirm in the group chat) ----------
const P = { henry: "Henry Olletey", isaac: "Isaac Amoah", elise: "Elise Kennedy-Angbo", micheal: "Micheal Boadi" };

// ---------- theme ----------
const THEME = {
  name: "Ashesi",
  headFontFace: "Georgia", bodyFontFace: "Arial",
  colors: { dk1: "231F20", lt1: "FFFFFF", dk2: "5A5048", lt2: "F3EBDA",
            accent1: "AB3D3E", accent2: "FFC729", accent3: "00779B", accent4: "1E6B3A", accent5: "7AAAD7", accent6: "283847",
            hlink: "00779B", folHlink: "5A5048" },
};
const INK = "231F20", MUTED = "5A5048", CARD = "FFFFFF", EDGE = "E4DAC4", GRID = "E4DAC4", BEIGE = "FFFAF0",
      RED = "AB3D3E", GOLD = "FFC729", GREEN = "1E6B3A", TEAL = "00779B", DARK = "283847";

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE";                                    // 13.33 x 7.5 in
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
pres.title = "GridWatch: forecasting tomorrow's outages in Accra";
pres.author = "ICS553 Group 4";
const C = pres.SchemeColor;
const KENTE = path.join(ASSETS, "kente.png"), LOGO = path.join(ASSETS, "ashesi_logo.png"), SANKOFA = path.join(ASSETS, "sankofa.png");

pres.defineSlideMaster({
  title: "ASHESI_CONTENT",
  background: { color: BEIGE },
  objects: [
    { image: { path: KENTE, x: 0, y: 0, w: 13.333, h: 0.32 } },
    { image: { path: LOGO, x: 11.06, y: 6.81, w: 1.8, h: 0.69 } },
    { placeholder: { options: { name: "title", type: "title", x: 0.6, y: 0.5, w: 12.1, h: 0.8, fontSize: 32,
                                bold: true, color: C.accent1, align: "left", valign: "middle", margin: 0 }, text: "" } },
    { placeholder: { options: { name: "subtitle", type: "body", x: 0.6, y: 1.3, w: 12.1, h: 0.45, fontSize: 16,
                                color: C.text2, align: "left", valign: "top", margin: 0 }, text: "" } },
  ],
  slideNumber: { x: 10.5, y: 7.0, w: 0.4, h: 0.3, fontSize: 10, color: MUTED },
});
pres.defineSlideMaster({
  title: "ASHESI_COVER",
  background: { color: BEIGE },
  objects: [
    { image: { path: KENTE, x: 0, y: 0, w: 13.333, h: 0.5 } },
    { image: { path: KENTE, x: 0, y: 7.0, w: 13.333, h: 0.5 } },
  ],
});

// ---------- helpers ----------
const text = (s, t, o) => s.addText(t, { isTextBox: true, margin: 0, color: INK, fontSize: 14, valign: "top", ...o });
function card(s, x, y, w, h, name, fill = CARD) {
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, rectRadius: 0.08, fill: { color: fill },
                                              line: { color: fill === CARD ? EDGE : fill, width: 1 }, objectName: name });
}
function badge(s, x, y, d, label, fill, ink, size = 16, name) {
  s.addShape(pres.shapes.OVAL, { x, y, w: d, h: d, fill: { color: fill }, line: { color: fill }, objectName: name });
  text(s, label, { x, y, w: d, h: d, fontSize: size, bold: true, color: ink, align: "center", valign: "middle" });
}
function footnote(s, t) { text(s, t, { x: 0.6, y: 7.0, w: 9.6, h: 0.3, fontSize: 10, color: MUTED }); }
function slide(title, subtitle, section) {
  const s = pres.addSlide({ masterName: "ASHESI_CONTENT", sectionTitle: section });
  s.addText(title, { placeholder: "title" });
  if (subtitle) s.addText(subtitle, { placeholder: "subtitle" });
  return s;
}
const chartText = {
  catAxisLabelColor: MUTED, valAxisLabelColor: MUTED, catAxisLabelFontSize: 12, valAxisLabelFontSize: 11,
  catAxisLabelFontFace: "+mn-lt", valAxisLabelFontFace: "+mn-lt", dataLabelFontFace: "+mn-lt", legendFontFace: "+mn-lt",
  catAxisTitleFontFace: "+mn-lt", valAxisTitleFontFace: "+mn-lt", dataLabelColor: INK, dataLabelFontSize: 11,
  legendColor: MUTED, legendFontSize: 12, catGridLine: { style: "none" }, valGridLine: { color: GRID, size: 0.75 },
};
const notes = (s, who, minutes, body) => s.addNotes(`PRESENTER: ${who} (about ${minutes})\n\n${body}`);

// ===================== 1. Cover =====================
pres.addSection({ title: "Opening" });
{
  const s = pres.addSlide({ masterName: "ASHESI_COVER", sectionTitle: "Opening" });
  s.addImage({ path: LOGO, x: 0.6, y: 0.85, w: 2.6, h: 1.0 });
  text(s, "ICS553 Machine Learning Essentials · Capstone · Group 4", { x: 0.6, y: 2.1, w: 8, h: 0.35, fontSize: 16, color: MUTED });
  text(s, "Which sites will lose power tomorrow?", { x: 0.6, y: 2.5, w: 8.4, h: 1.5, fontSize: 48, bold: true,
                                                     color: RED, fontFace: THEME.headFontFace });
  text(s, "Forecasting 24-hour outage risk in Accra from GridWatch sensors",
       { x: 0.6, y: 4.15, w: 8.2, h: 0.5, fontSize: 20, color: INK });
  text(s, [
    { text: `${P.henry}  ·  ${P.isaac}  ·  ${P.elise}  ·  ${P.micheal}`, options: { bold: true, breakLine: true } },
    { text: "Ashesi University · December 2026", options: { color: MUTED } },
  ], { x: 0.6, y: 5.25, w: 8.4, h: 0.8, fontSize: 16, paraSpaceAfter: 4 });
  s.addImage({ path: SANKOFA, x: 9.55, y: 1.55, w: 3.0, h: 2.95 });
  text(s, [
    { text: "Sankofa", options: { bold: true, color: RED, fontSize: 18, breakLine: true } },
    { text: "“Go back and fetch it.” Learning from the past to prepare for what comes next.", options: { italic: true, color: MUTED, fontSize: 13 } },
  ], { x: 9.3, y: 4.7, w: 3.5, h: 1.2, align: "center" });
  notes(s, P.henry, "20 seconds",
    "Good morning. We are Group 4: Henry, Isaac, Elise and Micheal. Our question is simple: which places in Accra " +
    "will lose power tomorrow, and can a machine learning model warn a utility planner in time to send crews? " +
    "The symbol is Sankofa, 'go back and fetch it'. It is exactly what our models do: they learn from past outages to warn about the next ones.");
}

// ===================== 2. Agenda =====================
{
  const s = slide("What we will cover", "Five parts, then your questions", "Opening");
  const parts = [
    ["Problem and task", "The planner's decision, what a mistake costs, and the yes/no question we predict", P.henry, "3 min"],
    ["Data and testing", "909 million sensor readings, one clean table, and a test year kept sealed", P.isaac, "2.5 min"],
    ["Models and results", "Three models against a simple rule, and what they save", P.elise, "3 min"],
    ["Neural nets and limits", "Do complex models help? Who is served worse? What must not be done?", P.micheal, "3 min"],
    ["Demo and close", "The planner's app live, then what we learned", `${P.elise.split(" ")[0]} · ${P.henry.split(" ")[0]}`, "2.5 min"],
  ];
  const W = 2.3, G = 0.15;
  parts.forEach(([h, b, who, mins], i) => {
    const x = 0.6 + i * (W + G), dark = false;   // every part looks the same
    card(s, x, 2.0, W, 3.5, `part_${i}`, dark ? RED : CARD);
    const ink = dark ? CARD : INK, mut = dark ? CARD : MUTED;
    badge(s, x + 0.25, 2.25, 0.6, String(i + 1), dark ? GOLD : RED, dark ? INK : CARD, 18, `part_b_${i}`);
    text(s, h, { x: x + 0.25, y: 3.05, w: W - 0.5, h: 0.75, fontSize: 17, bold: true, color: ink });
    text(s, b, { x: x + 0.25, y: 3.85, w: W - 0.5, h: 1.6, fontSize: 13, color: mut });
  });
  notes(s, P.henry, "20 seconds",
    "Here is our plan. I will set out the problem and the exact question we predict. Isaac explains the data and how we kept the test year sealed. " +
    "Elise presents the models and results, Micheal the neural networks and our honest limits, and then Elise shows the app live before I close.\n\n" +
    "RUNNING ORDER (about 13 minutes): Henry slides 1-4 · Isaac 5-6 · Elise 7-10 · Micheal 11-13 · Elise 14 (demo) · Henry 15-19 (conclusion, who did what, AI declaration, questions, thank you).\n" +
    "Q&A: questions are for the whole team; anyone can answer.");
}

// ===================== 3. Decision =====================
pres.addSection({ title: "Problem" });
{
  const s = slide("The decision: where to send 10 crews", "A maintenance planner at ECG, every morning at 06:00", "Problem");
  const steps = [
    ["06:00", "Forecast", "Every reporting sensor site gets a risk score for the next 24 hours, from past data only"],
    ["10", "Rank", "The 10 riskiest sites become the crew alert list (about 3% of sites). Each site is one fixed place, under about one transformer [3], so a crew can always find it."],
    ["Day", "Act", "Crews inspect or wait nearby, so an outage can be shortened or avoided"],
  ];
  steps.forEach(([b, head, body], i) => {
    const y = 2.0 + i * 1.5;
    badge(s, 0.6, y, 0.9, b, i === 1 ? GOLD : RED, i === 1 ? INK : CARD, b.length > 3 ? 14 : 18, `step_${i}`);
    text(s, head, { x: 1.75, y: y + 0.02, w: 4.6, h: 0.35, fontSize: 18, bold: true });
    text(s, body, { x: 1.75, y: y + 0.4, w: 4.6, h: 1.05, fontSize: 14, color: MUTED });
  });
  // cost matrix
  text(s, "What a mistake costs (our assumption, from evidence)", { x: 6.9, y: 1.95, w: 5.8, h: 0.35, fontSize: 16, bold: true });
  const gx = 8.35, gy = 2.75, cw = 2.15, ch = 1.0;
  text(s, "Outage", { x: gx, y: gy - 0.38, w: cw, h: 0.3, fontSize: 13, bold: true, align: "center", color: MUTED });
  text(s, "No outage", { x: gx + cw + 0.1, y: gy - 0.38, w: cw, h: 0.3, fontSize: 13, bold: true, align: "center", color: MUTED });
  text(s, "Alerted", { x: 6.9, y: gy + 0.45, w: 1.35, h: 0.3, fontSize: 13, bold: true, color: MUTED });
  text(s, "Not alerted", { x: 6.9, y: gy + ch + 0.1 + 0.45, w: 1.35, h: 0.3, fontSize: 13, bold: true, color: MUTED });
  const cells = [
    [0, 0, "Crew nearby", "cost 0 (assumed)", CARD, INK],
    [1, 0, "Wasted visit", "cost 1", "F3EBDA", INK],
    [0, 1, "Missed outage", "cost 10", RED, CARD],
    [1, 1, "Nothing to do", "cost 0", CARD, INK],
  ];
  cells.forEach(([c, r, head, sub, fill, ink], i) => {
    const x = gx + c * (cw + 0.1), y = gy + r * (ch + 0.1);
    card(s, x, y, cw, ch, `cell_${i}`, fill);
    text(s, head, { x: x + 0.15, y: y + 0.25, w: cw - 0.3, h: 0.35, fontSize: 15, bold: true, color: ink, align: "center" });
    text(s, sub, { x: x + 0.15, y: y + 0.65, w: cw - 0.3, h: 0.35, fontSize: 13, color: ink, align: "center" });
  });
  text(s, "Why 10 : 1? Our assumptions", { x: 6.9, y: 4.98, w: 5.8, h: 0.32, fontSize: 14, bold: true });
  s.addText([
    ["A wasted visit = 1: ", "one crew trip is our unit, since no ECG cost data is public."],
    ["A missed outage = 10: ", "it hits ~230 customers under one transformer [4]; households value reliable power at ~7% of income [1]; firms lose ~10% productivity, and generators don't make up the loss [2]."],
    ["A caught outage = 0: ", "we assume the crew handles it (optimistic, so savings are an upper bound)."],
    ["Same costs at every site and every hour of outage: ", "a simplification. We test 5:1 and 20:1: the models are cheaper at all three ratios."],
  ].flatMap(([h, b], k, arr) => [
    { text: h, options: { bold: true, color: INK } },
    { text: b, options: { color: MUTED, breakLine: k < arr.length - 1 } },
  ]), { x: 6.9, y: 5.32, w: 5.8, h: 1.6, fontSize: 11, paraSpaceAfter: 3, isTextBox: true, margin: 0, valign: "top" });
  text(s, "[1] Amoah, Ferrini & Schaafsma, Energy Policy 135 (2019) · [2] Abeberese, Ackah & Asuming, World Bank Econ. Rev. 35(1) (2021) · " +
          "[3] Klugman et al., IPSN 2021 · [4] nLine (2023, 2024): 8,535 transformers, ~2 M customers",
       { x: 0.6, y: 6.98, w: 9.7, h: 0.42, fontSize: 9, color: MUTED });
  notes(s, P.henry, "1 minute",
    "Our user is a maintenance planner at the Electricity Company of Ghana. Every morning at 6 they decide where to send a limited number of crews. " +
    "We assume they can act on 10 sites a day. On a typical day about 350 sites report and around 20 of them have an outage, so the list has to be selective. And each site on the list is a real place: two or three sensors under roughly one transformer, at one fixed location that has not moved since 2018, so a crew can always find it. The public data has no transformer or feeder numbers, so the list gives the site and its district. Ten to one is an assumption, so here is what it rests on. A wasted visit is our unit: one crew trip. A missed outage counts ten because it hits about 230 customers at once, households value reliable power at about 7% of their income, and firms lose around 10% of productivity, which generators don't recover. We also assume a caught outage costs nothing, which is optimistic, and that every site and every outage costs the same, which is a simplification. Because the ratio is a judgement, we also test five to one and twenty to one, and the models are cheaper at all three. With a fixed list of 10, the ratio doesn't change who is alerted; it changes how much a model saves.");
}

// ===================== 4. ML task =====================
{
  const s = slide("The task: one yes/no question per site, per day", "Will a new outage of 60+ minutes start in the next 24 hours?", "Problem");
  // timeline
  const y0 = 2.35, x0 = 0.6, x1 = 12.7, cut = 6.2;
  s.addShape(pres.shapes.RECTANGLE, { x: x0, y: y0, w: cut - x0, h: 0.55, fill: { color: "F3EBDA" }, line: { color: "F3EBDA" }, objectName: "past" });
  s.addShape(pres.shapes.RECTANGLE, { x: cut, y: y0, w: x1 - cut, h: 0.55, fill: { color: CARD }, line: { color: EDGE }, objectName: "future" });
  text(s, "Past: features (outages, district activity, voltage, sensor coverage, calendar)", { x: x0 + 0.15, y: y0 + 0.12, w: cut - x0 - 0.3, h: 0.32, fontSize: 13 });
  text(s, "Next 24 h: does an outage of 60+ minutes start?  →  label y = 1 / 0", { x: cut + 0.15, y: y0 + 0.12, w: x1 - cut - 0.3, h: 0.32, fontSize: 13, bold: true });
  s.addShape(pres.shapes.LINE, { x: cut, y: y0 - 0.35, w: 0, h: 1.25, line: { color: RED, width: 3 }, objectName: "cutoff" });
  text(s, "06:00 prediction", { x: cut - 1.0, y: y0 - 0.68, w: 2.0, h: 0.3, fontSize: 13, bold: true, color: RED, align: "center" });
  const cards = [
    ["Why a site, not a sensor?", "One sensor off is usually a customer unplugging it: 23% of device-days. All sensors at a site off: 8.3%. So a site outage = all its (2+) sensors unpowered."],
    ["Why not accuracy?", "Only 8.5% of site-days have an outage, so always saying 'no outage' is 91.5% accurate and useless. We use PR-AUC, recall and precision at 10 alerts, and calibration."],
    ["The baseline to beat", "Persistence: rank sites by their long outages in the past 7 days. A model is only worth it if it beats this free rule."],
  ];
  cards.forEach(([h, b], i) => {
    const x = 0.6 + i * 4.1;
    card(s, x, 3.55, 3.85, 2.95, `why_${i}`);
    text(s, h, { x: x + 0.25, y: 3.75, w: 3.35, h: 0.4, fontSize: 17, bold: true, color: i === 2 ? RED : INK });
    text(s, b, { x: x + 0.25, y: 4.25, w: 3.35, h: 2.1, fontSize: 14, color: MUTED });
  });
  footnote(s, `414,865 labelled site-days, 2019–2023 · 31 features · site-days with < 80% of the window observed are dropped`);
  notes(s, P.henry, "1 minute",
    "This is the machine learning task. At 6 a.m. on each day, for each sensor site, we ask one yes-or-no question: will a new outage of at least 60 minutes start in the next 24 hours? " +
    "Everything left of the red line is allowed as input; nothing after 6 a.m. is. " +
    "Three choices matter. First, we predict per site, not per sensor, because a single sensor going dark is mostly someone unplugging it. " +
    "Second, outages are rare, about 8.5% of site-days, so accuracy is meaningless; we judge models by how many outages they catch with 10 alerts, and by PR-AUC. " +
    "Third, every model must beat a free rule: rank sites by their recent outages. Isaac will now show you the data behind this.");
}

// ===================== 5. Data =====================
pres.addSection({ title: "Data and validation" });
{
  const s = slide("From 909 million sensor readings to one table", "nLine GridWatch, Accra and nearby towns, July 2018 – December 2023", "Data and validation");
  const flow = [
    ["Raw readings", "909 M readings\n1,966 devices\n259 GB of CSV"],
    ["Clean", "duplicates removed\nfirmware gaps found\n6.5 GB Parquet"],
    ["Site outages", "all 2+ sensors off\n99,009 events\n447 sites"],
    ["Daily label", "60+ min in 24 h\n≥ 80% observed\n8.5% positive"],
    ["Features", "31 per site-day\nonly data before 06:00\n414,865 rows"],
  ];
  const w = 2.2, gap = 0.27;
  flow.forEach(([h, b], i) => {
    const x = 0.6 + i * (w + gap);
    card(s, x, 2.0, w, 1.75, `flow_${i}`, i === 4 ? RED : CARD);
    text(s, h, { x: x + 0.15, y: 2.15, w: w - 0.3, h: 0.4, fontSize: 17, bold: true, color: i === 4 ? CARD : INK });
    text(s, b, { x: x + 0.15, y: 2.62, w: w - 0.3, h: 1.4, fontSize: 13, color: i === 4 ? CARD : MUTED });
    if (i < 4) text(s, "→", { x: x + w - 0.02, y: 2.85, w: gap + 0.04, h: 0.4, fontSize: 18, bold: true, color: RED, align: "center" });
  });
  const facts = [
    ["88%", "when a sensor loses power, another sensor at the same site usually still has it", "so we label sites, not sensors"],
    ["24%", "of site-days dropped for poor coverage, unevenly (Swedru 74%)", "small districts are noisy"],
    ["Firmware 26", "sensors went silent instead of reporting outages (25 sites, to 2020)", "outage counts are a lower bound"],
  ];
  facts.forEach(([big, mid, small], i) => {
    const x = 0.6 + i * 4.1;
    text(s, big, { x, y: 4.25, w: 3.85, h: 0.6, fontSize: 30, bold: true, color: RED, fontFace: THEME.headFontFace });
    text(s, mid, { x, y: 4.9, w: 3.85, h: 0.6, fontSize: 14 });
    text(s, small, { x, y: 5.55, w: 3.85, h: 0.35, fontSize: 13, italic: true, color: MUTED });
  });
  footnote(s, "Data: nLine GridWatch (CC BY-NC 4.0) · 21 districts · pipeline and checks: B's technical report, QC log QC-01 to QC-12");
  notes(s, P.isaac, "1 minute 15",
    "Thank you, Henry. Our data come from nLine's GridWatch: small sensors plugged in at homes and businesses that report whether they have power. " +
    "We processed 909 million readings from almost 2,000 devices, 2018 to 2023, about 260 gigabytes. " +
    "The pipeline goes left to right: clean the files, decide when a whole site is out, build the daily label, then compute 31 features using only data from before 6 a.m. " +
    "Three findings shaped the project. When one sensor goes dark, another at the same site still has power nearly 9 times in 10. That's usually someone unplugging it, so we only count an outage when the whole site goes dark. " +
    "We drop site-days with poor coverage, which removes 24% of them, unevenly by district. " +
    "And one firmware version stopped reporting instead of recording an outage, so our outage counts are a lower bound.");
}

// ===================== 6. How we tested =====================
{
  const s = slide("How we tested the models", "Every model gets the same data, the same time split and the same scoring", "Data and validation");
  text(s, "1  Learn from the past, test on the future", { x: 0.6, y: 1.95, w: 6.2, h: 0.4, fontSize: 18, bold: true });
  const parts = [["Train", "train", "fit the models"], ["Validate", "val", "pick settings"], ["Test", "test", "used once, at the end"]];
  parts.forEach(([name, k, role], i) => {
    const r = splits[k], x = 0.6 + i * 2.1;
    card(s, x, 2.5, 1.9, 1.85, `split_${name}`, k === "test" ? RED : CARD);
    const ink = k === "test" ? CARD : INK, mut = k === "test" ? CARD : MUTED;
    text(s, name, { x: x + 0.15, y: 2.6, w: 1.6, h: 0.35, fontSize: 16, bold: true, color: ink });
    const yrs = r.from.slice(0, 4) === r.to.slice(0, 4) ? r.from.slice(0, 4) : `${r.from.slice(0, 4)}–${r.to.slice(0, 4)}`;
    text(s, yrs, { x: x + 0.15, y: 2.95, w: 1.6, h: 0.3, fontSize: 13, color: mut });
    text(s, `${num(r.rows).toLocaleString("en-US")} site-days`, { x: x + 0.15, y: 3.3, w: 1.6, h: 0.3, fontSize: 13, color: ink });
    text(s, `${pct(num(r.pos_rate), 1)} outage days`, { x: x + 0.15, y: 3.55, w: 1.6, h: 0.3, fontSize: 13, color: ink });
    text(s, role, { x: x + 0.15, y: 3.85, w: 1.6, h: 0.3, fontSize: 12, italic: true, color: mut });
  });
  s.addText([
    { text: "A 24-hour gap between splits, so no label window crosses a boundary", options: { bullet: { indent: 14 }, breakLine: true } },
    { text: "Features use only data from before 06:00 (an automatic leakage test passes)", options: { bullet: { indent: 14 }, breakLine: true } },
    { text: "Filling gaps and scaling are learned on train only", options: { bullet: { indent: 14 }, breakLine: true } },
    { text: "Rows on the same day move together, so uncertainty comes from resampling whole days", options: { bullet: { indent: 14 } } },
  ], { x: 0.6, y: 4.5, w: 6.2, h: 2.2, fontSize: 14, color: INK, paraSpaceAfter: 6, isTextBox: true, margin: 0, valign: "top" });

  text(s, "2  Five contenders", { x: 7.3, y: 1.95, w: 5.4, h: 0.4, fontSize: 18, bold: true });
  const desc = {
    persistence_prev_day: "Alert if the site had a long outage yesterday",
    persistence_recent: "Rank sites by long outages in the past 7 days",
    logreg: "Weighted sum of the 31 features, as a probability",
    rf: "400 decision trees, averaged",
    lgbm: "Trees added one by one, each fixing the last",
  };
  ["persistence_prev_day", "persistence_recent", "logreg", "rf", "lgbm"].forEach((m, i) => {
    const y = 2.5 + i * 0.66;
    s.addShape(pres.shapes.OVAL, { x: 7.3, y: y + 0.08, w: 0.22, h: 0.22, fill: { color: COLOR[m] }, line: { color: COLOR[m] }, objectName: `dot_${m}` });
    text(s, LABEL[m], { x: 7.7, y, w: 5.0, h: 0.3, fontSize: 15, bold: true });
    text(s, desc[m], { x: 7.7, y: y + 0.3, w: 5.0, h: 0.3, fontSize: 13, color: MUTED });
  });
  card(s, 7.3, 5.95, 5.4, 0.8, "scoring");
  text(s, [{ text: "3  Scored by: ", options: { bold: true } },
           { text: "outages caught with 10 alerts a day, plus PR-AUC for the whole ranking" }],
       { x: 7.5, y: 6.05, w: 5.0, h: 0.6, fontSize: 14, valign: "middle" });
  notes(s, P.isaac, "1 minute 15",
    "This is how we kept the comparison honest. Time only moves forward: models learn from 2019 to 2021, we choose their settings on 2022, " +
    "and 2023 was locked away and scored exactly once, at the very end, with a guard in the code that refuses a second run. " +
    "There is a one-day gap between the periods, every feature uses only data from before 6 a.m., and an automated test checks that. " +
    "On the right are the five contenders: two free rules and three learned models. Every one gets the same rows and the same scoring. " +
    "Elise will now show you the models and what they achieved.");
}

// ===================== 7. Models =====================
pres.addSection({ title: "Models and results" });
{
  const s = slide("Three models, from simple to flexible", "Each tuned on 2022; the setting that caught the most outages with 10 alerts won", "Models and results");
  const models = [
    ["logreg", "Logistic regression", "Strong regularisation (C = 0.0003); no class weights, so its scores stay honest probabilities; skewed counts log-transformed"],
    ["rf", "Random forest", "400 shallow trees (depth 6, at least 20 rows per leaf), so the trees cannot memorise single sites"],
    ["lgbm", "LightGBM", "200 small boosted trees (7 leaves, at least 50 rows per leaf); the most flexible, so the most data-hungry"],
  ];
  models.forEach(([m, h, b], i) => {
    const y = 1.95 + i * 1.55;
    card(s, 0.6, y, 5.6, 1.4, `model_${m}`);
    s.addShape(pres.shapes.OVAL, { x: 0.85, y: y + 0.25, w: 0.3, h: 0.3, fill: { color: COLOR[m] }, line: { color: COLOR[m] }, objectName: `mdot_${m}` });
    text(s, h, { x: 1.3, y: y + 0.18, w: 4.7, h: 0.4, fontSize: 17, bold: true });
    text(s, b, { x: 1.3, y: y + 0.58, w: 4.7, h: 0.8, fontSize: 13, color: MUTED });
  });
  card(s, 6.6, 1.95, 6.1, 4.5, "lc_card");
  s.addImage({ path: path.join(FIG, "models", "learning_curve_val.png"), x: 6.75, y: 2.1, w: 5.8, h: 2.45 });
  text(s, "More data, better ranking", { x: 6.85, y: 4.7, w: 5.6, h: 0.35, fontSize: 16, bold: true });
  text(s, "With a quarter of the 2021 sites (the size of our first dataset), logistic regression and random forest already beat the rule; LightGBM needed more data. The bigger, newer dataset is what turned 'no clear gain' into a gain.",
       { x: 6.85, y: 5.08, w: 5.6, h: 1.3, fontSize: 13, color: MUTED });
  notes(s, P.elise, "1 minute",
    "Thank you, Isaac. We trained three models, from simple to flexible. Logistic regression is a weighted sum of the features; we kept it strongly regularised " +
    "and did not re-weight the classes, so its scores stay honest probabilities. Random forest averages 400 shallow trees; LightGBM adds small trees one at a time. " +
    "We kept the trees small on purpose: on our first, smaller dataset the flexible models memorised the training years. " +
    "Each model was tuned on 2022 by one rule: which setting catches the most outages with 10 alerts. " +
    "The chart on the right is our learning curve: with more training data the ranking improves, and LightGBM benefits most.");
}

// ===================== 8. Results =====================
{
  const s = slide(allBeat ? "Every model beats the simple rule on 2023" : "Results on the 2023 test",
                  "Chart: share of outages caught by crew budget (2022). Right: the final 2023 test, scored once", "Models and results");
  const ks = [...new Set(byK.map((r) => num(r.k)))].sort((a, b) => a - b);
  const order = ["logreg", "rf", "lgbm", "persistence_recent", "persistence_prev_day"].filter((m) => byK.some((r) => r.model === m));
  s.addChart(pres.charts.LINE, order.map((m) => ({
    name: LABEL[m], labels: ks.map(String),
    values: ks.map((k) => num(byK.find((r) => r.model === m && num(r.k) === k).recall)),
  })), {
    x: 0.6, y: 1.85, w: 7.6, h: 4.95, objectName: "recall_by_budget", ...chartText,
    chartColors: order.map((m) => COLOR[m]), lineSize: 2, lineDataSymbol: "none",
    showLegend: true, legendPos: "b",
    catAxisTitle: "Alerts per day", showCatAxisTitle: true, catAxisTitleFontSize: 12, catAxisTitleColor: MUTED,
    valAxisTitle: "Share of outages caught", showValAxisTitle: true, valAxisTitleFontSize: 12, valAxisTitleColor: MUTED,
    catLabelFormatCode: "0", valAxisLabelFormatCode: "0%", valAxisMinVal: 0,
    valAxisMaxVal: Math.ceil(Math.max(...byK.map((r) => num(r.recall))) * 10) / 10, catAxisLabelFrequency: 5,
  });
  const d = interval(T(best).recall_at_10_vs_baseline);
  const stat = (y, big, label, sub, name) => {
    card(s, 8.6, y, 4.1, 1.55, name);
    text(s, big, { x: 8.8, y: y + 0.1, w: 3.8, h: 0.65, fontSize: 32, bold: true, fontFace: THEME.headFontFace });
    text(s, label, { x: 8.8, y: y + 0.75, w: 3.8, h: 0.35, fontSize: 13 });
    text(s, sub, { x: 8.8, y: y + 1.08, w: 3.8, h: 0.35, fontSize: 11, color: MUTED });
  };
  stat(1.85, pct(num(T(best).recall_at_10)), "of outages caught with 10 alerts a day (2023)",
       `${LABEL[best]}; recent-outages rule: ${pct(num(rule.recall_at_10))}`, "stat_recall");
  stat(3.55, `${sgn(100 * d.pt)} pts`, "better than the rule (95% CI above 0)",
       `95% CI ${sgn(100 * d.lo)} to ${sgn(100 * d.hi)} pts; all three models beat it`, "stat_diff");
  stat(5.25, `${hits(T(best))} in 10`, "alerts hit a real outage (2023)",
       `rule: ${hits(rule)} in 10; random pick: ${(num(splits.test.pos_rate) * 10).toFixed(1)} in 10`, "stat_hits");
  notes(s, P.elise, "1 minute 15",
    "Here is the result. The chart shows, for every crew budget, the share of outages each method would have warned about in 2022, the year we used for choices. " +
    `The cards on the right are the real exam: 2023, scored once. With 10 alerts a day, ${LABEL[best]} catches ${pct(num(T(best).recall_at_10))} of outages, ` +
    `against ${pct(num(rule.recall_at_10))} for the recent-outages rule, and the 95% interval is above zero for all three models. ` +
    `Put simply: of every 10 sites we flag, about ${hits(T(best))} really have an outage, against ${hits(rule)} for the rule and under 1 for a random pick. ` +
    "The three models are tied with each other; even the simplest gets most of the gain. " +
    "Honestly, the gain is modest, and most outages are still missed. We come back to that.");
}

// ===================== 8b. What 10 alerts a day look like (false positives vs false negatives) =====================
{
  // A typical 2023 test day, from the test tables: sites and outages per day, and the best model's hits.
  const tDays = (new Date(splits.test.to) - new Date(splits.test.from)) / 86400000 + 1;
  const sitesDay = num(splits.test.rows) / tDays, posDay = num(splits.test.positives) / tDays;
  const tp = num(T(best).precision_at_10) * 10, fp = 10 - tp, fn = posDay - tp, tn = sitesDay - tp - fp - fn;
  const tpRule = num(rule.precision_at_10) * 10, randomHits = num(splits.test.pos_rate) * 10;
  const s = slide("What 10 alerts a day look like",
                  `A typical 2023 day for ${LABEL[best].toLowerCase()}: about ${Math.round(sitesDay)} sites scored, ${Math.round(posDay)} outages, 10 alerts`,
                  "Models and results");
  // 2 x 2 grid of daily counts
  const gx = 2.35, gy = 2.35, cw = 2.45, ch = 1.6;
  text(s, "Outage", { x: gx, y: gy - 0.4, w: cw, h: 0.3, fontSize: 14, bold: true, align: "center", color: MUTED });
  text(s, "No outage", { x: gx + cw + 0.12, y: gy - 0.4, w: cw, h: 0.3, fontSize: 14, bold: true, align: "center", color: MUTED });
  text(s, "Alerted\n(top 10)", { x: 0.6, y: gy + 0.5, w: 1.6, h: 0.6, fontSize: 14, bold: true, color: MUTED });
  text(s, "Not alerted", { x: 0.6, y: gy + ch + 0.12 + 0.6, w: 1.6, h: 0.4, fontSize: 14, bold: true, color: MUTED });
  const cells = [
    [0, 0, tp.toFixed(1), "true positives", "crew is nearby · cost 0", CARD, INK, GREEN],
    [1, 0, fp.toFixed(1), "false positives", "wasted visits · cost 1 each", "F3EBDA", INK, INK],
    [0, 1, fn.toFixed(1), "false negatives", "missed outages · cost 10 each", RED, CARD, CARD],
    [1, 1, `~${Math.round(tn)}`, "true negatives", "correctly left alone", CARD, INK, INK],
  ];
  cells.forEach(([c, r, big, label, sub, fill, ink, bigInk], i) => {
    const x = gx + c * (cw + 0.12), y = gy + r * (ch + 0.12);
    card(s, x, y, cw, ch, `cm_${i}`, fill);
    text(s, big, { x: x + 0.15, y: y + 0.15, w: cw - 0.3, h: 0.65, fontSize: 32, bold: true, color: bigInk, align: "center", fontFace: THEME.headFontFace });
    text(s, label, { x: x + 0.15, y: y + 0.82, w: cw - 0.3, h: 0.3, fontSize: 14, bold: true, color: ink, align: "center" });
    text(s, sub, { x: x + 0.15, y: y + 1.13, w: cw - 0.3, h: 0.3, fontSize: 12, color: ink, align: "center" });
  });
  text(s, `Cost of the day at 10 : 1:  ${fn.toFixed(1)} × 10 + ${fp.toFixed(1)} × 1 ≈ ${Math.round(10 * fn + fp)}  (test table: ${cost10(best).toFixed(0)})`,
       { x: 0.6, y: 5.95, w: 7.3, h: 0.35, fontSize: 13, color: MUTED });
  // how they compare
  const pts = [
    ["Missed outages dominate the cost", `About ${Math.round(posDay)} outages, but only 10 crews: even a perfect list would miss about ${Math.round(posDay - 10)} a day. Most of the cost is set by the crew budget, not the model.`],
    ["False alarms are frequent, but cheap", `About ${Math.round(fp)} of the 10 alerts find no outage. Still far better than chance: 10 random sites would hit ${randomHits.toFixed(1)}.`],
    ["Each extra correct alert is worth 11", `It removes a wasted visit (1) and a missed outage (10). ${LABEL[best]} gets about ${(saving(10, best) / 11).toFixed(2)} more a day than the rule: × 11 ≈ ${saving(10, best).toFixed(1)} saved a day.`],
  ];
  pts.forEach(([h, b], i) => {
    const y = 1.95 + i * 1.5;
    card(s, 8.3, y, 4.4, 1.35, `cmp_${i}`);
    text(s, h, { x: 8.5, y: y + 0.12, w: 4.0, h: 0.35, fontSize: 15, bold: true, color: RED });
    text(s, b, { x: 8.5, y: y + 0.5, w: 4.0, h: 0.8, fontSize: 12, color: MUTED });
  });
  footnote(s, "Daily averages over the 2023 test year (363 days), best model; costs per day with c(FP) = 1, c(FN) = 10. Source: report/tables/models/");
  notes(s, P.elise, "45 seconds",
    "Before we put money on it, here is what those 10 alerts look like on a typical day in 2023. " +
    `About ${Math.round(sitesDay)} sites are scored and about ${Math.round(posDay)} have an outage. Of our 10 alerts, about ${tp.toFixed(0)} hit a real outage: those are the true positives, where a crew is already nearby. ` +
    `The other ${fp.toFixed(0)} or so are false positives, wasted visits, which cost one unit each. The roughly ${Math.round(fn)} outages we did not flag are false negatives, and each costs ten. ` +
    "So missed outages dominate the bill, mostly because 10 crews cannot cover " + Math.round(posDay) + " outages: that limit is set by the budget, not the model. " +
    "The model's job is to make the 10 count. Every extra correct alert is worth eleven units, because it removes a wasted visit and a missed outage at the same time. " +
    "That is exactly where the saving on the next slide comes from.");
}

// ===================== 9. Cost and calibration =====================
{
  const s = slide("What it saves, and can the % be trusted?", "Each bar = how much cheaper the model is than the simple rule, per day (2023). 0 = no better than the rule", "Models and results");
  const ratios = [5, 10, 20];
  s.addChart(pres.charts.BAR, LEARNED.map((m) => ({ name: LABEL[m], labels: ratios.map((r) => `A miss costs ${r}`), values: ratios.map((r) => saving(r, m)) })), {
    x: 0.6, y: 1.9, w: 7.4, h: 4.85, objectName: "cost_saving", barDir: "col", barGrouping: "clustered", barGapWidthPct: 60,
    ...chartText, chartColors: LEARNED.map((m) => COLOR[m]), showLegend: true, legendPos: "b",
    showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "0.0", valAxisMinVal: 0,
    valAxisTitle: "Cost saved per day vs the rule", showValAxisTitle: true, valAxisTitleFontSize: 12, valAxisTitleColor: MUTED, valAxisLabelFormatCode: "0",
  });
  const stat = (y, big, label, sub, name) => {
    card(s, 8.4, y, 4.3, 1.55, name);
    text(s, big, { x: 8.6, y: y + 0.1, w: 4.0, h: 0.65, fontSize: 30, bold: true, fontFace: THEME.headFontFace });
    text(s, label, { x: 8.6, y: y + 0.75, w: 4.0, h: 0.35, fontSize: 13 });
    text(s, sub, { x: 8.6, y: y + 1.08, w: 4.0, h: 0.35, fontSize: 11, color: MUTED });
  };
  stat(1.9, `1 every ${Math.round(1 / extraHitsPerDay)} days`, "extra outage caught, with the same 10 crews",
       `${LABEL[best]} vs the rule, 2023`, "stat_extra");
  stat(3.6, `${noAlerts10.toFixed(0)} → ${cost10("persistence_recent").toFixed(0)} → ${cost10(best).toFixed(0)}`, "daily cost: no alerts → rule → model",
       "when a miss costs 10; every saving's 95% CI is above 0", "stat_cost");
  const eces = LEARNED.map((m) => num(T(m).ece));
  stat(5.3, `${Math.min(...eces).toFixed(3)}–${Math.max(...eces).toFixed(3)}`, "calibration error on 2023 (0 = perfect)",
       "a 5% score means about a 5% chance, at monitored sites", "stat_ece");
  notes(s, P.elise, "45 seconds",
    "What does that gain mean in practice? We give every mistake a cost: a wasted visit costs 1, a missed outage costs 5, 10 or 20, because we do not know the true price. " +
    "We add up those costs for each day. Each bar is the rule's daily cost minus the model's, so zero would mean no better than the rule. " +
    "Every bar is above zero: every model is cheaper than the rule, however we price a miss, and every interval is above zero. " +
    `Put plainly, with the same 10 crews the best model catches one extra outage about every ${Math.round(1 / extraHitsPerDay)} days. ` +
    "And the probabilities can be trusted: on 2023, when the model says 5%, it happens about 5% of the time. " +
    "That is why our app can show risk as a percentage. Micheal will now show whether neural networks do better.");
}

// ===================== 10. Neural networks =====================
{
  const s = slide("Neural networks: more complex, not better", "Micheal's experiments on the same data · 2023, exploratory (see note)", "Models and results");
  const nn = [["GRU", 0.1740], ["LSTM", 0.1723], ["MLP (chosen on 2022)", 0.1688], ["CNN", 0.1655],
              ["Logistic regression", 0.1658], ["Rule: 7-day outage count", 0.1299], ["Rule: outage yesterday", 0.0944]];
  s.addChart(pres.charts.BAR, [{ name: "Test PR-AUC", labels: nn.map((r) => r[0]), values: nn.map((r) => r[1]) }], {
    x: 0.6, y: 1.9, w: 6.8, h: 4.6, objectName: "nn_ap", barDir: "bar", barGapWidthPct: 45, ...chartText,
    chartColors: [DARK], showLegend: false, showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "0.000",
    valAxisMinVal: 0, valAxisMaxVal: 0.2, valAxisLabelFormatCode: "0.00", catAxisOrientation: "maxMin",
    valAxisTitle: "PR-AUC on his 2023 rows (random = 0.08)", showValAxisTitle: true, valAxisTitleFontSize: 12, valAxisTitleColor: MUTED,
  });
  const finds = [
    ["Complexity did not help", "GRU, LSTM, CNN and MLP are within 0.01 of each other and of logistic regression; GRU vs MLP +0.005, 95% CI includes 0"],
    ["More history helped", "Training on 2019–21 instead of 2019–20: +0.014 PR-AUC [+0.006, +0.023], as in our learning curve"],
    ["Longer windows help, at a price", "14 days of history beats 3 (+0.009), but keeps only 37% of rows at poorly covered sites"],
    ["Pretrained forecasters did not help", "Chronos (zero-shot) did no better than a simple average of recent outage minutes"],
  ];
  finds.forEach(([h, b], i) => {
    const y = 1.85 + i * 1.22;
    text(s, h, { x: 7.8, y, w: 4.9, h: 0.35, fontSize: 16, bold: true, color: i === 0 ? RED : INK });
    text(s, b, { x: 7.8, y: y + 0.36, w: 4.9, h: 0.75, fontSize: 13, color: MUTED });
  });
  footnote(s, "Not comparable to slide 8: 116,153 of 125,984 test rows (sequences need 3+ days), test opened before selection was frozen. Source: Micheal's handover report.");
  notes(s, P.micheal, "1 minute 15",
    "Thank you, Elise. I tested whether neural networks do better: a multilayer perceptron, recurrent GRU and LSTM networks that read several days of history, a 1D convolutional network, " +
    "and pretrained time-series models called Chronos. " +
    "The answer is no. All four networks land within about one hundredth of each other and of logistic regression, and the differences are inside the noise. " +
    "Two findings agree with Elise's: more years of training data help, and recent outage history carries most of the signal. " +
    "Longer windows help a little, but they force us to drop sites with patchy sensors, which matters for fairness. " +
    "One caveat: my test rows and alert budget differ from the main table, and the test year was opened early, so treat these 2023 numbers as exploratory.");
}

// ===================== 11. Fairness =====================
pres.addSection({ title: "Limits and ethics" });
{
  const s = slide("Not every district is served equally", "Share of each district's outages on the alert list, 2022 (districts with 300+ outages)", "Limits and ethics");
  const rows = [...new Set(byDist.map((r) => r.district))]
    .map((d) => {
      const g = (m) => byDist.find((r) => r.model === m && r.district === d);
      return g("lgbm") && g("persistence_recent") ? { d, n: num(g("lgbm").outages), m: num(g("lgbm").recall_at_budget), b: num(g("persistence_recent").recall_at_budget) } : null;
    })
    .filter((r) => r && r.n >= 300 && r.d !== "Makola")
    .sort((a, b) => (b.m - b.b) - (a.m - a.b));
  s.addChart(pres.charts.BAR, [
    { name: "LightGBM", labels: rows.map((r) => r.d), values: rows.map((r) => r.m) },
    { name: "Rule: recent outages", labels: rows.map((r) => r.d), values: rows.map((r) => r.b) },
  ], {
    x: 0.6, y: 1.85, w: 7.2, h: 4.95, objectName: "district_recall", barDir: "bar", barGrouping: "clustered", barGapWidthPct: 50,
    ...chartText, catAxisLabelFontSize: 11, chartColors: [COLOR.lgbm, COLOR.persistence_recent], showLegend: true, legendPos: "b",
    valAxisMinVal: 0, valAxisLabelFormatCode: "0%", catAxisOrientation: "maxMin",
  });
  const mk = byDist.find((r) => r.model === "lgbm" && r.district === "Makola");
  const pts = [
    ["Helps most", `Mampong (11% vs 6%); Makola, not drawn, ${pct(num(mk.recall_at_budget))} vs 45%`, GREEN],
    ["Worse than the rule", "Legon, Kwabenya, Kasoa South and Teshie: the model alerts fewer of their outages", RED],
    ["Coverage gap", "24% of site-days are dropped for weak coverage, up to 74% in Swedru; sequence models drop more", INK],
    ["What we did", "The app names weak districts and says 'lean on local knowledge'; our classical models score every reporting site", TEAL],
  ];
  pts.forEach(([h, b, c], i) => {
    const y = 1.9 + i * 1.22;
    text(s, h, { x: 8.2, y, w: 4.5, h: 0.35, fontSize: 16, bold: true, color: c });
    text(s, b, { x: 8.2, y: y + 0.36, w: 4.5, h: 0.8, fontSize: 13, color: MUTED });
  });
  notes(s, P.micheal, "1 minute",
    "A model that is better on average can still be worse for some people. Here is the share of each district's outages that reached the alert list, model in green, rule in gold. " +
    "The model helps most in Mampong and Makola, where outages follow a pattern. But in Legon, Kwabenya, Kasoa South and Teshie it catches fewer outages than the simple rule. " +
    "There is also a coverage gap: districts with fewer working sensors lose more days from the data, so they are under-represented. " +
    "We did not hide this. The app names the weak districts and tells the planner to lean on local knowledge there, and our classical models score every reporting site, even poorly covered ones. " +
    "District differences here are about the grid and sensor coverage; we have no income data, so we make no claim about income groups.");
}

// ===================== 12. Limitations & ethics =====================
{
  const s = slide("Limits and responsible use", "What the model cannot do, and how we protect people", "Limits and ethics");
  const items = [
    ["9 in 10 outages missed", `${pct(1 - num(T(best).recall_at_10))} of outages are not on a list of 10 a day: most give no warning sign in the data`, RED],
    ["Counts are a lower bound", "Sensors can go silent during an outage; 7–15% of long outages end in a data gap", INK],
    ["Not a random sample", "Sites were placed for an impact study and cover about 5% of Accra's transformers", INK],
    ["The world shifts", "Voltage rose from about 220 V to 230 V after 2020; outages peak March–May; monitor and retrain yearly", INK],
    ["Privacy", "A site may be someone's home: the app shows districts and site IDs only, never coordinates; no personal data to AI tools", TEAL],
    ["Use and licence", "Decision support for crews, never to decide who gets power; data CC BY-NC 4.0, use under Ghana's Data Protection Act 2012", TEAL],
  ];
  items.forEach(([h, b, c], i) => {
    const col = i % 3, row = Math.floor(i / 3), x = 0.6 + col * 4.1, y = 1.95 + row * 2.4;
    card(s, x, y, 3.85, 2.15, `limit_${i}`);
    text(s, h, { x: x + 0.25, y: y + 0.2, w: 3.35, h: 0.4, fontSize: 17, bold: true, color: c });
    text(s, b, { x: x + 0.25, y: y + 0.68, w: 3.35, h: 1.4, fontSize: 13, color: MUTED });
  });
  notes(s, P.micheal, "1 minute",
    "Our honest limits. First and biggest: about 9 in 10 outages are not on the list, because most outages give no warning in these data. " +
    "Second, our outage counts are a lower bound, because sensors sometimes go silent during an outage. Third, the sites were placed for an impact study, so they are not a random sample of the grid. " +
    "Fourth, the grid changes over time, so a deployed model must be monitored and retrained. " +
    "On ethics: a sensor site may be a participant's home, so the app shows districts and site IDs only, never locations, and no personal data went to any AI tool. " +
    "The tool supports crew planning; it must never be used to decide who receives power. Elise will now show you the app.");
}

// ===================== 13. Demo =====================
pres.addSection({ title: "Demo and close" });
{
  const s = slide("Live demo: one morning in Accra", "The planner's app (Streamlit), replaying days the model never trained on", "Demo and close");
  const steps = [
    ["Pick a date and a district", "the forecast is made at 06:00 for the next 24 hours"],
    ["Read the risk and the crew list", "risk level, chance of an outage, and which of today's 10 alerts fall here"],
    ["Check how reliable it is", "about 3 in 10 alerts hit a real outage; random picking gets under 1"],
    ["Compare a strong and a weak district", "Makola (works well) and Legon (weaker than the rule: lean on local knowledge)"],
    ["Reveal what happened", "a hindsight switch shows which sites really lost power"],
  ];
  steps.forEach(([h, b], i) => {
    const y = 1.95 + i * 0.95;
    badge(s, 0.6, y, 0.6, String(i + 1), i % 2 ? GOLD : RED, i % 2 ? INK : CARD, 18, `demo_${i}`);
    text(s, h, { x: 1.45, y: y + 0.0, w: 6.3, h: 0.35, fontSize: 17, bold: true });
    text(s, b, { x: 1.45, y: y + 0.36, w: 6.3, h: 0.5, fontSize: 13, color: MUTED });
  });
  card(s, 8.3, 1.95, 4.4, 3.4, "demo_card", DARK);
  text(s, "Built for the planner", { x: 8.6, y: 2.2, w: 3.8, h: 0.4, fontSize: 18, bold: true, color: CARD });
  s.addText([
    { text: "Plain words, no jargon", options: { bullet: { indent: 14 }, breakLine: true } },
    { text: "The same 10-alert budget as our evaluation", options: { bullet: { indent: 14 }, breakLine: true } },
    { text: "Shows its own accuracy and its weak spots", options: { bullet: { indent: 14 }, breakLine: true } },
    { text: "Limitations box before any action", options: { bullet: { indent: 14 }, breakLine: true } },
    { text: "No raw data, coordinates or personal data", options: { bullet: { indent: 14 } } },
  ], { x: 8.6, y: 2.8, w: 3.9, h: 3.5, fontSize: 14, color: CARD, paraSpaceAfter: 8, isTextBox: true, margin: 0, valign: "top" });
  notes(s, P.elise, "2 minutes (live)",
    "DEMO SCRIPT. Open the app before the talk (streamlit run app/streamlit_app.py) and keep this slide up as a fallback if the app fails.\n" +
    "1. 'I am the planner. It is 6 a.m.; I pick today's date and my district.'\n" +
    "2. Point at the risk level, the average chance of an outage, and how many of the 10 crew alerts fall in this district, with the site list.\n" +
    "3. Scroll to 'How reliable is the crew list?': about 3 in 10 alerts hit a real outage; random picking gets under 1; about 89% of outages are not on the list.\n" +
    "4. Switch to Makola (a strong spot), then Legon: the note says the model is weaker than the simple rule here, so lean on local knowledge.\n" +
    "5. Turn on 'Show what actually happened' to reveal which sites lost power.\n" +
    "Close: 'The app shows its accuracy and its weak spots, and never shows locations.' Hand back to Henry.");
}

// ===================== 14. Conclusion =====================
{
  const s = slide("What we learned", "Sankofa: the past does predict the next outage, a little better than a rule of thumb", "Demo and close");
  const take = [
    ["It works, modestly", `All three models beat the recent-outages rule on an unseen year: ${hits(T(best))} vs ${hits(rule)} correct alerts out of 10, with honest probabilities.`],
    ["Simple is enough", "Logistic regression, random forests, boosting and neural networks are tied; recent outage history carries most of the signal."],
    ["Fairness needs watching", "Some districts are served worse than the rule, and weakly covered areas are under-represented."],
  ];
  take.forEach(([h, b], i) => {
    const x = 0.6 + i * 4.1;
    card(s, x, 1.95, 3.85, 2.45, `take_${i}`);
    badge(s, x + 0.25, 2.15, 0.55, String(i + 1), RED, CARD, 18, `take_b_${i}`);
    text(s, h, { x: x + 0.95, y: 2.22, w: 2.75, h: 0.45, fontSize: 17, bold: true });
    text(s, b, { x: x + 0.25, y: 2.9, w: 3.35, h: 1.4, fontSize: 13, color: MUTED });
  });
  text(s, "Next steps for a utility", { x: 0.6, y: 4.7, w: 6, h: 0.4, fontSize: 18, bold: true, color: RED });
  const nexts = ["Link sites to ECG transformer and feeder records", "Pilot the list with planners: do earlier visits shorten outages?", "Monitor every month and retrain each year as the grid changes"];
  nexts.forEach((t, i) => {
    const x = 0.6 + i * 4.1;
    badge(s, x, 5.25, 0.4, "→", GOLD, INK, 14, `next_${i}`);
    text(s, t, { x: x + 0.55, y: 5.2, w: 3.3, h: 0.9, fontSize: 14 });
  });
  s.addImage({ path: SANKOFA, x: 11.6, y: 0.45, w: 1.05, h: 1.03 });
  notes(s, P.henry, "45 seconds",
    "To close. One: it works, modestly. On a year no model had seen, every model beat the simple rule, and the probabilities are honest. " +
    "Two: simple is enough. Logistic regression, forests, boosting and neural networks are tied; recent outage history does most of the work. " +
    "Three: fairness needs watching, because some districts are served worse than by the rule. " +
    "For a utility, the next steps are to link our sites to ECG's own equipment records, pilot the list with real planners, and keep monitoring as the grid changes. " +
    "Like Sankofa: we went back to the past to prepare for tomorrow. Before your questions, one note on how we used AI.");
}

// ===================== 14b. Who did what (brief §8, slot 6: contributions) =====================
{
  const s = slide("Who did what", "Every member owns a part of the system, and can explain the whole", "Demo and close");
  const people = [
    ["A", P.henry, "Problem lead", "The decision, label and cost matrix; raw data and quality checks; final 2023 test scoring; report assembly"],
    ["B", P.isaac, "Data lead", "Data pipeline: ingest, cleaning, outage events, labels and leakage-tested features; Datasheet"],
    ["C", P.micheal, "Modelling lead", "Model design; neural networks (MLP, GRU, LSTM, CNN) and foundation-model experiments"],
    ["D", P.elise, "Ethics & communication", "Planner app; fairness review; evaluation code and classical models (modelling support)"],
  ];
  const W = 2.9, G = 0.17;
  people.forEach(([role, name, title, did], i) => {
    const x = 0.6 + i * (W + G);
    card(s, x, 1.95, W, 3.35, `who_${i}`);
    badge(s, x + 0.25, 2.2, 0.6, role, RED, CARD, 18, `who_b_${i}`);
    text(s, name, { x: x + 0.25, y: 3.0, w: W - 0.5, h: 0.65, fontSize: 17, bold: true });
    text(s, title, { x: x + 0.25, y: 3.65, w: W - 0.5, h: 0.35, fontSize: 13, bold: true, color: RED });
    text(s, did, { x: x + 0.25, y: 4.1, w: W - 0.5, h: 1.6, fontSize: 13, color: MUTED });
  });
  footnote(s, "Contribution statements (half a page each): docs/contributions/ in the repository");
  notes(s, P.henry, "20 seconds",
    "One line each on who did what, as the brief asks. I framed the problem, the label and the cost of errors, checked the raw data, " +
    "and ran the final test once. Isaac built the data pipeline, Micheal led the modelling and the neural networks, and Elise built the " +
    "app, led the fairness review and supported the modelling with the evaluation code and classical models. " +
    "Each of us can explain the whole system, so please direct any question to any of us.");
}

// ===================== 15. AI declaration =====================
{
  const s = slide("How we used AI", "Declared in full in our paper's AI-use declaration", "Demo and close");
  const cols = [
    ["Tools", RED, [
      "Claude Code (Anthropic): code, tests, debugging, drafts of the report, app and these slides",
      "ChatGPT (OpenAI): planning and drafting the neural-network notebook",
    ]],
    ["What stayed ours", GREEN, [
      "Every decision: the label, the split, the 10-alert budget, the cost ratio",
      "Every output was read, run and checked by the member responsible (automated tests, leakage checks)",
      "The final 2023 test was run once, by us",
    ]],
    ["Data protection", TEAL, [
      "We shared code and aggregate results, not the GridWatch data",
      "One slip, logged: on 7 Dec a few raw rows (one with a respondent ID and location) were shown to the AI tool",
    ]],
  ];
  cols.forEach(([h, c, items], i) => {
    const x = 0.6 + i * 4.1;
    card(s, x, 1.95, 3.85, 3.5, `ai_${i}`);
    text(s, h, { x: x + 0.25, y: 2.15, w: 3.35, h: 0.4, fontSize: 18, bold: true, color: c });
    s.addText(items.map((t, k) => ({ text: t, options: { bullet: { indent: 14 }, breakLine: k < items.length - 1 } })),
              { x: x + 0.25, y: 2.7, w: 3.35, h: 2.6, fontSize: 14, color: MUTED, paraSpaceAfter: 10, isTextBox: true, margin: 0, valign: "top" });
  });
  notes(s, P.henry, "30 seconds",
    "A short declaration of how we used AI. We used Claude Code for code, tests, debugging and drafts of the report, the app and these slides, and Micheal used ChatGPT for his neural-network notebook. " +
    "Every decision that matters was ours, and every output was read, run and checked by the person responsible. " +
    "We shared code and aggregate results, not the data. There was one slip early on, when a few raw rows were shown to the tool; we recorded it at the time. " +
    "Everything is declared in full in the AI-use declaration at the end of our paper.");
}

// ===================== 16. Team and questions =====================
{
  const s = slide("Questions?", null, "Demo and close");
  s.addImage({ path: SANKOFA, x: 5.67, y: 2.2, w: 2.0, h: 1.97 });
  text(s, "Thank you for listening. We welcome your questions.", { x: 0.6, y: 4.5, w: 12.13, h: 0.5, fontSize: 22, align: "center" });
  text(s, "Code, data pipeline, report and app: github.com/ASU-MICS-2028/mle-group-4-capstone · Data: nLine GridWatch, CC BY-NC 4.0",
       { x: 0.6, y: 5.3, w: 12.13, h: 0.4, fontSize: 12, color: MUTED, align: "center" });
  notes(s, "the whole team", "Q&A",
    "We are happy to take questions. Every question is for the whole team: anyone can answer, and others can add to it.\n\n" +
    "LIKELY QUESTIONS (short answers):\n" +
    "• Why PR-AUC, not accuracy? Only 8% of site-days have an outage, so accuracy rewards always saying 'no'.\n" +
    "• Why 10 alerts? A crew-capacity assumption (about 3% of sites a day); the chart on slide 8 shows every budget from 1 to 40.\n" +
    "• Why not deploy the GRU? It won on test by chance; on validation the MLP was chosen, and the difference includes zero.\n" +
    "• How do you know there is no leakage? Time split with a 24-hour gap, features only from before 06:00, automated test, test year scored once with a rerun guard.\n" +
    "• Is a 1-point gain worth it? It is one extra outage caught about every 3 days with the same crews, and the cost saving holds at every cost ratio.");
}

// ===================== 17. Medaase =====================
{
  const s = pres.addSlide({ masterName: "ASHESI_COVER", sectionTitle: "Demo and close" });
  s.addImage({ path: SANKOFA, x: 5.42, y: 0.85, w: 2.5, h: 2.46 });
  text(s, "Medaase", { x: 0.6, y: 3.45, w: 12.13, h: 1.1, fontSize: 66, bold: true, color: RED, align: "center", fontFace: THEME.headFontFace });
  text(s, "Thank you", { x: 0.6, y: 4.55, w: 12.13, h: 0.5, fontSize: 24, color: INK, align: "center" });
  text(s, `${P.henry}  ·  ${P.isaac}  ·  ${P.elise}  ·  ${P.micheal}`, { x: 0.6, y: 5.45, w: 12.13, h: 0.4, fontSize: 16, bold: true, align: "center" });
  text(s, "ICS553 Machine Learning Essentials · Group 4 · Ashesi University", { x: 0.6, y: 5.9, w: 12.13, h: 0.35, fontSize: 13, color: MUTED, align: "center" });
  notes(s, P.henry, "10 seconds", "Medaase: thank you, in Twi. Thank you for listening.");
}

(async () => {
  const out = process.env.SLIDE_OUT || path.join(__dirname, "gridwatch_deck.pptx");
  await pres.writeFile({ fileName: out });
  const { applyTheme } = require(process.env.PPTX_APPLY_THEME || "./apply_theme.js");
  await applyTheme(out, THEME);
  console.log(`wrote ${path.relative(ROOT, out)} (best on test = ${best}, all beat = ${allBeat})`);
})();
