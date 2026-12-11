// Standalone slide (Ashesi kente theme, same look as gridwatch_deck.pptx): from 27 raw columns to 31 features.
// Kept separate from the full deck. Builds report/slides/columns_slide.pptx.
//
//   NODE_PATH=<folder with pptxgenjs> PPTX_APPLY_THEME=<pptx skill>/scripts/apply_theme.js node report/slides/columns_slide.js
//
// Sources: params.yaml (ingest.column_map, D-009) for kept/dropped columns; src/outage (which kept columns are
// read downstream); features_v2 (31 f_ columns). Checked 2026-12-11.
const path = require("path");
const pptxgen = require("pptxgenjs");

const ASSETS = path.join(__dirname, "rubric_src");
const KENTE = path.join(ASSETS, "kente.png"), LOGO = path.join(ASSETS, "ashesi_logo.png");

// ---------- theme (identical to deck.js) ----------
const THEME = {
  name: "Ashesi",
  headFontFace: "Georgia", bodyFontFace: "Arial",
  colors: { dk1: "231F20", lt1: "FFFFFF", dk2: "5A5048", lt2: "F3EBDA",
            accent1: "AB3D3E", accent2: "FFC729", accent3: "00779B", accent4: "1E6B3A", accent5: "7AAAD7", accent6: "283847",
            hlink: "00779B", folHlink: "5A5048" },
};
const INK = "231F20", MUTED = "5A5048", CARD = "FFFFFF", EDGE = "E4DAC4", BEIGE = "FFFAF0",
      RED = "AB3D3E", GOLD = "FFC729", GREEN = "1E6B3A";

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE";                                    // 13.33 x 7.5 in
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
pres.title = "From 27 raw columns to 31 model features";
pres.author = "ICS553 Group 4";
const C = pres.SchemeColor;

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
});

const text = (s, t, o) => s.addText(t, { isTextBox: true, margin: 0, color: INK, fontSize: 14, valign: "top", ...o });
function card(s, x, y, w, h, name, fill = CARD) {
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, rectRadius: 0.08, fill: { color: fill },
                                              line: { color: fill === CARD ? EDGE : fill, width: 1 }, objectName: name });
}

const s = pres.addSlide({ masterName: "ASHESI_CONTENT" });
s.addText("From 27 raw columns to 31 model features", { placeholder: "title" });
s.addText("What each GridWatch reading contains, what we dropped, and what the model actually uses", { placeholder: "subtitle" });

// ---------- funnel ----------
const steps = [["27", "raw columns per reading"], ["14", "kept at ingest"], ["7", "used to build features"], ["31", "model features"]];
const fw = 2.6, fg = 0.53;
steps.forEach(([big, label], i) => {
  const x = 0.6 + i * (fw + fg), last = i === steps.length - 1;
  card(s, x, 1.95, fw, 1.15, `funnel_${i}`, last ? RED : CARD);
  text(s, big, { x: x + 0.2, y: 2.02, w: fw - 0.4, h: 0.6, fontSize: 32, bold: true, color: last ? CARD : RED,
                 fontFace: THEME.headFontFace });
  text(s, label, { x: x + 0.2, y: 2.65, w: fw - 0.4, h: 0.35, fontSize: 14, color: last ? CARD : MUTED });
  if (!last) text(s, "→", { x: x + fw, y: 2.25, w: fg, h: 0.45, fontSize: 22, bold: true, color: RED, align: "center" });
});

// ---------- three groups ----------
const groups = [
  { head: "13 dropped at ingest", color: RED, items: [
    ["Personal and location (3)", "respondent_id, site_latitude, site_longitude"],
    ["Duplicate ID and timing (2)", "shield_id, receive_time"],
    ["Device diagnostics (8)", "roll, pitch, cell_voltage, cellular_rssi, cellular_quality, sd_present, firmware_version, particle_firmware_revision"],
  ], note: "Firmware, SD card and signal were still checked in the raw files: they revealed the firmware-26 problem." },
  { head: "7 kept, not used by the model", color: "C8961E", items: [
    ["Fairness checks only (1)", "experimental_group (Treatment / Control)"],
    ["Cleaned, then unused (1)", "state_of_charge (battery)"],
    ["Never used (5)", "region, was_moved, millis, last_unplug_millis, last_plug_millis"],
  ], note: "Kept in case they helped; the analysis found no use for them." },
  { head: "7 used → 31 features", color: GREEN, items: [
    ["Columns", "time, device, site, power on/off, voltage, frequency, district"],
    ["Features (31)", "outage history 8 · voltage and frequency 12 · sensor coverage 5 · district activity 3 · calendar 3"],
  ], note: "Every feature uses only data from before 06:00 on the prediction day." },
];
const gw = 3.85, gg = 0.275;
groups.forEach((g, i) => {
  const x = 0.6 + i * (gw + gg);
  card(s, x, 3.4, gw, 3.35, `group_${i}`);
  s.addShape(pres.shapes.RECTANGLE, { x, y: 3.4, w: gw, h: 0.09, fill: { color: g.color }, line: { color: g.color } });
  text(s, g.head, { x: x + 0.25, y: 3.6, w: gw - 0.5, h: 0.4, fontSize: 17, bold: true, color: g.color });
  s.addText(g.items.flatMap(([h, b]) => [
    { text: h, options: { bold: true, color: INK, fontSize: 12.5, breakLine: true } },
    { text: b, options: { color: MUTED, fontSize: 12, breakLine: true, paraSpaceAfter: 6 } },
  ]), { x: x + 0.25, y: 4.1, w: gw - 0.5, h: 2.0, isTextBox: true, margin: 0, valign: "top" });
  text(s, g.note, { x: x + 0.25, y: 6.12, w: gw - 0.5, h: 0.55, fontSize: 11, italic: true, color: MUTED });
});

text(s, "Source: params.yaml (ingest column map, decision D-009) · features_v2 data dictionary (docs/data_dictionary.md)",
     { x: 0.6, y: 7.0, w: 9.8, h: 0.3, fontSize: 10, color: MUTED });
s.addNotes(
  "Each raw GridWatch reading has 27 columns. We dropped 13 at ingest: the three personal and location fields, for privacy; " +
  "two duplicates of the device ID or timing; and eight device diagnostics. We still looked at three of those diagnostics in the raw " +
  "files, and that is how we found that one firmware version hid outages. We kept 14 columns, but only 7 feed the model: time, device, " +
  "site, power on or off, voltage, frequency and district. From those 7 we build 31 features, all from data before 6 a.m. " +
  "The treatment or control group is used only to check fairness, never as a model input, and five kept columns turned out to be unused.");

(async () => {
  const out = process.env.SLIDE_OUT || path.join(__dirname, "columns_slide.pptx");
  await pres.writeFile({ fileName: out });
  if (process.env.PPTX_APPLY_THEME) {
    const { applyTheme } = require(process.env.PPTX_APPLY_THEME);
    await applyTheme(out, THEME);
  }
  console.log(`wrote ${path.relative(path.resolve(__dirname, "..", ".."), out)}`);
})();
