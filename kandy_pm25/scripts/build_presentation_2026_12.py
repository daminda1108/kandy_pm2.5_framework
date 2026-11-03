"""Build the ENS4998 final research presentation (4 Dec 2026) on the department template.

Template: #writing/presentation/template/ppt_template.pptx (department rules on its slide 4: titles 48 pt,
body >= 20 pt, references at the bottom of each slide, no figure captions, <= 30 slides, 15 min + 5 min Q&A).
Numbers are the thesis's claims (claims.json, 2026-11-03); figures are the thesis's and
presentation_figures_2026_12.py's. Output: #writing/presentation/S_20_005_presentation.pptx
"""
from pathlib import Path

from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.util import Inches, Pt

REPO = Path(__file__).resolve().parents[1]
W = REPO.parent / "#writing"
PRES = W / "presentation"
FIG = PRES / "figures"
TH = W / "thesis"
PAPER = REPO / "results" / "figures" / "paper2026"
OUT = PRES / "S_20_005_presentation.pptx"

INK = RGBColor(0x22, 0x22, 0x22)
MUTED = RGBColor(0x59, 0x59, 0x59)
ACCENT = RGBColor(0xC0, 0x39, 0x2B)
CARD = RGBColor(0xF2, 0xF2, 0xF2)
FONT = "Arial"

REF = {
    "census": "Department of Census and Statistics. 2012. Census of Population and Housing 2012. Sri Lanka",
    "wb": "World Bank. 2020. Kandy Multimodal Transport Terminal Development Project, project information document",
    "vand": "van Donkelaar et al. 2021. Environmental Science & Technology 55(22): 15287-15300",
    "geoscf": "Keller et al. 2021. Journal of Advances in Modeling Earth Systems 13(4): e2020MS002413",
    "lgbm": "Ke et al. 2017. LightGBM. Advances in Neural Information Processing Systems 30",
    "cea": "Central Environmental Authority. 2026. AirShare: ambient air quality data, Kandy automated monitoring station",
    "cams": "Inness et al. 2019. The CAMS reanalysis. Atmospheric Chemistry and Physics 19(6): 3515-3556",
    "who": "World Health Organization. 2021. WHO global air quality guidelines",
    "barkjohn": "Barkjohn et al. 2021. Atmospheric Measurement Techniques 14(6): 4617-4637",
    "conformal": "Romano et al. 2019. Conformalized quantile regression. NeurIPS 32: 3538-3548",
    "seneviratne": "Seneviratne et al. 2017. Aerosol and Air Quality Research 17: 476-484",
}


# ── helpers ───────────────────────────────────────────────────────────────────────────────────
def para(tf, text, size=22, bold=False, color=INK, first=False, align=PP_ALIGN.LEFT, space_after=8, italic=False):
    p = tf.paragraphs[0] if first else tf.add_paragraph()
    p.alignment = align
    p.space_after = Pt(space_after)
    r = p.add_run()
    r.text = text
    f = r.font
    f.name, f.size, f.bold, f.italic, f.color.rgb = FONT, Pt(size), bold, italic, color
    return p


def text(slide, x, y, w, h, lines, anchor=MSO_ANCHOR.TOP, name=None):
    """lines: list of (text, size, bold, color) or str."""
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    if name:
        tb.name = name
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    for i, ln in enumerate(lines):
        if isinstance(ln, str):
            ln = (ln, 22, False, INK)
        t, s, b, c = (list(ln) + [22, False, INK])[:4]
        para(tf, t, s, b, c, first=(i == 0))
    return tb


def bullets(slide, x, y, w, h, items, size=22):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    for i, it in enumerate(items):
        p = para(tf, it, size, first=(i == 0), space_after=12)
        pPr = p._p.get_or_add_pPr()
        pPr.set("marL", str(int(Inches(0.32))))
        pPr.set("indent", str(-int(Inches(0.32))))
        bu = pPr.makeelement("{http://schemas.openxmlformats.org/drawingml/2006/main}buChar", {"char": "•"})
        pPr.insert(0, bu)
    return tb


def title(slide, t):
    ph = slide.shapes.title
    ph.text_frame.text = t
    for p in ph.text_frame.paragraphs:
        p.alignment = PP_ALIGN.CENTER
        for r in p.runs:
            r.font.size, r.font.name, r.font.color.rgb = Pt(48), FONT, INK


def ref(slide, *keys):
    t = "; ".join(REF[k] for k in keys)
    tb = text(slide, 0.3, 6.88, 8.3, 0.55, [(t, 11, False, MUTED)], anchor=MSO_ANCHOR.BOTTOM, name="Reference")
    return tb


def num(slide, n):
    tb = text(slide, 8.83, 6.95, 2.08, 0.4, [(str(n), 12, False, MUTED)], name="Slide number")
    tb.text_frame.paragraphs[0].alignment = PP_ALIGN.RIGHT


def pic(slide, path, x, y, w, h):
    """Fit an image inside the box (x, y, w, h), keeping its aspect ratio, centred."""
    iw, ih = Image.open(path).size
    s = min(w / iw, h / ih)
    pw, phh = iw * s, ih * s
    return slide.shapes.add_picture(str(path), Inches(x + (w - pw) / 2), Inches(y + (h - phh) / 2),
                                    Inches(pw), Inches(phh))


def card(slide, x, y, w, h, big, label, big_size=40, label_size=20, big_color=ACCENT):
    sh = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    sh.adjustments[0] = 0.08
    sh.fill.solid()
    sh.fill.fore_color.rgb = CARD
    sh.line.fill.background()
    sh.shadow.inherit = False
    tf = sh.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    for m in ("margin_left", "margin_right"):
        setattr(tf, m, Inches(0.15))
    para(tf, big, big_size, True, big_color, first=True, align=PP_ALIGN.CENTER, space_after=4)
    para(tf, label, label_size, False, INK, align=PP_ALIGN.CENTER, space_after=0)
    return sh


def crop_left(src, frac, dst):
    im = Image.open(src)
    im.crop((0, 0, int(im.width * frac), im.height)).save(dst)
    return dst


def set_runs(shape, texts):
    """Replace the text of a template shape run by run, keeping its formatting."""
    runs = [r for p in shape.text_frame.paragraphs for r in p.runs]
    for r, t in zip(runs, texts):
        r.text = t
    for r in runs[len(texts):]:
        r.text = ""


# ── build ─────────────────────────────────────────────────────────────────────────────────────
prs = Presentation(str(PRES / "template" / "ppt_template.pptx"))
LAY = {l.name: l for l in prs.slide_layouts}

# remove the template's example slide (3) and instruction slide (4)
sld = prs.slides._sldIdLst
for s_id in list(sld)[2:]:
    prs.part.drop_rel(s_id.rId)
    sld.remove(s_id)

# 1 title slide
s1 = prs.slides[0]
for sh in s1.shapes:
    t = sh.text_frame.text if sh.has_text_frame else ""
    if "topic" in t:
        sh.text_frame.text = ("Hourly fine particulate matter in Kandy, 2019 to 2023: "
                              "a satellite-anchored reconstruction tested against the city's regulatory monitor")
        for p in sh.text_frame.paragraphs:
            p.alignment = PP_ALIGN.CENTER
            for r in p.runs:
                r.font.size, r.font.bold, r.font.name = Pt(30), True, FONT
        sh.left, sh.width, sh.top, sh.height = Inches(0.9), Inches(11.5), Inches(2.25), Inches(1.75)
    elif "Presented by" in t:
        runs = [r for p in sh.text_frame.paragraphs for r in p.runs]
        for r in runs:
            r.text = (r.text.replace("{type your name here}", "A. M. D. W. B. Alahakoon")
                      .replace("S/20/XXX", "S/20/005"))
    elif "Supervised by" in t:
        for r in [r for p in sh.text_frame.paragraphs for r in p.runs]:
            r.text = r.text.replace("{type the name of the supervisor}",
                                    "Dr R. J. K. Udayana Ranatunga and Dr Mahasen Dehideniya")

# 2 outline
s2 = prs.slides[1]
for sh in s2.shapes:
    if sh.has_text_frame and "Introduction" in sh.text_frame.text:
        items = ["Introduction: Kandy and its air", "Aim", "Methodology", "Results: the reconstructed field",
                 "Results: the test at the regulatory station", "The one-kilometre pattern",
                 "What to measure next", "Conclusions and future work"]
        paras = sh.text_frame.paragraphs
        for p, it in zip(paras, items):
            if p.runs:
                p.runs[0].text = it
                for r in p.runs[1:]:
                    r.text = ""
        tmpl = paras[0]._p
        for it in items[len(paras):]:
            import copy
            new = copy.deepcopy(tmpl)
            sh.text_frame._txBody.append(new)
            new_p = sh.text_frame.paragraphs[-1]
            new_p.runs[0].text = it
        for p in sh.text_frame.paragraphs:
            for r in p.runs:
                r.font.size = Pt(26)
        sh.width = Inches(10.5)

n = 3


def new(t):
    global n
    s = prs.slides.add_slide(LAY["TITLE_ONLY"])
    title(s, t)
    num(s, n)
    n += 1
    return s


# 3 why Kandy
s = new("Why Kandy?")
pic(s, TH / "diagrams" / "D11_valley.png", 0.4, 1.65, 7.4, 4.9)
bullets(s, 8.0, 1.8, 4.9, 4.8, [
    "Valley city in the central highlands, ridges up to about 850 m above the floor",
    "98,828 residents (2012 census); about 389,000 weekday commuters",
    "One regulatory monitor and two low-cost sensors",
    "No hourly picture of the city's air"], size=21)
ref(s, "census", "wb")

# 4 aim
s = new("Aim of the study")
for i, (k, t) in enumerate([
        ("1", "Reconstruct hourly basin-mean PM2.5 for 2019 to 2023 from free satellite, reanalysis and geographic data"),
        ("2", "Test it against the regulatory station on days held out from its construction"),
        ("3", "Find the measurements that would most improve it")]):
    x = 0.7 + i * 4.1
    card(s, x, 2.0, 3.8, 3.9, k, t, big_size=54, label_size=22)

# 5 model
s = new("Methodology: the model")
pic(s, TH / "diagrams" / "D2_decomposition.png", 0.4, 1.6, 8.4, 4.6)
bullets(s, 9.0, 1.8, 4.0, 4.8, [
    "PM = regional background + local increment × spatial pattern",
    "Temporal anchor: gradient-boosted trees on free predictors, trained on the two sensors",
    "Level from a satellite surface; city mean fixed by construction"], size=20)
ref(s, "vand", "geoscf", "lgbm")

# 6 which data does what (timeline)
s = new("Which data does what")
years = list(range(2018, 2025))
X0, X1, YT = 3.6, 12.6, 1.75
sc = (X1 - X0) / (2024 - 2018)
xp = lambda yr: X0 + (yr - 2018) * sc
for yr in years:
    text(s, xp(yr) - 0.4, YT, 0.8, 0.4, [(str(yr), 16, False, MUTED)]).text_frame.paragraphs[0].alignment = PP_ALIGN.CENTER
rows = [
    ("Two low-cost sensors", [(2018.0, 2024.0, "train the anchor; seasonal swing", INK)]),
    ("Satellite surface", [(2019.0, 2024.0, "annual level, every year", INK)]),
    ("CEA station: fitting", [(2019.0, 2021.5, "level, daily and weekly cycle, interval", INK)]),
    ("CEA station: test", [(2022.75, 2023.6, "", ACCENT)]),
]
for i, (lab, bars) in enumerate(rows):
    y = 2.35 + i * 1.05
    text(s, 0.4, y + 0.05, 3.1, 0.7, [(lab, 20, True, INK)])
    for a, b, t, col in bars:
        bx = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(xp(a)), Inches(y), Inches((b - a) * sc), Inches(0.75))
        bx.adjustments[0] = 0.2
        bx.fill.solid()
        bx.fill.fore_color.rgb = col if col == ACCENT else RGBColor(0x5D, 0x6D, 0x7E)
        bx.line.fill.background()
        tf = bx.text_frame
        tf.word_wrap = True
        tf.vertical_anchor = MSO_ANCHOR.MIDDLE
        para(tf, t, 18, True, RGBColor(0xFF, 0xFF, 0xFF), first=True, align=PP_ALIGN.CENTER, space_after=0)
lb = text(s, xp(2020.6), 2.35 + 3 * 1.05 + 0.08, xp(2022.7) - xp(2020.6), 0.6, [("held out: 250 days", 20, True, ACCENT)])
lb.text_frame.paragraphs[0].alignment = PP_ALIGN.RIGHT
text(s, 0.4, 6.4, 12.4, 0.5, [("The station's record from Oct 2022 to Aug 2023 was not used for any fitting", 20, False, INK)])
ref(s, "cea")

# 7 field
s = new("The reconstructed field")
pic(s, PAPER / "F_field.png", 0.3, 1.6, 8.6, 4.4)
card(s, 9.2, 1.7, 3.8, 2.0, "13.6 to 16.8", "µg m⁻³, annual basin mean")
card(s, 9.2, 3.95, 3.8, 2.0, "≥ 2.4 ×", "WHO annual guideline, every year")
text(s, 0.5, 6.1, 12.3, 0.7, [("About half of the concentration is the local increment (0.51); the station measures 0.36 to 0.53", 20, False, INK)])
ref(s, "who", "vand")

# 8 level held out
s = new("Level on held-out days")
card(s, 0.7, 1.9, 3.8, 2.4, "−1 %", "pooled, 250 days (95 % interval −21 to +21)")
card(s, 4.75, 1.9, 3.8, 2.4, "−21 % / +9 %", "2022 / 2023: single years are uncertain")
card(s, 8.8, 1.9, 3.8, 2.4, "1.36 ×", "station step after its late-2022 restart, relative to the satellite")
bullets(s, 0.9, 4.65, 11.6, 2.0, [
    "Level factor 0.80 fitted on Jan 2019 to Jun 2021 (satellite level read about a quarter high)",
    "The test window starts after a restart: CEA has been asked what changed"], size=21)
ref(s, "cea", "vand")

# 9 day to day
s = new("Day-to-day agreement")
pic(s, FIG / "P1_heldout_daily.png", 0.3, 1.55, 8.9, 4.9)
card(s, 9.45, 1.7, 3.6, 1.55, "0.54 vs 0.57", "daily r: field vs scaled CAMS", big_size=30)
card(s, 9.45, 3.4, 3.6, 1.55, "0.75 vs 0.53", "r within the month", big_size=30)
text(s, 9.45, 5.1, 3.6, 1.5, [("By squared error: no skill beyond the season", 20, True, INK)])
ref(s, "cea", "cams")

# 10 seasons
s = new("The main error: the seasons")
pic(s, FIG / "P2_heldout_monthly.png", 0.3, 1.55, 8.9, 4.9)
card(s, 9.45, 1.7, 3.6, 1.7, "3.40 vs 1.84", "highest / lowest month: field vs station", big_size=30)
bullets(s, 9.45, 3.6, 3.65, 3.0, [
    "Seasonal swing fixed by the low-cost sensors",
    "Season from the background: 1.83 (exploratory)"], size=20)
ref(s, "cea", "barkjohn")

# 11 daily cycle and interval
s = new("Daily cycle and uncertainty")
pic(s, FIG / "P3_diurnal.png", 0.3, 1.55, 8.9, 4.9)
card(s, 9.45, 1.6, 3.6, 1.55, "0.77 vs 0.69", "night / 14:00, field vs station", big_size=30)
card(s, 9.45, 3.25, 3.6, 1.55, "87 %", "90 % interval, held-out hours", big_size=30)
card(s, 9.45, 4.9, 3.6, 1.55, "72 % / 77 %", "monsoon / above 35 µg m⁻³", big_size=30)
ref(s, "cea", "conformal")

# 12 the 1 km pattern
s = new("The one-kilometre pattern")
crop = crop_left(PAPER / "F5_withinpixel.png", 0.46, PRES / "figures" / "P4_withinpixel_left.png")
pic(s, crop, 0.6, 1.6, 5.4, 4.9)
bullets(s, 6.5, 1.9, 6.4, 4.6, [
    "Most variation lies inside a 1 km cell, not between cells",
    "At the station the pattern adds nothing detectable",
    "Ten monitored cities: rank agreement 0.39, the same as a free built-up layer",
    "The map is a hypothesis to test, not a ranking of neighbourhoods"], size=21)

# 13 what to measure
s = new("What Kandy should measure")
pic(s, TH / "figures" / "FA_station_count_daily.png", 0.3, 1.55, 8.2, 5.0)
card(s, 8.8, 1.7, 4.2, 1.9, "53 % vs 11 %", "two stations read daily vs used only to calibrate (86 cities)", big_size=32)
bullets(s, 8.8, 3.9, 4.3, 2.8, [
    "Stations whose readings enter the estimate every day",
    "A reference instrument beside low-cost sensors"], size=20)

# 14 conclusions
s = new("Conclusions")
bullets(s, 0.9, 1.65, 11.6, 3.3, [
    "Kandy's annual PM2.5 exceeds the WHO guideline every year, by at least 2.4 times",
    "Against held-out station days: right on average and in timing, wrong in seasonal amplitude",
    "Day to day it matches scaled reanalysis, better within the month",
    "The one-kilometre pattern is a hypothesis, not a measurement",
    "The most valuable measurement: stations read every day"], size=22)
card(s, 0.9, 5.0, 3.6, 1.55, "≥ 2.4 ×", "WHO guideline", big_size=32)
card(s, 4.85, 5.0, 3.6, 1.55, "3.40 vs 1.84", "seasonal swing, field vs station", big_size=32)
card(s, 8.8, 5.0, 3.6, 1.55, "53 % vs 11 %", "read daily vs calibration", big_size=32)

# 15 future work
s = new("Future work")
for i, (k, t) in enumerate([
        ("CEA", "Full record under the agreement; what changed at the 2022 restart"),
        ("Season", "Registered test of a season carried by the background"),
        ("Sensors", "Low-cost sensors collocated with the reference across two monsoons"),
        ("Map", "Earlier multi-site records, then a network sited to test the pattern")]):
    x = 0.55 + (i % 2) * 6.2
    y = 1.8 + (i // 2) * 2.45
    card(s, x, y, 5.95, 2.2, k, t, big_size=30, label_size=21)

# 16 thank you
s = prs.slides.add_slide(LAY["TITLE_ONLY"])
title(s, "Thank you")
num(s, n)
tp = s.shapes.title
tp.left, tp.top, tp.width, tp.height = Inches(0.67), Inches(2.4), Inches(12.0), Inches(1.4)
text(s, 0.9, 4.2, 11.5, 1.2, [("Data: Central Environmental Authority (AirShare), FECT low-cost sensors via PurpleAir, "
                               "NASA GEOS-CF, ECMWF ERA5 and CAMS, van Donkelaar satellite surface", 20, False, MUTED)]).text_frame.paragraphs[0].alignment = PP_ALIGN.CENTER

prs.save(str(OUT))
print("wrote", OUT, "slides", len(prs.slides))
