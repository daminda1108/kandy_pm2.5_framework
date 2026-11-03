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
OUT = PRES / "S_20_005_presentation_v2.pptx"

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
    "lgbm": "Ke et al. 2017. LightGBM. Advances in Neural Information Processing Systems 30: 3146-3154",
    "cea": "Central Environmental Authority. 2026. AirShare: ambient air quality data, Kandy automated monitoring station",
    "cams": "Inness et al. 2019. The CAMS reanalysis. Atmospheric Chemistry and Physics 19(6): 3515-3556",
    "who": "World Health Organization. 2021. WHO global air quality guidelines",
    "barkjohn": "Barkjohn et al. 2021. Atmospheric Measurement Techniques 14(6): 4617-4637",
    "conformal": "Romano et al. 2019. Conformalized quantile regression. NeurIPS 32: 3543-3553",
    "seneviratne": "Seneviratne et al. 2017. Aerosol and Air Quality Research 17: 476-484",
    "nirmani": "Nirmani et al. 2025. CLEAN - Soil, Air, Water. doi:10.1002/clen.70051",
    "lenschow": "Lenschow et al. 2001. Atmospheric Environment 35(Suppl. 1): S23-S33",
    "era5": "Hersbach et al. 2020. Quarterly Journal of the Royal Meteorological Society 146(730): 1999-2049",
    "maiac": "Lyapustin et al. 2018. Atmospheric Measurement Techniques 11(10): 5741-5765",
    "tropomi": "Veefkind et al. 2012. Remote Sensing of Environment 120: 70-83",
    "imerg": "Huffman et al. 2020. In Satellite Precipitation Measurement, Springer: 343-353",
    "srtm": "Farr et al. 2007. Reviews of Geophysics 45(2): RG2004",
    "worldcover": "Zanaga et al. 2022. ESA WorldCover 10 m 2021 v200. doi:10.5281/zenodo.7254221",
    "wei": "Wei et al. 2023. Nature Communications 14: 8349",
    "morawska": "Morawska et al. 2018. Environment International 116: 286-299",
}

# Full reference list (APA style), each entry checked against the publisher, Crossref or the journal page on
# 2026-11-03. Corrections against the Zotero library: Wickramasinghe 2011 DOI is ...02.067 (Zotero has ...02.032,
# a different paper); Romano 2019 pages are 3543-3553 (Zotero 3538-3548); Ke 2017 pages 3146-3154 added;
# Senarathna 2024 DOI 10.4038/cjs.v53i2.8403 added.
REFLIST = [
    "Abeyratne, V. D. K., & Ileperuma, O. A. (2006). Air pollution monitoring in the city of Kandy: possible transboundary effects. Journal of the National Science Foundation of Sri Lanka, 34(3), 137-141. https://doi.org/10.4038/jnsfsr.v34i3.3644",
    "Attanayake, G., Senarathna, M., Bergin, M., et al. (2025). An RF-CNN pipeline for predicting PM2.5 concentration in Sri Lanka. Journal of Hazardous Materials Advances, 19, 100782. https://doi.org/10.1016/j.hazadv.2025.100782",
    "Barkjohn, K. K., Gantt, B., & Clements, A. L. (2021). Development and application of a United States-wide correction for PM2.5 data collected with the PurpleAir sensor. Atmospheric Measurement Techniques, 14(6), 4617-4637. https://doi.org/10.5194/amt-14-4617-2021",
    "Central Environmental Authority. (2026). AirShare: ambient air quality data, Kandy automated monitoring station. https://aq.cea.lk",
    "Department of Census and Statistics. (2012). Census of Population and Housing 2012. Colombo, Sri Lanka.",
    "Elangasinghe, M. A., & Shanthini, R. (2008). Determination of atmospheric PM10 concentration in Kandy in relation to traffic intensity. Journal of the National Science Foundation of Sri Lanka, 36(3), 245-249. https://doi.org/10.4038/jnsfsr.v36i3.162",
    "Farr, T. G., Rosen, P. A., Caro, E., et al. (2007). The Shuttle Radar Topography Mission. Reviews of Geophysics, 45(2), RG2004. https://doi.org/10.1029/2005RG000183",
    "Hersbach, H., Bell, B., Berrisford, P., et al. (2020). The ERA5 global reanalysis. Quarterly Journal of the Royal Meteorological Society, 146(730), 1999-2049. https://doi.org/10.1002/qj.3803",
    "Huffman, G. J., Bolvin, D. T., Braithwaite, D., et al. (2020). Integrated multi-satellite retrievals for the Global Precipitation Measurement (GPM) mission (IMERG). In Satellite Precipitation Measurement (pp. 343-353). Springer. https://doi.org/10.1007/978-3-030-24568-9_19",
    "Inness, A., Ades, M., Agusti-Panareda, A., et al. (2019). The CAMS reanalysis of atmospheric composition. Atmospheric Chemistry and Physics, 19(6), 3515-3556. https://doi.org/10.5194/acp-19-3515-2019",
    "Ke, G., Meng, Q., Finley, T., et al. (2017). LightGBM: a highly efficient gradient boosting decision tree. Advances in Neural Information Processing Systems, 30, 3146-3154.",
    "Keller, C. A., Knowland, K. E., Duncan, B. N., et al. (2021). Description of the NASA GEOS composition forecast modeling system GEOS-CF v1.0. Journal of Advances in Modeling Earth Systems, 13(4), e2020MS002413. https://doi.org/10.1029/2020MS002413",
    "Lenschow, P., Abraham, H.-J., Kutzner, K., et al. (2001). Some ideas about the sources of PM10. Atmospheric Environment, 35(Suppl. 1), S23-S33. https://doi.org/10.1016/S1352-2310(01)00122-4",
    "Lyapustin, A., Wang, Y., Korkin, S., & Huang, D. (2018). MODIS Collection 6 MAIAC algorithm. Atmospheric Measurement Techniques, 11(10), 5741-5765. https://doi.org/10.5194/amt-11-5741-2018",
    "Morawska, L., Thai, P. K., Liu, X., et al. (2018). Applications of low-cost sensing technologies for air quality monitoring and exposure assessment: how far have they gone? Environment International, 116, 286-299. https://doi.org/10.1016/j.envint.2018.04.018",
    "Nirmani, T., Shifa, S., & Gupta, L. (2025). Assessment of PM2.5 and PM10 over Sri Lanka: spatiotemporal trends, potential source regions, and associated health effects. CLEAN - Soil, Air, Water. https://doi.org/10.1002/clen.70051",
    "Romano, Y., Patterson, E., & Candes, E. (2019). Conformalized quantile regression. Advances in Neural Information Processing Systems, 32, 3543-3553.",
    "Senarathna, M., Jayaratne, R., Abeysundara, S., et al. (2024). PM2.5 air pollution trends and patterns in Kandy, Sri Lanka. Ceylon Journal of Science, 53(2), 197-206. https://doi.org/10.4038/cjs.v53i2.8403",
    "Seneviratne, S., Handagiripathira, L., Sanjeevani, S., et al. (2017). Identification of sources of fine particulate matter in Kandy, Sri Lanka. Aerosol and Air Quality Research, 17, 476-484. https://doi.org/10.4209/aaqr.2016.03.0123",
    "van Donkelaar, A., Hammer, M. S., Bindle, L., et al. (2021). Monthly global estimates of fine particulate matter and their uncertainty. Environmental Science & Technology, 55(22), 15287-15300. https://doi.org/10.1021/acs.est.1c05309",
    "Veefkind, J. P., Aben, I., McMullan, K., et al. (2012). TROPOMI on the ESA Sentinel-5 Precursor. Remote Sensing of Environment, 120, 70-83. https://doi.org/10.1016/j.rse.2011.09.027",
    "Wei, J., Li, Z., Lyapustin, A., et al. (2023). First close insight into global daily gapless 1 km PM2.5 pollution, variability, and health impact. Nature Communications, 14, 8349. https://doi.org/10.1038/s41467-023-43862-3",
    "Wickramasinghe, A. P., Karunaratne, D. G. G. P., & Sivakanesan, R. (2011). PM10-bound polycyclic aromatic hydrocarbons: concentrations, source characterization and estimating their risk in urban, suburban and rural areas in Kandy, Sri Lanka. Atmospheric Environment, 45(16), 2642-2650. https://doi.org/10.1016/j.atmosenv.2011.02.067",
    "World Bank. (2020). Kandy Multimodal Transport Terminal Development Project: project information document. Washington, DC.",
    "World Health Organization. (2021). WHO global air quality guidelines: particulate matter (PM2.5 and PM10), ozone, nitrogen dioxide, sulfur dioxide and carbon monoxide. Geneva.",
    "Zanaga, D., Van De Kerchove, R., Daems, D., et al. (2022). ESA WorldCover 10 m 2021 v200. https://doi.org/10.5281/zenodo.7254221",
]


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


def table(slide, x, y, widths, rows, size=18, head_size=18, row_h=0.5):
    """rows[0] is the header. widths in inches."""
    from pptx.oxml.ns import qn
    shp = slide.shapes.add_table(len(rows), len(widths), Inches(x), Inches(y), Inches(sum(widths)),
                                 Inches(row_h * len(rows)))
    t = shp.table
    tblPr = t._tbl.tblPr
    sid = tblPr.find(qn("a:tableStyleId"))
    if sid is not None:
        sid.text = "{5940675A-B579-460E-94D1-54222C63F5DA}"   # "No Style, Table Grid": no banding colours
    for j, w in enumerate(widths):
        t.columns[j].width = Inches(w)
    for i, row in enumerate(rows):
        t.rows[i].height = Inches(row_h)
        for j, val in enumerate(row):
            c = t.cell(i, j)
            c.fill.solid()
            c.fill.fore_color.rgb = RGBColor(0x40, 0x40, 0x40) if i == 0 else (CARD if i % 2 == 0 else RGBColor(0xFF, 0xFF, 0xFF))
            c.margin_left = c.margin_right = Inches(0.08)
            c.vertical_anchor = MSO_ANCHOR.MIDDLE
            tf = c.text_frame
            tf.word_wrap = True
            para(tf, val, head_size if i == 0 else size, i == 0,
                 RGBColor(0xFF, 0xFF, 0xFF) if i == 0 else INK, first=True, space_after=0)
    return shp


def bar_chart(slide, x, y, w, h, cats, vals, color, title_text, number_format='0.0', horizontal=False, size=16):
    from pptx.chart.data import CategoryChartData
    from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION
    cd = CategoryChartData()
    cd.categories = cats
    cd.add_series("s", vals)
    kind = XL_CHART_TYPE.BAR_CLUSTERED if horizontal else XL_CHART_TYPE.COLUMN_CLUSTERED
    gf = slide.shapes.add_chart(kind, Inches(x), Inches(y), Inches(w), Inches(h), cd)
    ch = gf.chart
    ch.has_legend = False
    ch.has_title = True
    ch.chart_title.text_frame.text = title_text
    for p in ch.chart_title.text_frame.paragraphs:
        for r in p.runs:
            r.font.size, r.font.bold, r.font.name, r.font.color.rgb = Pt(18), True, FONT, INK
    pl = ch.plots[0]
    pl.gap_width = 60
    pl.has_data_labels = True
    dl = pl.data_labels
    dl.number_format, dl.number_format_is_linked = number_format, False
    dl.position = XL_LABEL_POSITION.OUTSIDE_END
    dl.font.size, dl.font.name, dl.font.color.rgb = Pt(size), FONT, INK
    ser = pl.series[0]
    ser.format.fill.solid()
    ser.format.fill.fore_color.rgb = color
    ca, va = ch.category_axis, ch.value_axis
    ca.tick_labels.font.size, ca.tick_labels.font.name = Pt(size), FONT
    ca.tick_labels.font.color.rgb = INK
    va.visible = False
    va.has_major_gridlines = False
    va.minimum_scale, va.maximum_scale = 0, max(vals) * 1.25      # room for the value labels
    if horizontal:
        ca.reverse_order = True
    return gf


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

# earlier studies: values extracted from the published papers (and the CEA station for well-covered years)
s = new("What earlier studies found")
bar_chart(s, 0.4, 1.55, 6.4, 4.7,
          ["Katugastota 2012-14", "NBRO 2021", "NBRO 2022", "CEA 2019", "CEA 2020", "CEA 2023"],
          [17.6, 19.6, 22.7, 16.7, 15.3, 18.3], RGBColor(0x5D, 0x6D, 0x7E),
          "Measured PM2.5 means at Kandy (µg m⁻³)", horizontal=True, size=18)
bar_chart(s, 6.95, 1.55, 6.0, 4.7, ["Biomass burning", "Traffic", "Soil", "Aged sea salt"],
          [14.1, 7.6, 3.8, 3.2], ACCENT, "Share of PM2.5 mass, Katugastota (%)", horizontal=True, size=18)
text(s, 0.5, 6.25, 12.4, 0.5, [("Every mean is above the WHO guideline of 5 µg m⁻³", 20, False, INK)])
ref(s, "seneviratne", "nirmani", "cea")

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

# data sources table
s = new("Data sources")
table(s, 0.4, 1.5, [3.4, 2.9, 3.0, 3.2], [
    ["Dataset", "Resolution", "Used for", "Source"],
    ["GEOS-CF (NASA)", "0.25°, hourly", "prior for the anchor", "Keller et al. 2021"],
    ["ERA5 (ECMWF)", "~31 km, hourly", "weather drivers", "Hersbach et al. 2020"],
    ["CAMS reanalysis", "~80 km, 3-hourly", "predictor, baseline", "Inness et al. 2019"],
    ["MAIAC aerosol depth", "1 km, daily", "predictor", "Lyapustin et al. 2018"],
    ["TROPOMI NO2", "~5 km, daily", "predictor", "Veefkind et al. 2012"],
    ["Satellite PM2.5", "~1 km, annual", "level, pattern", "van Donkelaar 2021"],
    ["IMERG rainfall", "0.1°, 30 min", "rainfall", "Huffman et al. 2020"],
    ["SRTM, WorldCover", "30 m, 10 m", "terrain, land use", "Farr 2007; Zanaga 2022"],
    ["Two low-cost sensors", "hourly", "training", "Barkjohn et al. 2021"],
    ["CEA station", "hourly", "level, cycles, test", "CEA 2026"],
], size=16, head_size=17, row_h=0.46)

# methods with their sources
s = new("Methods and their sources")
table(s, 0.45, 1.5, [3.0, 5.8, 3.8], [
    ["Step", "Method", "Based on"],
    ["Decomposition", "regional background plus a local increment", "Lenschow et al. 2001"],
    ["Sensor correction", "PurpleAir humidity correction of the two low-cost sensors", "Barkjohn et al. 2021"],
    ["Temporal anchor", "gradient-boosted trees on free predictors, quantile heads", "Ke et al. 2017"],
    ["Uncertainty", "conformalized quantile regression, 90 % interval", "Romano et al. 2019"],
    ["Annual level", "satellite-derived surface, scaled to the station", "van Donkelaar et al. 2021"],
    ["Spatial pattern", "satellite surface times terrain confinement", "van Donkelaar 2021; Farr 2007"],
    ["Evaluation", "held-out days, scaled reanalysis as baseline", "Inness et al. 2019"],
    ["Health reference", "annual guideline of 5 µg m⁻³", "WHO 2021"],
], size=18, head_size=18, row_h=0.55)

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

# reference list slides (checked 2026-11-03)
per = 9
for k in range(0, len(REFLIST), per):
    s = new("References" if k == 0 else "References (continued)")
    tb = s.shapes.add_textbox(Inches(0.6), Inches(1.55), Inches(12.1), Inches(5.3))
    tf = tb.text_frame
    tf.word_wrap = True
    for i, r in enumerate(REFLIST[k:k + per]):
        p = para(tf, r, 14, first=(i == 0), space_after=5)
        pPr = p._p.get_or_add_pPr()
        pPr.set("marL", str(int(Inches(0.35))))
        pPr.set("indent", str(-int(Inches(0.35))))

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
