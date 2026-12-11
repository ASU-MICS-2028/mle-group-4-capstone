// Reusable Ashesi kente theme (the look of gridwatch_deck.pptx), as an empty template with sample slides.
// Builds report/slides/ashesi_kente_theme.pptx.
//
//   NODE_PATH=<folder with pptxgenjs> PPTX_APPLY_THEME=<pptx skill>/scripts/apply_theme.js node report/slides/theme.js
//
// To use: open the .pptx, delete the sample slides you don't need, and add new slides from the layouts
// "Ashesi cover", "Ashesi content" and "Ashesi closing" (Home > New slide / Layout).
const path = require("path");
const pptxgen = require("pptxgenjs");

const ASSETS = path.join(__dirname, "rubric_src");
const KENTE = path.join(ASSETS, "kente.png"), LOGO = path.join(ASSETS, "ashesi_logo.png"), SANKOFA = path.join(ASSETS, "sankofa.png");

const THEME = {
  name: "Ashesi kente",
  headFontFace: "Georgia", bodyFontFace: "Arial",
  colors: { dk1: "231F20", lt1: "FFFFFF", dk2: "5A5048", lt2: "F3EBDA",
            accent1: "AB3D3E", accent2: "FFC729", accent3: "00779B", accent4: "1E6B3A", accent5: "7AAAD7", accent6: "283847",
            hlink: "00779B", folHlink: "5A5048" },
};
const INK = "231F20", MUTED = "5A5048", CARD = "FFFFFF", EDGE = "E4DAC4", BEIGE = "FFFAF0",
      RED = "AB3D3E", GOLD = "FFC729", GREEN = "1E6B3A", TEAL = "00779B", DARK = "283847", SKY = "7AAAD7";

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE";
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
pres.title = "Ashesi kente theme";
const C = pres.SchemeColor;

pres.defineSlideMaster({
  title: "Ashesi cover",
  background: { color: BEIGE },
  objects: [
    { image: { path: KENTE, x: 0, y: 0, w: 13.333, h: 0.5 } },
    { image: { path: KENTE, x: 0, y: 7.0, w: 13.333, h: 0.5 } },
    { image: { path: LOGO, x: 0.6, y: 0.85, w: 2.6, h: 1.0 } },
    { image: { path: SANKOFA, x: 9.55, y: 1.8, w: 3.0, h: 2.95 } },
    { placeholder: { options: { name: "title", type: "title", x: 0.6, y: 2.4, w: 8.4, h: 1.6, fontSize: 48, bold: true,
                                color: C.accent1, align: "left", valign: "top", margin: 0 }, text: "" } },
    { placeholder: { options: { name: "body", type: "body", x: 0.6, y: 4.2, w: 8.4, h: 2.0, fontSize: 20,
                                color: C.text1, align: "left", valign: "top", margin: 0 }, text: "" } },
  ],
});
pres.defineSlideMaster({
  title: "Ashesi content",
  background: { color: BEIGE },
  objects: [
    { image: { path: KENTE, x: 0, y: 0, w: 13.333, h: 0.32 } },
    { image: { path: LOGO, x: 11.06, y: 6.81, w: 1.8, h: 0.69 } },
    { placeholder: { options: { name: "title", type: "title", x: 0.6, y: 0.5, w: 12.1, h: 0.8, fontSize: 32, bold: true,
                                color: C.accent1, align: "left", valign: "middle", margin: 0 }, text: "" } },
    { placeholder: { options: { name: "subtitle", type: "body", x: 0.6, y: 1.3, w: 12.1, h: 0.45, fontSize: 16,
                                color: C.text2, align: "left", valign: "top", margin: 0 }, text: "" } },
    { placeholder: { options: { name: "body", type: "body", x: 0.6, y: 1.95, w: 12.1, h: 4.8, fontSize: 16,
                                color: C.text1, align: "left", valign: "top", margin: 0 }, text: "" } },
  ],
  slideNumber: { x: 10.5, y: 7.0, w: 0.4, h: 0.3, fontSize: 10, color: MUTED },
});
pres.defineSlideMaster({
  title: "Ashesi closing",
  background: { color: BEIGE },
  objects: [
    { image: { path: KENTE, x: 0, y: 0, w: 13.333, h: 0.5 } },
    { image: { path: KENTE, x: 0, y: 7.0, w: 13.333, h: 0.5 } },
    { image: { path: SANKOFA, x: 5.67, y: 1.0, w: 2.0, h: 1.97 } },
    { placeholder: { options: { name: "title", type: "title", x: 0.6, y: 3.2, w: 12.1, h: 1.1, fontSize: 54, bold: true,
                                color: C.accent1, align: "center", valign: "middle", margin: 0 }, text: "" } },
    { placeholder: { options: { name: "body", type: "body", x: 1.6, y: 4.4, w: 10.1, h: 1.8, fontSize: 20,
                                color: C.text1, align: "center", valign: "top", margin: 0 }, text: "" } },
  ],
});

const text = (s, t, o) => s.addText(t, { isTextBox: true, margin: 0, color: INK, fontSize: 14, valign: "top", ...o });
const card = (s, x, y, w, h, fill = CARD) => s.addShape(pres.shapes.ROUNDED_RECTANGLE,
  { x, y, w, h, rectRadius: 0.08, fill: { color: fill }, line: { color: fill === CARD ? EDGE : fill, width: 1 } });

// 1. Cover sample
{
  const s = pres.addSlide({ masterName: "Ashesi cover" });
  s.addText("Your presentation title", { placeholder: "title" });
  s.addText([
    { text: "A one-line subtitle about the talk", options: { breakLine: true } },
    { text: " ", options: { breakLine: true } },
    { text: "Course · Group · Ashesi University · Date", options: { fontSize: 16, color: MUTED } },
  ], { placeholder: "body" });
  s.addNotes("Cover layout: kente bands top and bottom, Ashesi logo, Sankofa symbol. Replace the title and subtitle.");
}
// 2. Theme guide: colours and fonts
{
  const s = pres.addSlide({ masterName: "Ashesi content" });
  s.addText("The theme: colours and fonts", { placeholder: "title" });
  s.addText("Kente bands, Ashesi red titles, warm beige background, Sankofa for openings and endings", { placeholder: "subtitle" });
  const sw = [["Ashesi red", RED, "titles, key numbers"], ["Gold", GOLD, "highlights, badges"], ["Green", GREEN, "second series"],
              ["Teal", TEAL, "third series, links"], ["Sky", SKY, "light series"], ["Dark ink", DARK, "dark cards"]];
  sw.forEach(([n, c, use], i) => {
    const x = 0.6 + (i % 3) * 4.1, y = 2.0 + Math.floor(i / 3) * 1.55;
    card(s, x, y, 3.8, 1.3);
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: x + 0.2, y: y + 0.25, w: 0.8, h: 0.8, rectRadius: 0.08, fill: { color: c }, line: { color: c } });
    text(s, [{ text: n, options: { bold: true, fontSize: 16, breakLine: true } },
             { text: `#${c} · ${use}`, options: { fontSize: 12, color: MUTED } }], { x: x + 1.2, y: y + 0.3, w: 2.5, h: 0.8 });
  });
  card(s, 0.6, 5.2, 12.1, 1.4);
  text(s, [{ text: "Georgia", options: { fontFace: "Georgia", bold: true, fontSize: 26, color: RED } },
           { text: "  for titles      ", options: { fontSize: 14, color: MUTED } },
           { text: "Arial", options: { fontFace: "Arial", fontSize: 22 } },
           { text: "  for body text. Both are on every computer, so the slides look the same in WPS and PowerPoint.", options: { fontSize: 14, color: MUTED } }],
       { x: 0.9, y: 5.5, w: 11.6, h: 0.9, valign: "middle" });
  s.addNotes("Reference slide: delete it from your own deck. Background #FFFAF0, white cards with a #E4DAC4 edge, text #231F20, muted text #5A5048.");
}
// 3. Content sample: three cards
{
  const s = pres.addSlide({ masterName: "Ashesi content" });
  s.addText("A content slide with three cards", { placeholder: "title" });
  s.addText("One message per slide; the subtitle says it in one line", { placeholder: "subtitle" });
  [["1", "First point", "Short supporting text, 13–14 pt, in muted ink."],
   ["2", "Second point", "Keep each card to two or three lines."],
   ["3", "Third point", "Use the gold or red badge for numbering."]].forEach(([n, h, b], i) => {
    const x = 0.6 + i * 4.1;
    card(s, x, 2.0, 3.8, 3.6);
    s.addShape(pres.shapes.OVAL, { x: x + 0.3, y: 2.3, w: 0.6, h: 0.6, fill: { color: i % 2 ? GOLD : RED }, line: { color: i % 2 ? GOLD : RED } });
    text(s, n, { x: x + 0.3, y: 2.3, w: 0.6, h: 0.6, fontSize: 18, bold: true, align: "center", valign: "middle", color: i % 2 ? INK : CARD });
    text(s, h, { x: x + 0.3, y: 3.15, w: 3.2, h: 0.45, fontSize: 18, bold: true });
    text(s, b, { x: x + 0.3, y: 3.7, w: 3.2, h: 1.6, fontSize: 14, color: MUTED });
  });
  s.addNotes("Content layout with cards. For plain bullet points, use the layout's body placeholder instead.");
}
// 4. Chart sample in theme colours
{
  const s = pres.addSlide({ masterName: "Ashesi content" });
  s.addText("A chart in the theme colours", { placeholder: "title" });
  s.addText("Sample data only: replace it via right-click > Edit data", { placeholder: "subtitle" });
  s.addChart(pres.charts.BAR, [
    { name: "Series A", labels: ["Group 1", "Group 2", "Group 3"], values: [2, 4, 7] },
    { name: "Series B", labels: ["Group 1", "Group 2", "Group 3"], values: [1.5, 3, 5.5] },
    { name: "Series C", labels: ["Group 1", "Group 2", "Group 3"], values: [1, 2.5, 5] },
  ], { x: 0.6, y: 2.0, w: 12.1, h: 4.7, barDir: "col", barGrouping: "clustered", chartColors: [RED, GREEN, TEAL],
       showLegend: true, legendPos: "b", showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "0.0",
       catAxisLabelColor: MUTED, valAxisLabelColor: MUTED, catAxisLabelFontFace: "+mn-lt", valAxisLabelFontFace: "+mn-lt",
       dataLabelFontFace: "+mn-lt", legendFontFace: "+mn-lt", dataLabelColor: INK, legendColor: MUTED,
       catGridLine: { style: "none" }, valGridLine: { color: EDGE, size: 0.75 } });
  s.addNotes("Chart colours in order: red, green, teal, then gold and sky.");
}
// 5. Closing sample
{
  const s = pres.addSlide({ masterName: "Ashesi closing" });
  s.addText("Medaase", { placeholder: "title" });
  s.addText([{ text: "Thank you", options: { breakLine: true } },
             { text: "Course · Group · Ashesi University", options: { fontSize: 16, color: MUTED } }], { placeholder: "body" });
  s.addNotes("Closing layout: Medaase is Twi for thank you.");
}

(async () => {
  const out = path.join(__dirname, "ashesi_kente_theme.pptx");
  await pres.writeFile({ fileName: out });
  if (process.env.PPTX_APPLY_THEME) await require(process.env.PPTX_APPLY_THEME).applyTheme(out, THEME);
  console.log("wrote report/slides/ashesi_kente_theme.pptx");
})();
