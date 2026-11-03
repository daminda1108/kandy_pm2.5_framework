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

INK = RGBColor(0x1F, 0x2A, 0x33)
MUTED = RGBColor(0x5B, 0x66, 0x70)
ACCENT = RGBColor(0xC2, 0x57, 0x1A)
CONTEXT = RGBColor(0x7A, 0x86, 0x90)
CARD = RGBColor(0xF3, 0xF4, 0xF6)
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
    "elang": "Elangasinghe and Shanthini 2008. Journal of the National Science Foundation of Sri Lanka 36(3): 245-249",
    "abeyratne": "Abeyratne and Ileperuma 2006. Journal of the National Science Foundation of Sri Lanka 34(3): 137-141",
    "wick": "Wickramasinghe et al. 2011. Atmospheric Environment 45(16): 2642-2650",
    "senarathna": "Senarathna et al. 2024. Ceylon Journal of Science 53(2): 197-206",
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


SECTION = ""                     # small label shown above each title, set per part of the talk


def title(slide, t):
    ph = slide.shapes.title
    ph.text_frame.text = t
    for p in ph.text_frame.paragraphs:
        p.alignment = PP_ALIGN.CENTER
        for r in p.runs:
            r.font.size, r.font.name, r.font.color.rgb = Pt(48), FONT, INK


def ref(slide, *keys, x=0.3, w=8.3):
    t = "; ".join(REF[k] for k in keys)
    tb = text(slide, x, 6.88, w, 0.55, [(t, 11, False, MUTED)], anchor=MSO_ANCHOR.BOTTOM, name="Reference")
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


def card(slide, x, y, w, h, big, label, big_size=40, label_size=20, big_color=ACCENT, boxed=False):
    sh = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    if boxed:
        sh.fill.solid()
        sh.fill.fore_color.rgb = CARD
    else:
        sh.fill.background()
    sh.line.fill.background()
    sh.shadow.inherit = False
    tf = sh.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    for m in ("margin_left", "margin_right"):
        setattr(tf, m, Inches(0.15))
    para(tf, big, big_size, True, big_color, first=True, align=PP_ALIGN.CENTER, space_after=4)
    para(tf, label, label_size, False, MUTED, align=PP_ALIGN.CENTER, space_after=0)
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


def bars_chart(slide, x, y, w, h, cats, series, title_text, size=16, number_format="0.0", horizontal=False):
    """Clustered bars, several series: series = [(name, values, RGBColor)]."""
    from pptx.chart.data import CategoryChartData
    from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION, XL_LEGEND_POSITION
    cd = CategoryChartData()
    cd.categories = cats
    for nm, vals, _ in series:
        cd.add_series(nm, vals)
    kind = XL_CHART_TYPE.BAR_CLUSTERED if horizontal else XL_CHART_TYPE.COLUMN_CLUSTERED
    ch = slide.shapes.add_chart(kind, Inches(x), Inches(y), Inches(w), Inches(h), cd).chart
    ch.has_title = True
    ch.chart_title.text_frame.text = title_text
    for p in ch.chart_title.text_frame.paragraphs:
        for r in p.runs:
            r.font.size, r.font.bold, r.font.name, r.font.color.rgb = Pt(18), True, FONT, INK
    ch.has_legend = len(series) > 1
    if not ch.has_legend:
        ch.plots[0].vary_by_categories = False
        return _finish_bars(ch, series, size, number_format, horizontal)
    ch.legend.position = XL_LEGEND_POSITION.BOTTOM
    ch.legend.include_in_layout = False
    ch.legend.font.size, ch.legend.font.name = Pt(size), FONT
    return _finish_bars(ch, series, size, number_format, horizontal)


def _finish_bars(ch, series, size, number_format, horizontal):
    from pptx.enum.chart import XL_LABEL_POSITION
    pl = ch.plots[0]
    pl.gap_width, pl.overlap = 70, -10
    pl.has_data_labels = True
    pl.data_labels.number_format, pl.data_labels.number_format_is_linked = number_format, False
    pl.data_labels.position = XL_LABEL_POSITION.OUTSIDE_END
    pl.data_labels.font.size, pl.data_labels.font.name = Pt(size - 2), FONT
    for ser, (_, _, col) in zip(pl.series, series):
        ser.format.fill.solid()
        ser.format.fill.fore_color.rgb = col
    ca, va = ch.category_axis, ch.value_axis
    ca.tick_labels.font.size, ca.tick_labels.font.name = Pt(size), FONT
    va.visible, va.has_major_gridlines = False, False
    va.minimum_scale = 0
    va.maximum_scale = max(max(v) for _, v, _ in series) * 1.22
    if horizontal:
        ca.reverse_order = True
    return ch


# ── v4 design helpers (2026-11-03): assertion subtitle, plain numerals, half-page photographs ─────────
def subtitle(slide, t, x=0.67, w=12.0, y=1.18, size=26):
    """The slide's finding as a sentence under the title (assertion-evidence structure)."""
    tb = text(slide, x, y, w, 0.65, [(t, size, False, RGBColor(0x3B, 0x46, 0x50))], name="Assertion")
    tb.text_frame.paragraphs[0].alignment = PP_ALIGN.CENTER
    return tb


def stat(slide, x, y, w, big, label, big_size=40, label_size=19):
    """A large numeral with a short caption: no box, no rule."""
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(1.3))
    tb.name = "Figure"
    tf = tb.text_frame
    tf.word_wrap = True
    para(tf, big, big_size, True, ACCENT, first=True, align=PP_ALIGN.CENTER, space_after=2)
    para(tf, label, label_size, False, MUTED, align=PP_ALIGN.CENTER, space_after=0)
    return tb


def hairline(slide, x1, y1, x2, y2, color=RGBColor(0xD5, 0xD9, 0xDD)):
    from pptx.enum.shapes import MSO_CONNECTOR
    ln = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
    ln.line.color.rgb = color
    ln.line.width = Pt(1)
    ln.shadow.inherit = False          # the template theme adds a shadow to connectors
    return ln


def stat_row(slide, y, items, x0=0.7, width=11.9, big_size=44, label_size=20, h=2.4):
    """Equal columns of numerals, separated by thin vertical rules."""
    k = len(items)
    cw = width / k
    for i, (big, lab) in enumerate(items):
        stat(slide, x0 + i * cw + 0.15, y, cw - 0.3, big, lab, big_size, label_size)
        if i:
            hairline(slide, x0 + i * cw, y + 0.1, x0 + i * cw, y + h)


def labelled(slide, x, y, w, items, size=20, gap=1.12):
    """Short bold label in the accent colour, then one plain line: a list without bullets."""
    for i, (lab, body) in enumerate(items):
        tb = slide.shapes.add_textbox(Inches(x), Inches(y + i * gap), Inches(w), Inches(gap - 0.05))
        tf = tb.text_frame
        tf.word_wrap = True
        para(tf, lab, size, True, ACCENT, first=True, space_after=1)
        para(tf, body, size, False, INK, space_after=0)


def numbered(slide, y, items, gap=0.98, size=22):
    """Numbered findings: accent numeral, sentence with its second half in bold; rules between rows."""
    for i, (a, b) in enumerate(items):
        yy = y + i * gap
        nb = slide.shapes.add_textbox(Inches(0.8), Inches(yy), Inches(0.8), Inches(gap - 0.1))
        para(nb.text_frame, str(i + 1), 34, True, ACCENT, first=True, align=PP_ALIGN.CENTER, space_after=0)
        tb = slide.shapes.add_textbox(Inches(1.75), Inches(yy + 0.05), Inches(10.8), Inches(gap - 0.1))
        tf = tb.text_frame
        tf.word_wrap = True
        p = tf.paragraphs[0]
        for txt, bold in ((a + " ", False), (b, True)):
            r = p.add_run()
            r.text = txt
            r.font.name, r.font.size, r.font.bold, r.font.color.rgb = FONT, Pt(size), bold, INK
        if i < len(items) - 1:
            hairline(slide, 1.75, yy + gap - 0.08, 12.5, yy + gap - 0.08)


def photo_left(slide, path, w, credit):
    """Half-page photograph on the left, cropped to fill the slide height; credit set on the photo."""
    im = Image.open(path)
    target = w / 7.5
    iw, ih = im.size
    if iw / ih > target:
        nw = int(ih * target)
        box = ((iw - nw) // 2, 0, (iw - nw) // 2 + nw, ih)
    else:
        nh = int(iw / target)
        box = (0, (ih - nh) // 2, iw, (ih - nh) // 2 + nh)
    out = PRES / "photos" / (Path(path).stem + f"_crop_{int(w * 10)}.jpg")
    im.crop(box).save(out, quality=90)
    pc = slide.shapes.add_picture(str(out), 0, 0, Inches(w), Inches(7.5))
    sp = slide.shapes._spTree
    sp.remove(pc._element)
    sp.insert(2, pc._element)               # behind everything else on the slide
    cb = text(slide, 0.15, 7.08, w - 0.3, 0.35, [(credit, 10, False, RGBColor(0xFF, 0xFF, 0xFF))], name="Photo credit")
    return pc


def column_title(slide, x, w, top=0.35):
    tp = slide.shapes.title
    tp.left, tp.top, tp.width, tp.height = Inches(x), Inches(top), Inches(w), Inches(1.0)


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

# 1 title slide: the template's logo and programme header stay as they are; below them a left-aligned
# hierarchy (title, subtitle, presenter, supervisors) and the Kandy photograph in a frame on the right
s1 = prs.slides[0]
for sh in list(s1.shapes):
    t = sh.text_frame.text if sh.has_text_frame else ""
    if "topic" in t:
        tf = sh.text_frame
        tf.clear()
        tf.word_wrap = True
        tf.vertical_anchor = MSO_ANCHOR.TOP
        p = tf.paragraphs[0]
        p.alignment = PP_ALIGN.LEFT
        r = p.add_run()
        r.text = "Hourly fine particulate matter in Kandy, 2019 to 2023"
        r.font.size, r.font.bold, r.font.name, r.font.color.rgb = Pt(34), True, FONT, INK
        para(tf, "A satellite-anchored reconstruction tested against the city's regulatory monitor",
             21, False, MUTED, space_after=0)
        sh.left, sh.top, sh.width, sh.height = Inches(0.85), Inches(2.5), Inches(7.6), Inches(1.9)
    elif "Presented by" in t:
        tf = sh.text_frame
        tf.clear()
        tf.vertical_anchor = MSO_ANCHOR.TOP
        p = tf.paragraphs[0]
        p.alignment = PP_ALIGN.LEFT
        r = p.add_run()
        r.text = "Presented by"
        r.font.size, r.font.name, r.font.color.rgb = Pt(16), FONT, MUTED
        para(tf, "A. M. D. W. B. Alahakoon", 24, True, INK, space_after=0)
        para(tf, "Reg. No: S/20/005", 18, False, INK, space_after=0)
        sh.left, sh.top, sh.width, sh.height = Inches(0.85), Inches(4.75), Inches(7.6), Inches(1.25)
    elif "Supervised by" in t:
        tf = sh.text_frame
        tf.clear()
        p = tf.paragraphs[0]
        p.alignment = PP_ALIGN.LEFT
        r = p.add_run()
        r.text = "Supervised by"
        r.font.size, r.font.name, r.font.color.rgb = Pt(16), FONT, MUTED
        para(tf, "Dr R. J. K. Udayana Ranatunga  ·  Dr Mahasen Dehideniya", 18, False, INK, space_after=0)
        sh.left, sh.top, sh.width, sh.height = Inches(0.85), Inches(6.15), Inches(7.6), Inches(0.8)
hairline(s1, 0.95, 4.55, 8.3, 4.55)
_ph = PRES / "photos" / "kandy_lake_city_centre.jpg"
_im = Image.open(_ph)
_w, _h = 4.15, 4.25
_iw, _ih = _im.size
_nw = int(_ih * _w / _h)
_crop = PRES / "photos" / "kandy_lake_city_centre_crop_title.jpg"
_im.crop(((_iw - _nw) // 2, 0, (_iw - _nw) // 2 + _nw, _ih)).save(_crop, quality=90)
s1.shapes.add_picture(str(_crop), Inches(8.85), Inches(2.5), Inches(_w), Inches(_h))
text(s1, 8.85, 6.78, _w, 0.3, [("Kandy Lake and the city centre. Photo: McKay Savage, CC BY 2.0", 9, False, MUTED)],
     name="Photo credit")

# 2 outline: the template's OUTLINE heading; a numbered agenda in two columns, each item a link to its section
s2 = prs.slides[1]
for sh in list(s2.shapes):
    if sh.has_text_frame and ("Introduction" in sh.text_frame.text or sh.text_frame.text.strip() == ""):
        if not sh.is_placeholder or "Introduction" in sh.text_frame.text:
            sh._element.getparent().remove(sh._element)
OUTLINE_LINKS = []
agenda = [("Introduction", "Why Kandy?"), ("Aim of the study", "Aim of the study"),
          ("Methodology", "Methodology: the model"), ("The reconstructed field", "The reconstructed field"),
          ("The test at the regulatory station", "Level on held-out days"),
          ("The one-kilometre pattern", "The one-kilometre pattern"), ("What Kandy should measure", "What Kandy should measure"),
          ("Conclusions and future work", "Conclusions"), ("References", "References")]
for i, (label, target) in enumerate(agenda):
    col, row = divmod(i, 5)
    x = 0.9 + col * 6.2
    y = 1.95 + row * 0.98
    nb = s2.shapes.add_textbox(Inches(x), Inches(y), Inches(0.9), Inches(0.8))
    para(nb.text_frame, f"{i + 1:02d}", 28, True, ACCENT, first=True, space_after=0)
    tb = text(s2, x + 0.95, y + 0.08, 4.9, 0.7, [(label, 22, False, INK)], name="Outline link")
    OUTLINE_LINKS.append((tb, target))
    if row < 4 and not (col == 1 and row == 3):
        hairline(s2, x + 0.05, y + 0.86, x + 5.8, y + 0.86)

n = 3


def new(t, sub=None):
    global n
    s = prs.slides.add_slide(LAY["TITLE_ONLY"])
    title(s, t)
    if sub:
        tp = s.shapes.title
        tp.left, tp.top, tp.width, tp.height = Inches(0.67), Inches(0.12), Inches(12.0), Inches(1.05)
        subtitle(s, sub)
    num(s, n)
    n += 1
    return s


# 3 why Kandy: half-page photograph, the facts in large numerals
PHOTO_KANDY = PRES / "photos" / "kandy_lake_city_centre.jpg"
PHOTO_MODIS = PRES / "photos" / "sri_lanka_modis_2025-02-22.jpg"
s = new("Why Kandy?")
photo_left(s, PHOTO_KANDY, 5.9, "Photo: McKay Savage, CC BY 2.0, Wikimedia Commons")
column_title(s, 6.3, 6.6)
subtitle(s, "A valley city with one regulatory monitor", x=6.3, w=6.6, size=24)
for i, (big, lab) in enumerate([("98,828", "residents, 2012 census"),
                                ("≈ 389,000", "weekday commuters"),
                                ("1 + 2", "regulatory monitor and low-cost sensors")]):
    stat(s, 6.3, 2.15 + i * 1.32, 6.6, big, lab, big_size=40, label_size=19)
text(s, 6.3, 6.15, 6.6, 0.5, [("No hourly picture of the city's air", 20, True, INK)]).text_frame.paragraphs[0].alignment = PP_ALIGN.CENTER
ref(s, "census", "wb", x=6.3, w=4.6)

# 4 aim
s = new("Aim of the study", sub="Three questions, in the order this talk answers them")
cols = [("1", "Reconstruct hourly basin-mean PM2.5 for 2019 to 2023 from free satellite, reanalysis and geographic data"),
        ("2", "Test it against the regulatory station on days held out from its construction"),
        ("3", "Find the measurements that would most improve it")]
stat_row(s, 2.35, cols, big_size=66, label_size=22, h=3.6)

# 5 model
s = new("Methodology: the model", sub="A regional background plus a local increment; the city mean is fixed")
pic(s, TH / "diagrams" / "D2_decomposition.png", 0.4, 2.0, 8.5, 4.6)
labelled(s, 9.2, 2.15, 3.9, [("Background", "uniform across the basin, from regional composition"),
                             ("Local increment", "carries all spatial structure"),
                             ("Temporal anchor", "gradient-boosted trees on free predictors, trained on the two sensors")])
ref(s, "vand", "geoscf", "lgbm")

# 6 which data does what (timeline)
s = new("Which data does what", sub="The station's later record was never used to build the model: it is the test")
years = list(range(2018, 2025))
X0, X1, YT = 3.6, 12.6, 2.05
sc = (X1 - X0) / (2024 - 2018)
xp = lambda yr: X0 + (yr - 2018) * sc
for yr in years:
    text(s, xp(yr) - 0.4, YT, 0.8, 0.4, [(str(yr), 16, False, MUTED)]).text_frame.paragraphs[0].alignment = PP_ALIGN.CENTER
rows = [
    ("Two low-cost sensors", [(2018.0, 2024.0, "train the model; seasonal swing", CONTEXT)]),
    ("Satellite surface", [(2019.0, 2024.0, "annual level, every year", CONTEXT)]),
    ("CEA station: fitting", [(2019.0, 2021.5, "level, daily and weekly cycle, interval", CONTEXT)]),
    ("CEA station: test", [(2022.75, 2023.6, "", ACCENT)]),
]
for i, (lab, segs) in enumerate(rows):
    y = 2.6 + i * 0.95
    text(s, 0.4, y + 0.08, 3.1, 0.6, [(lab, 20, True, INK)])
    for a, b, t, col in segs:
        bx = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(xp(a)), Inches(y), Inches((b - a) * sc), Inches(0.66))
        bx.fill.solid()
        bx.fill.fore_color.rgb = col
        bx.line.fill.background()
        tf = bx.text_frame
        tf.word_wrap = True
        tf.vertical_anchor = MSO_ANCHOR.MIDDLE
        para(tf, t, 17, False, RGBColor(0xFF, 0xFF, 0xFF), first=True, align=PP_ALIGN.CENTER, space_after=0)
lb = text(s, xp(2020.4), 2.6 + 3 * 0.95 + 0.1, xp(2022.65) - xp(2020.4), 0.5, [("held out: 250 days", 20, True, ACCENT)])
lb.text_frame.paragraphs[0].alignment = PP_ALIGN.RIGHT
ref(s, "cea")

# 7 field
s = new("The reconstructed field", sub="Every year exceeds the WHO guideline at least 2.4-fold")
pic(s, PAPER / "F_field.png", 0.3, 2.0, 8.7, 4.6)
for i, (big, lab) in enumerate([("13.6 to 16.8", "µg/m³, annual basin mean"),
                                ("≥ 2.4 ×", "the WHO annual guideline"),
                                ("0.51", "local share; the station measures 0.36 to 0.53")]):
    stat(s, 9.2, 2.05 + i * 1.5, 3.9, big, lab, big_size=34, label_size=18)
ref(s, "who", "vand")

# 8 level held out
s = new("Level on held-out days", sub="Right on average; single years are uncertain by up to a fifth")
stat_row(s, 2.3, [("−1 %", "pooled over 250 days (95 % interval −21 to +21)"),
                  ("−21 · +9 %", "2022 · 2023 separately"),
                  ("1.36 ×", "station step after its 2022 restart, relative to the satellite")],
         big_size=44, label_size=20, h=2.3)
text(s, 0.9, 5.05, 11.6, 1.3, [("Level factor 0.80 fitted on January 2019 to June 2021, when the satellite level read about a quarter high.", 20, False, INK),
                               ("The test window begins after a restart; CEA has been asked what changed.", 20, False, INK)])
ref(s, "cea", "vand")

# 9 day to day
s = new("Day-to-day agreement", sub="Day to day, the reconstruction matches a scaled reanalysis")
pic(s, FIG / "P1_heldout_daily.png", 0.3, 1.95, 8.9, 4.75)
stat(s, 9.4, 2.05, 3.7, "0.54 vs 0.57", "daily r: reconstruction vs scaled CAMS", big_size=30, label_size=18)
stat(s, 9.4, 3.55, 3.7, "0.75 vs 0.53", "r within the month", big_size=30, label_size=18)
text(s, 9.4, 5.15, 3.7, 1.3, [("By squared error, no skill beyond the season", 19, True, INK)]).text_frame.paragraphs[0].alignment = PP_ALIGN.CENTER
ref(s, "cea", "cams")

# 10 seasons
s = new("The main error: the seasons", sub="The field's seasonal swing is 3.4; the station's is 1.8")
pic(s, FIG / "P2_heldout_monthly.png", 0.3, 1.95, 8.9, 4.75)
stat(s, 9.4, 2.05, 3.7, "3.40 vs 1.84", "highest over lowest month", big_size=32, label_size=18)
text(s, 9.4, 3.75, 3.7, 2.6, [("The swing comes from the two low-cost sensors.", 19, False, INK),
                              ("Carried by the regional background, it falls to 1.83 (exploratory).", 19, False, INK)])
ref(s, "cea", "barkjohn")

# 11 daily cycle and interval
s = new("Daily cycle and uncertainty", sub="The daily cycle holds; the interval is too narrow on polluted hours")
pic(s, FIG / "P3_diurnal.png", 0.3, 1.95, 8.9, 4.75)
for i, (big, lab) in enumerate([("0.77 vs 0.69", "night over 14:00"), ("87 %", "of held-out hours inside the 90 % interval"),
                                ("72 % · 77 %", "monsoon · above 35 µg/m³")]):
    stat(s, 9.4, 2.0 + i * 1.5, 3.7, big, lab, big_size=30, label_size=17)
ref(s, "cea", "conformal")

# 12 the 1 km pattern
s = new("The one-kilometre pattern", sub="Most variation is inside a cell; the pattern adds nothing detectable")
crop = crop_left(PAPER / "F5_withinpixel.png", 0.46, PRES / "figures" / "P4_withinpixel_left.png")
pic(s, crop, 0.6, 1.95, 5.3, 4.75)
labelled(s, 6.5, 2.2, 6.4, [("Inside a cell", "spread 1.27 against 1.05 between cells"),
                            ("At the station", "the pattern adds nothing detectable"),
                            ("Ten monitored cities", "rank agreement 0.39, the same as a free built-up layer"),
                            ("So", "the map is a hypothesis to test, not a ranking of neighbourhoods")])

# 13 what to measure
s = new("What Kandy should measure", sub="A station read every day is worth about five times one used to calibrate")
bars_chart(s, 0.4, 1.95, 8.2, 4.75, ["1", "2", "5", "8"],
           [("Read every day", [42.1, 53.3, 58.4, 60.9], INK), ("Used to calibrate only", [10.7, 11.0, 11.5, 11.5], CONTEXT)],
           "Cut in daily error (%), 86 cities", size=16, number_format="0")
stat(s, 8.9, 2.05, 4.2, "53 % vs 11 %", "two stations, read daily vs calibration", big_size=32, label_size=18)
text(s, 8.9, 3.75, 4.2, 2.6, [("For Kandy: stations whose readings enter the estimate every day,", 19, False, INK),
                              ("and a reference instrument beside low-cost sensors.", 19, False, INK)])

# 14 conclusions
s = new("Conclusions")
numbered(s, 1.75, [("Kandy's annual PM2.5 exceeds the WHO guideline every year,", "by at least 2.4 times"),
                   ("Against held-out station days, the reconstruction is right on average and in timing,", "and wrong in seasonal amplitude"),
                   ("Day to day it matches a scaled reanalysis,", "and does better within the month"),
                   ("The one-kilometre pattern is a hypothesis,", "not a measurement"),
                   ("The most valuable new measurement is", "a station read every day")])

# 15 future work
s = new("Future work", sub="Test the reconstruction before enlarging it")
numbered(s, 2.15, [("CEA record:", "the full record under the agreement, and what changed at the 2022 restart"),
                   ("Season:", "a registered test of a season carried by the regional background"),
                   ("Sensors:", "low-cost sensors collocated with the reference across two monsoons"),
                   ("Map:", "earlier multi-site records, then a network sited to test the pattern")], gap=1.1)

REFS_FIRST_POS = len(prs.slides) + 1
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

# 16 thank you: the photograph again, as a bookend
s = prs.slides.add_slide(LAY["TITLE_ONLY"])
title(s, "Thank you")
num(s, n)
photo_left(s, PHOTO_KANDY, 5.9, "Photo: McKay Savage, CC BY 2.0, Wikimedia Commons")
tp = s.shapes.title
tp.left, tp.top, tp.width, tp.height = Inches(6.3), Inches(2.3), Inches(6.6), Inches(1.3)
subtitle(s, "Questions are welcome", x=6.3, w=6.6, y=3.6, size=26)
t = text(s, 6.5, 4.8, 6.2, 1.4, [("Data: Central Environmental Authority (AirShare); FECT low-cost sensors via PurpleAir; "
                                   "NASA GEOS-CF; ECMWF ERA5 and CAMS; van Donkelaar satellite surface", 16, False, MUTED)])
t.text_frame.paragraphs[0].alignment = PP_ALIGN.CENTER
n += 1

# ══ SUPPORTING MATERIAL FOR QUESTIONS (after the talk) ══
import json
import pandas as pd

DEC = REPO / "data" / "processed" / "decomp"
GREY = CONTEXT
BACKUP = {}                      # group letter -> divider slide
DIVIDER_LINKS = []               # (text box, slide title) pairs, linked once every slide exists
INDEX = new("Supporting material")
BACKUP_FIRST = len(prs.slides)   # 1-based position of the index slide

GROUPS = [
    ("A", "A. Data and method", ["What earlier studies found", "Earlier Kandy studies in detail", "Data sources",
                                  "Methods and their sources", "What the data products report", "What the method papers established",
                                  "The temporal anchor", "Calibrating the low-cost sensors",
                                  "The local and regional parts", "The Kandy valley"]),
    ("B", "B. The test at the regulatory station", ["Why not simply use the station?", "The level factor",
                                                    "The station's 2022 restart", "Against simpler estimates",
                                                    "The seasonal swing, period by period", "2019 month by month",
                                                    "Refitting the daily cycle",
                                                    "The weekly rhythm", "The interval in detail",
                                                    "The December 2022 episode", "Humidity correction test",
                                                    "After 2023"]),
    ("C", "C. Other evidence", ["Other records at Kandy", "Our results beside published studies",
                                 "Kandy against air-quality standards", "Ten monitored cities"]),
    ("D", "D. Space and exposure", ["Variation inside a cell", "Confinement strength", "The dispersion step",
                                   "Exposure weighting"]),
    ("E", "E. What to measure", ["Stations read daily vs calibration", "Does the kind of station matter?"]),
    ("F", "F. Limits and reproducibility", ["Limitations", "How every number is produced"]),
]


def divider(key):
    k, t, items = next(g for g in GROUPS if g[0] == key)
    global SECTION
    SECTION = "Supporting material  ·  " + t
    s = new(t.split(". ", 1)[1])
    BACKUP[key] = s
    big = s.shapes.add_textbox(Inches(0.6), Inches(1.6), Inches(3.4), Inches(4.6))
    para(big.text_frame, k, 200, True, RGBColor(0xE4, 0xE7, 0xEA), first=True, align=PP_ALIGN.CENTER, space_after=0)
    for i, it in enumerate(items):
        tb = text(s, 4.6, 1.75 + i * (4.9 / max(len(items), 6)), 8.3, 0.5, [(it, 20, False, INK)], name="Section link")
        DIVIDER_LINKS.append((tb, it))
    return s




divider("A")

# A. Data and method
# earlier studies: values extracted from the published papers (and the CEA station for well-covered years)
s = new("What earlier studies found")
bar_chart(s, 0.4, 1.55, 6.4, 4.7,
          ["Katugastota 2012-14", "NBRO 2021", "NBRO 2022", "CEA 2019", "CEA 2020", "CEA 2023"],
          [17.6, 19.6, 22.7, 16.7, 15.3, 18.3], RGBColor(0x5D, 0x6D, 0x7E),
          "Measured PM2.5 means at Kandy (µg/m³)", horizontal=True, size=18)
bar_chart(s, 6.95, 1.55, 6.0, 4.7, ["Biomass burning", "Traffic", "Soil", "Aged sea salt"],
          [14.1, 7.6, 3.8, 3.2], ACCENT, "Share of PM2.5 mass, Katugastota (%)", horizontal=True, size=18)
text(s, 0.5, 6.25, 12.4, 0.5, [("Every mean is above the WHO guideline of 5 µg/m³", 20, False, INK)])
ref(s, "seneviratne", "nirmani", "cea")

s = new("Earlier Kandy studies in detail")
table(s, 0.35, 1.45, [3.0, 3.4, 6.2], [
    ["Study", "What was measured", "Main finding"],
    ["Abeyratne & Ileperuma 2006", "SO2, NO2, O3 by monsoon", "highest in the north-east monsoon; transboundary influence"],
    ["Elangasinghe & Shanthini 2008", "PM10 at 25 roadside sites", "up to 340 µg/m³; 82 % of variance shared with traffic"],
    ["Wickramasinghe et al. 2011", "PM10 and PAHs, 20 sites", "PM10 mean 129 (55 to 221) µg/m³"],
    ["Seneviratne et al. 2017", "PM2.5 composition, 2012-14", "annual 18 to 14 µg/m³; five sources, traffic 7.6 %"],
    ["Senarathna et al. 2024", "PM2.5, one low-cost sensor, 2019", "morning and evening peaks; Sundays and December lowest"],
    ["Nirmani et al. 2025", "PM2.5, 17 stations, 2021-22", "Kandy annual 19.6 and 22.7 µg/m³"],
    ["Attanayake et al. 2025", "machine learning, 24 sensors", "an island-wide PM2.5 surface for Sri Lanka"],
], size=15, head_size=16, row_h=0.6)
ref(s, "seneviratne", "senarathna", "nirmani")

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
    ["Health reference", "annual guideline of 5 µg/m³", "WHO 2021"],
], size=18, head_size=18, row_h=0.55)

s = new("What the data products report")
table(s, 0.35, 1.45, [2.6, 5.6, 4.4], [
    ["Product", "What its paper reports", "Why it matters here"],
    ["GEOS-CF", "0.25° global forecasts; version 1.0 aerosol 20 to 50 % high", "used only after scaling to the sensors"],
    ["ERA5", "hourly, about 31 km, from 1950", "hourly weather everywhere, free"],
    ["CAMS reanalysis", "about 80 km, 3-hourly; smaller biases than earlier reanalyses", "a predictor and the baseline to beat"],
    ["Satellite PM2.5", "monthly 1998-2019 from aerosol depth, a chemistry model and monitors; few monitors in the Global South", "sets the annual level"],
    ["Daily 1 km PM2.5", "2017-2022, gap-free; cross-validated R² 0.91, RMSE 9.2 µg/m³", "an independent cross-check"],
    ["MAIAC", "1 km aerosol optical depth from MODIS", "daily predictor where cloud allows"],
], size=15, head_size=16, row_h=0.7)
ref(s, "geoscf", "era5", "cams", "vand", "wei", "maiac")

s = new("What the method papers established")
table(s, 0.35, 1.45, [3.0, 5.6, 4.0], [
    ["Paper", "What it showed", "How it is used here"],
    ["Lenschow et al. 2001", "Berlin: about half of urban PM10 arrives from outside; roadsides up to 40 % above background", "background plus local increment"],
    ["Barkjohn et al. 2021", "raw PurpleAir reads about 40 % high; ~12,000 day pairs; error 8 to 3 µg/m³ after correction", "corrects the two sensors"],
    ["Ke et al. 2017", "gradient boosting up to 20 times faster at the same accuracy", "the temporal model"],
    ["Romano et al. 2019", "intervals with guaranteed coverage that adapt to the data, if data are exchangeable", "90 % interval, checked at CEA"],
    ["Morawska et al. 2018", "low-cost sensors supplement networks; lower data quality, drift", "why sensors train but do not test"],
], size=15, head_size=16, row_h=0.8)
ref(s, "lenschow", "barkjohn", "lgbm", "conformal", "morawska")

# A4 temporal anchor
s = new("The temporal anchor")
bullets(s, 0.6, 1.65, 6.4, 5.0, [
    "Prior: GEOS-CF PM2.5 over the basin, scaled to the sensors",
    "LightGBM learns the residual from exogenous predictors only (no past concentrations)",
    "Three quantile heads (5th, 50th, 95th) and a conformal interval",
    "Level from the satellite surface, then a factor fitted to the station",
    "Daily and weekly cycles fitted to the station; seasonal swing from the sensors"], size=20)
table(s, 7.3, 1.65, [3.9, 1.9], [
    ["Skill (held out)", "Value"],
    ["Hourly R², month withheld", "0.33"],
    ["Hourly RMSE (µg/m³)", "9.87"],
    ["Daily r, Akurana withheld", "0.52"],
    ["Daily r, Hantana withheld", "0.62"],
    ["Prior alone (same)", "0.31 / 0.38"],
    ["With past values (unused)", "R² 0.58"],
], size=17, head_size=17, row_h=0.52)
text(s, 7.3, 5.55, 5.8, 0.9, [("Past concentrations help only on hours a sensor saw, so they are left out", 17, False, MUTED)])
ref(s, "geoscf", "lgbm", "conformal")

# A5 sensor calibration
s = new("Calibrating the low-cost sensors")
card(s, 0.7, 1.8, 3.8, 2.2, "−5 %", "corrected Akurana sensor vs CEA station (126 shared days)")
card(s, 4.75, 1.8, 3.8, 2.2, "r 0.89", "daily correlation, same days")
card(s, 8.8, 1.8, 3.8, 2.2, "+17 %", "model anchor at the satellite level, same days")
bullets(s, 0.9, 4.4, 11.6, 2.3, [
    "Readings corrected with the US-wide PurpleAir equation (humidity term at 80 %)",
    "The sensors agree with the regulatory instrument; the excess lies in the satellite level",
    "Two sites: Akurana, north of the city (~460 m), and Hantana, on the southern slope (~738 m)"], size=20)
ref(s, "barkjohn", "cea")

# A6 partition
s = new("The local and regional parts")
pic(s, TH / "figures" / "F6_partition.png", 0.4, 1.55, 7.4, 4.9)
table(s, 8.0, 1.7, [3.2, 1.8], [
    ["Local fraction", "Value"],
    ["Delivered, 2019 to 2023", "0.51"],
    ["Single years", "0.49 to 0.52"],
    ["Other cap choices", "0.45 to 0.52"],
    ["48-hour background", "0.56"],
    ["Measured: urban excess", "0.36"],
    ["Measured: CO tracer", "0.53"],
], size=17, head_size=18, row_h=0.55)
text(s, 8.0, 5.7, 5.0, 1.0, [("A property of the decomposition, not a source apportionment", 18, True, INK)])
ref(s, "lenschow", "seneviratne")

s = new("The Kandy valley")
pic(s, TH / "diagrams" / "D11_valley.png", 0.4, 1.5, 8.6, 5.1)
labelled(s, 9.3, 1.8, 3.8, [("Relief", "about 850 m from the valley floor to the Hantana range"),
                            ("Sensors", "Akurana north of the city (~460 m); Hantana on the southern slope (~738 m)"),
                            ("Model domain", "15 by 15 km at 1 km")], size=18, gap=1.45)
ref(s, "srtm")

# ── B. the test at the regulatory station ──
divider("B")

s = new("Why not simply use the station?")
for i, (k, t) in enumerate([
        ("Used", "Its 2019 to mid-2021 record sets the level, the daily and weekly cycles and the interval"),
        ("Kept back", "Its later record is the only independent test at Kandy; feeding it in leaves nothing to test"),
        ("One point", "A single site with a 15-month gap and no published method; the model covers the rest")]):
    card(s, 0.7 + i * 4.1, 1.9, 3.8, 3.6, k, t, big_size=32, label_size=20)
text(s, 0.7, 5.85, 12.0, 0.8, [("Across 86 cities, reading stations daily is the most valuable use: recommended once the record is available under agreement", 19, False, INK)])
ref(s, "cea")

s = new("The level factor")
table(s, 0.7, 1.7, [6.6, 4.9], [
    ["Quantity", "Value"],
    ["Satellite level vs station, all 858 days", "+24 % (21.1 vs 17.0 µg/m³)"],
    ["Factor fitted on Jan 2019 to Jun 2021 (608 days)", "0.80 (0.70 to 0.92)"],
    ["Held-out days after the factor", "−1 % (−21 to +21)"],
    ["Held-out days at the satellite level", "+24 % (−2 to +50)"],
    ["Single-year factors that would match", "0.74 to 1.03"],
    ["Annual means across the factor's interval", "11.9 to 19.3 µg/m³"],
], size=18, head_size=18, row_h=0.62)
text(s, 0.7, 6.2, 12.0, 0.6, [("Even at the low end every year is at least 2.4 times the WHO guideline", 20, False, INK)])
ref(s, "cea", "vand", "who")

v6 = json.loads((REPO / "data" / "processed" / "v6gl03" / "v6gl03_level_check.json").read_text(encoding="utf-8"))
yrs = ["2019", "2020", "2021", "2022", "2023", "2024"]
s = new("The station's 2022 restart")
bars_chart(s, 0.4, 1.5, 8.4, 5.0, yrs,
     [("CEA station", [v6["R3_station_matched_month_mean"][y] for y in yrs], INK),
      ("Satellite (V6.GL.03), same months", [v6["R3_sat_matched_month_mean"][y] for y in yrs], GREY)],
     "Mean PM2.5 over matched months (µg/m³)", size=16)
card(s, 9.1, 1.7, 3.9, 2.0, "1.36 ×", "station / satellite after the restart (1.05 to 1.77)", big_size=36)
bullets(s, 9.1, 4.0, 4.0, 2.7, ["Gap: Jul 2021 to Oct 2022", "Possible change of instrument or calibration", "Question sent to CEA"], size=19)
ref(s, "cea", "vand")

s = new("Against simpler estimates")
table(s, 0.5, 1.6, [3.6, 1.9, 2.4, 1.9, 2.5], [
    ["Held-out days (250)", "Daily r", "Within-month r", "RMSE", "Field advantage"],
    ["Reconstruction", "0.54", "0.75", "8.62", "-"],
    ["Station's monthly climatology", "0.11", "0.00", "9.98", "+25 (−6 to +74)"],
    ["Scaled GEOS-CF", "0.44", "0.35", "8.87", "+4 (−19 to +36)"],
    ["Scaled CAMS reanalysis", "0.57", "0.53", "7.61", "−16 (−34 to +2)"],
], size=18, head_size=17, row_h=0.65)
bullets(s, 0.7, 5.05, 12.0, 1.7, [
    "Advantage: paired daily squared error, (µg/m³)², 95 % interval from a bootstrap over weeks",
    "Rule written in advance: no interval excludes zero, so no day-to-day skill beyond the season"], size=18)
ref(s, "cams", "geoscf", "cea")

vs = json.loads((DEC / "year_varying_season_2026_10_26.json").read_text(encoding="utf-8"))["periods"]
plab = {"P1_2019": "2019", "P2_2020": "2020", "P3_2021H1": "2021 H1", "P4_2022-10_2023-08": "Oct 22-Aug 23",
        "P5_2024": "2024", "P6_2025-01_08": "2025"}
s = new("The seasonal swing, period by period")
bars_chart(s, 0.4, 1.5, 9.0, 5.1, [plab[k] for k in plab],
     [("CEA station", [vs[k]["monthly_maxmin"]["obs"] for k in plab], INK),
      ("Delivered field", [vs[k]["monthly_maxmin"]["V0"] for k in plab], ACCENT),
      ("Season from background", [vs[k]["monthly_maxmin"]["V3"] for k in plab], GREY)],
     "Highest / lowest monthly mean", size=15, number_format="0.0")
bullets(s, 9.6, 1.8, 3.5, 4.8, ["The station's swing varies by year; the field's is fixed",
                                "Background season better in 6 of 6 periods",
                                "Exploratory: all years seen, needs a registered test"], size=18)
ref(s, "cea", "geoscf")

d19 = pd.read_csv(DEC / "kandy_cea_baseline_tournament_daily.csv", parse_dates=["day"])
d19 = d19[d19.day.dt.year == 2019].groupby(d19.day.dt.month)[["obs", "field"]].mean()
mon = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
s = new("2019 month by month")
bars_chart(s, 0.4, 1.5, 9.0, 5.1, mon, [("CEA station", [round(float(v), 1) for v in d19.obs], INK),
                                  ("Reconstruction", [round(float(v), 1) for v in d19.field], ACCENT)],
     "Monthly mean PM2.5, 2019 (µg/m³)", size=13, number_format="0")
bullets(s, 9.6, 1.7, 3.5, 4.9, ["Station: highest Mar-Apr, lowest Dec",
                                "Senarathna 2024: December lowest in 2019",
                                "Seneviratne 2017: highest Mar-Apr",
                                "The field misses December: its season comes from the sensors"], size=17)
ref(s, "cea", "senarathna", "seneviratne")

s = new("Refitting the daily cycle")
table(s, 0.6, 1.6, [5.4, 2.6, 2.6, 1.6], [
    ["Held-out hours", "Before (sensors)", "After (station)", "Station"],
    ["Shape correlation", "0.71", "0.98", "-"],
    ["Night / midday", "1.12", "0.79", "0.78"],
    ["Morning peak / midday", "1.53", "1.59", "1.66"],
    ["Hourly r", "0.51", "0.56", "-"],
    ["Hourly RMSE (µg/m³)", "11.8", "11.4", "-"],
    ["Daily r", "0.54", "0.53", "-"],
], size=18, head_size=17, row_h=0.6)
text(s, 0.6, 6.05, 12.2, 0.7, [("Adopted under a rule set beforehand: hourly error down, night ratio error halved, daily r not worse by > 0.02", 18, False, INK)])
ref(s, "cea")

wk = json.loads((DEC / "weekly_cycle_test.json").read_text(encoding="utf-8"))["w"]
bands = ["night", "morning", "midday", "evening"]
s = new("The weekly rhythm")
bars_chart(s, 0.4, 1.5, 8.6, 5.0, [b.capitalize() for b in bands],
     [("Sunday or holiday", [wk[f"rest|{b}"] for b in bands], ACCENT),
      ("Saturday", [wk[f"saturday|{b}"] for b in bands], GREY)],
     "Factor relative to a working day", size=16, number_format="0.00")
card(s, 9.3, 1.7, 3.7, 2.1, "0.118 → 0.062", "held-out error of the weekly profile", big_size=28)
bullets(s, 9.3, 4.1, 3.8, 2.5, ["Fitted on 2019 to mid-2021", "Annual means move by 0.1 % or less", "Poya days count as holidays"], size=18)
ref(s, "cea", "seneviratne")

s = new("The interval in detail")
table(s, 0.5, 1.55, [5.4, 2.6, 2.6], [
    ["Held-out hours", "Quantiles only", "Delivered"],
    ["Coverage of the 90 % interval", "68.7 %", "87.1 %"],
    ["Below / above", "13.6 / 17.7 %", "4.5 / 8.5 %"],
    ["Mean width (µg/m³)", "26.3", "38.6"],
    ["Widening factor", "-", "× 1.55"],
], size=18, head_size=17, row_h=0.55)
table(s, 0.5, 4.5, [2.1] * 6, [
    ["Delivered", "Dec-Feb", "Mar-May", "Jun-Aug", "Sep-Nov", "Above 35"],
    ["Coverage", "89.3 %", "91.1 %", "71.9 %", "90.4 %", "77.1 %"],
], size=18, head_size=17, row_h=0.55)
text(s, 0.5, 5.75, 12.4, 0.9, [("Too narrow in the south-west monsoon and on polluted hours (628 hours above 35 µg/m³); daily means 95.6 % covered", 18, False, INK)])
ref(s, "conformal", "cea")

s = new("The December 2022 episode")
pic(s, PAPER / "F_episode.png", 0.3, 1.5, 8.8, 5.1)
table(s, 9.3, 1.7, [1.6, 1.25, 1.25], [
    ["Day", "Station", "Field"],
    ["7 Dec", "66.9", "46.3"],
    ["10 Dec", "44.0", "20.9"],
    ["11 Dec", "34.6", "19.8"],
], size=18, head_size=17, row_h=0.6)
text(s, 9.3, 4.4, 3.8, 2.2, [("Timing caught, peak under-estimated; the model reads it as regional", 18, False, INK)])
ref(s, "cea", "geoscf")

s = new("Humidity correction test")
card(s, 0.7, 1.8, 3.8, 2.2, "0.51 vs 0.54", "daily r: hourly vs constant humidity", big_size=32)
card(s, 4.75, 1.8, 3.8, 2.2, "+10.8", "paired daily error, worse (6.8 to 15.1)", big_size=32)
card(s, 8.8, 1.8, 3.8, 2.2, "0.54", "local fraction under hourly humidity", big_size=32)
bullets(s, 0.9, 4.4, 11.6, 2.3, [
    "The anchor was rebuilt from the start with an hourly-humidity correction of the sensors",
    "It tracks the station less well, so the constant correction is kept"], size=20)
ref(s, "barkjohn", "cea")

s = new("After 2023")
card(s, 0.7, 1.8, 3.8, 2.2, "r 0.73", "daily, 2024 to 2026 (203 days)", big_size=36)
card(s, 4.75, 1.8, 3.8, 2.2, "−38 %", "level vs station (15.7 vs 25.6 µg/m³)", big_size=36)
card(s, 8.8, 1.8, 3.8, 2.2, "Not used", "for any result in the thesis", big_size=36)
bullets(s, 0.9, 4.4, 11.6, 2.3, [
    "Day-to-day timing from the island's regional monitoring network",
    "The level gap matches the station's step after its restart"], size=20)
ref(s, "cea")

# ── C. other evidence ──
divider("C")

s = new("Other records at Kandy")
table(s, 0.5, 1.6, [4.4, 3.6, 4.2], [
    ["Record", "Comparison", "Result"],
    ["NBRO station, daily 2021-22", "daily r; within month", "0.40; 0.29"],
    ["NBRO station, daily 2021-22", "monthly shape r", "0.77"],
    ["NBRO station, annual", "field vs station", "−26 % / −30 %"],
    ["Published low-cost site (2022-23)", "field vs site", "−11 %"],
    ["Akurana sensor withheld", "daily r", "0.52"],
    ["Hantana sensor withheld", "daily r", "0.62"],
], size=18, head_size=17, row_h=0.6)
text(s, 0.5, 6.0, 12.2, 0.7, [("The records disagree with each other about the level by more than with the field", 19, False, INK)])
ref(s, "nirmani", "seneviratne")

s = new("Our results beside published studies")
table(s, 0.35, 1.45, [2.4, 5.0, 5.2], [
    ["Feature", "Published", "This study"],
    ["Daily cycle", "morning and evening peaks, afternoon low (Senarathna 2024)", "peaks at 07:00 and 18:00; lowest in the deep night at CEA"],
    ["Week", "Sundays lowest (Senarathna 2024)", "rest-day mornings 0.87 of a working day"],
    ["Season", "highest Mar-Apr (Seneviratne 2017); NE monsoon high (Abeyratne 2006)", "field highest Dec-Feb; station varies by year"],
    ["Level", "14 to 18 (2012-14); 19.6 and 22.7 (2021-22)", "basin 13.6 to 16.8; station 15 to 18 (2019-23)"],
    ["Sources", "traffic 7.6 %, biomass burning 14.1 % (Seneviratne 2017)", "local increment about half; not a source share"],
], size=15, head_size=16, row_h=0.8)
ref(s, "senarathna", "seneviratne", "abeyratne", "nirmani")

s = new("Kandy against air-quality standards")
bars_chart(s, 0.4, 1.5, 7.6, 5.1, ["2019", "2020", "2021", "2022", "2023"],
     [("Reconstructed annual mean", [15.8, 15.2, 13.6, 14.9, 16.8], ACCENT)],
     "Annual basin-mean PM2.5 (µg/m³)", size=16, number_format="0.0")
table(s, 8.3, 1.7, [3.2, 1.6], [
    ["Annual PM2.5", "µg/m³"],
    ["WHO guideline (2021)", "5"],
    ["WHO interim target 4", "10"],
    ["WHO interim target 3", "15"],
    ["WHO interim target 2", "25"],
    ["WHO interim target 1", "35"],
    ["Sri Lanka standard", "25"],
], size=17, head_size=17, row_h=0.55)
text(s, 8.3, 5.75, 4.8, 0.9, [("Above the WHO guideline every year; within the national standard", 17, False, INK)])
ref(s, "who", "seneviratne")

s = new("Ten monitored cities")
pic(s, PAPER / "F7_scorecard.png", 0.3, 1.5, 8.6, 5.1)
table(s, 9.1, 1.7, [2.5, 1.5], [
    ["Withheld stations", "Median"],
    ["Seasonal r", "0.98"],
    ["Daily-cycle r", "0.90"],
    ["Spatial rank", "0.39"],
    ["Built-up layer", "0.39"],
    ["Level bias", "7.6 %"],
], size=17, head_size=17, row_h=0.55)
text(s, 9.1, 5.2, 3.9, 1.4, [("Cycles as good as the anchor stations' own; space no better than a free layer", 16, False, INK)])

# ── D. space and exposure ──
divider("D")

s = new("Variation inside a cell")
pic(s, PRES / "figures" / "P4_withinpixel_left.png", 0.5, 1.5, 4.8, 5.1)
pic(s, TH / "figures" / "F3_2_transect.png", 5.5, 1.5, 7.5, 4.4)
text(s, 5.5, 6.0, 7.4, 0.7, [("A roadside survey: 110 to about 4 µg/m³ (PM10) within 300 m", 18, False, INK)])
ref(s, "elang")

s = new("Confinement strength")
table(s, 0.7, 1.7, [4.6, 2.4, 2.4, 2.4], [
    ["Confinement setting", "None", "Prior", "Three times"],
    ["Held-out daily r at CEA", "0.54", "0.54", "0.54"],
    ["Night contrast (p90/p10)", "1.05", "1.09", "1.25"],
    ["Annual contrast (p90/p10)", "1.06", "1.07", "1.15"],
    ["Exposure uplift (%)", "5.2", "5.7", "6.5"],
], size=18, head_size=17, row_h=0.65)
text(s, 0.7, 5.3, 12.0, 1.2, [("The station cannot see the confinement: the map's contrast, above all at night, comes from the prior", 20, False, INK)])
ref(s, "srtm")

s = new("The dispersion step")
card(s, 0.7, 1.8, 3.8, 2.2, "0.37 → 0.27", "rank agreement, ten cities, with dispersion", big_size=30)
card(s, 4.75, 1.8, 3.8, 2.2, "3 of 23", "cities where kriging beat a built-up layer", big_size=30)
card(s, 8.8, 1.8, 3.8, 2.2, "0.13", "rank of a global 1 km satellite product", big_size=30)
bullets(s, 0.9, 4.4, 11.6, 2.3, [
    "Wind-steered dispersion lowered agreement, so it was removed from the delivered field",
    "Neither interpolation nor satellite products rank neighbourhoods usefully"], size=20)
ref(s, "wei")

s = new("Exposure weighting")
card(s, 0.7, 1.8, 3.8, 2.2, "+1.6 %", "population weighting alone", big_size=36)
card(s, 4.75, 1.8, 3.8, 2.2, "+5.7 %", "with an in-vehicle factor of 1.5", big_size=36)
card(s, 8.8, 1.8, 3.8, 2.2, "None", "attributable deaths reported", big_size=36)
bullets(s, 0.9, 4.4, 11.6, 2.3, [
    "Commuters spend part of the day in traffic, where exposure is higher",
    "A burden estimate needs a settled level and age-specific mortality first"], size=20)
ref(s, "census", "wb", "who")

# ── E. what to measure ──
divider("E")

s = new("Stations read daily vs calibration")
bars_chart(s, 0.4, 1.5, 8.4, 5.1, ["1", "2", "5", "8"],
     [("Read every day", [42.1, 53.3, 58.4, 60.9], INK), ("Used to calibrate only", [10.7, 11.0, 11.5, 11.5], GREY)],
     "Reduction in daily error (%), by number of stations", size=16, number_format="0")
bullets(s, 9.1, 1.8, 4.0, 4.8, ["86 cities, full networks", "Median of each city's gain", "The gain flattens after a few stations"], size=19)

s = new("Does the kind of station matter?")
pic(s, TH / "figures" / "FA_like_for_like.png", 0.4, 1.5, 8.4, 5.1)
bullets(s, 9.0, 1.8, 4.1, 4.8, [
    "Used the same way, local stations and a regional background are worth about the same",
    "A post hoc re-analysis of registered tests",
    "Needs a fresh registered test"], size=19)

# ── F. limits and reproducibility ──
divider("F")

s = new("Limitations")
bullets(s, 0.8, 1.7, 11.8, 5.0, [
    "One regulatory station sets the level; its method and siting are not published",
    "The held-out record is short (250 days) and follows a restart",
    "The seasonal swing is too large; the fix is not yet confirmed",
    "The 1 km pattern is assumed and untested; no network samples the basin",
    "The interval is too narrow on polluted hours and in the south-west monsoon",
    "CEA results are provisional until the data agreement is signed"], size=21)

s = new("How every number is produced")
bullets(s, 0.8, 1.7, 7.0, 5.0, [
    "Every number in the thesis is generated from result files at each build (3,247 checked values)",
    "The build stops if any value differs from a fresh run",
    "Tests registered before scoring on the Open Science Framework",
    "Code, data sources and steps recorded for an independent rerun"], size=20)
card(s, 8.3, 2.4, 4.5, 2.6, "3,247", "values regenerated and checked at every build", big_size=44)

# index slide: satellite photograph, then one clickable box per group; every backup slide links back here
photo_left(INDEX, PHOTO_MODIS, 4.4, "Image: NASA MODIS, 22 Feb 2025, public domain")
column_title(INDEX, 4.7, 8.4, top=0.3)
for p_ in INDEX.shapes.title.text_frame.paragraphs:
    for r_ in p_.runs:
        r_.font.size = Pt(40)
entries = [(k, t.split(". ", 1)[1], BACKUP[k]) for k, t, _ in GROUPS] + [("Ref.", "Reference list", list(prs.slides)[REFS_FIRST_POS - 1])]
for i, (k, t, target) in enumerate(entries):
    x = 4.85 + (i % 2) * 4.1
    y = 1.55 + (i // 2) * 1.3
    c = card(INDEX, x, y, 3.9, 1.12, k, t, big_size=24, label_size=17, boxed=True)
    c.click_action.target_slide = target
text(INDEX, 4.85, 6.85, 8.0, 0.4, [("Click a group to jump to it; every backup slide links back here", 14, False, MUTED)])
by_title = {sl.shapes.title.text_frame.text: sl for sl in prs.slides if sl.shapes.title is not None}
for tb, it in OUTLINE_LINKS:
    tb.click_action.target_slide = by_title[it]
for tb, it in DIVIDER_LINKS:
    if it in by_title:
        tb.click_action.target_slide = by_title[it]
        for r_ in tb.text_frame.paragraphs[0].runs:
            r_.font.underline = True
for sl in list(prs.slides)[BACKUP_FIRST:]:
    tb = text(sl, 11.6, 0.15, 1.6, 0.4, [("◀ Index", 14, False, MUTED)], name="Back to index")
    tb.text_frame.paragraphs[0].alignment = PP_ALIGN.RIGHT
    tb.click_action.target_slide = INDEX

prs.save(str(OUT))
print("wrote", OUT, "slides", len(prs.slides))
