from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
import copy

RED, GOLD, GREEN, INK, MUTED, CARD = (RGBColor(0xAB,0x3D,0x3E), RGBColor(0xFF,0xC7,0x29), RGBColor(0x1E,0x6B,0x3A),
                                     RGBColor(0x23,0x1F,0x20), RGBColor(0x5A,0x50,0x48), RGBColor(0xFF,0xFF,0xFF))
p = Presentation("tpl.pptx")
# drop the template's sample slides
ids = p.slides._sldIdLst
for sid in list(ids):
    p.part.drop_rel(sid.rId); ids.remove(sid)
s = p.slides.add_slide(p.slide_layouts[6])        # "Blank Slide": title + table, logo bottom right
for ph in list(s.placeholders):
    if ph.placeholder_format.idx != 10: ph._element.getparent().remove(ph._element)
title = s.placeholders[10]
title.left, title.top, title.width, title.height = Inches(0.6), Inches(0.55), Inches(9.4), Inches(0.8)
title.text = "How our talk meets the brief"
title.text_frame.margin_left = 0

def box(x, y, w, h, runs, size=14, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, name=None):
    tb = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    if name: tb.name = name
    tf = tb.text_frame; tf.word_wrap = True; tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    first = True
    for para in runs:
        par = tf.paragraphs[0] if first else tf.add_paragraph(); first = False
        par.alignment = align
        for text, opt in para:
            r = par.add_run(); r.text = text; f = r.font
            f.size = Pt(opt.get("size", size)); f.bold = opt.get("bold", False); f.italic = opt.get("italic", False)
            f.color.rgb = opt.get("color", INK)
    return tb

def shape(kind, x, y, w, h, fill, line=None, name=None):
    sh = s.shapes.add_shape(kind, Inches(x), Inches(y), Inches(w), Inches(h))
    sh.fill.solid(); sh.fill.fore_color.rgb = fill
    if line: sh.line.color.rgb = line; sh.line.width = Pt(1)
    else: sh.line.fill.background()
    sh.shadow.inherit = False
    if name: sh.name = name
    return sh

# kente crown across the top, Sankofa beside the title
s.shapes.add_picture("kente.png", 0, 0, width=p.slide_width, height=Inches(0.32)).name = "Kente band"
s.shapes.add_picture("sankofa.png", Inches(10.15), Inches(0.55), height=Inches(1.05)).name = "Sankofa symbol"
box(11.3, 0.62, 1.55, 1.0, [[("Sankofa", {"bold": True, "color": RED, "size": 14})],
                             [("“Go back and fetch it.” We learn from 2019–2022 to see 2023.", {"italic": True, "color": MUTED, "size": 10})]],
    name="Sankofa caption")
box(0.6, 1.35, 9.4, 0.4, [[("30 points across two criteria. Each line shows ", {"color": MUTED}),
                           ("where we earn it", {"bold": True, "color": MUTED}), (" and ", {"color": MUTED}),
                           ("who leads it.", {"bold": True, "color": MUTED})]], size=15, name="Subtitle")

B = ("B · Presentation & communication", "10 pts", GOLD, INK, [
    ("3", "Structure & clarity", "One story: problem → data → models → results → limits → demo", "Henry"),
    ("3", "Visuals & slide design", "One message per slide; every chart built from our own tables", "All four"),
    ("2", "Delivery & engagement", "Four voices, about three minutes each, clear hand-offs", "All four"),
    ("2", "Demo", "Live app: one day in Accra, 10 crew alerts, a strong and a weak district", "Elise"),
])
C = ("C · Technical understanding", "20 pts", RED, CARD, [
    ("6", "ML task & modelling choices", "Site-day: 60+ min outage in the next 24 h; 10 alerts a day; classical + neural models", "Henry · Elise · Micheal"),
    ("6", "Validation, metrics & results", "Train 2019–21, tune 2022, test 2023 once; PR-AUC, recall@10; all beat the simple rule", "Isaac · Elise"),
    ("4", "Limitations, fairness & ethics", "9 in 10 outages still missed; weaker districts; sensor coverage; district-only privacy", "Micheal · Isaac"),
    ("4", "Q&A", "Each question goes to the person who built that part", "All four"),
])
X0, W, Y0, H = 0.6, 5.95, 1.95, 4.7
for k, (head, pts, col, num_ink, rows) in enumerate((B, C)):
    x = X0 + k * (W + 0.43)
    card = shape(MSO_SHAPE.ROUNDED_RECTANGLE, x, Y0, W, H, CARD, line=RGBColor(0xE4,0xDA,0xC4), name=f"Panel {head[0]}")
    card.adjustments[0] = 0.04
    box(x + 0.3, Y0 + 0.22, W - 1.7, 0.4, [[(head, {"bold": True, "size": 18})]], name=f"Header {head[0]}")
    tag = shape(MSO_SHAPE.ROUNDED_RECTANGLE, x + W - 1.25, Y0 + 0.2, 0.95, 0.4, col, name=f"Points {head[0]}")
    tag.adjustments[0] = 0.5
    tf = tag.text_frame; tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0; tf.vertical_anchor = MSO_ANCHOR.MIDDLE; tf.text = pts
    tf.paragraphs[0].alignment = PP_ALIGN.CENTER; f = tf.paragraphs[0].runs[0].font
    f.size = Pt(14); f.bold = True; f.color.rgb = num_ink
    for i, (n, crit, how, who) in enumerate(rows):
        y = Y0 + 0.85 + i * 0.95
        dot = shape(MSO_SHAPE.OVAL, x + 0.3, y + 0.05, 0.55, 0.55, col, name=f"{head[0]} pts {i+1}")
        tf = dot.text_frame; tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
        tf.vertical_anchor = MSO_ANCHOR.MIDDLE; tf.text = n
        tf.paragraphs[0].alignment = PP_ALIGN.CENTER; f = tf.paragraphs[0].runs[0].font
        f.size = Pt(18); f.bold = True; f.color.rgb = num_ink
        box(x + 1.05, y, W - 1.3, 0.3, [[(crit, {"bold": True, "size": 15}), ("   " + who, {"bold": True, "color": GREEN if k == 0 else RED, "size": 12})]],
            name=f"{head[0]} row {i+1}")
        box(x + 1.05, y + 0.32, W - 1.3, 0.55, [[(how, {"color": MUTED, "size": 12})]], name=f"{head[0]} detail {i+1}")

NOTES = open("notes.txt").read()
s.notes_slide.notes_text_frame.text = NOTES
p.save("rubric_slide.pptx")
