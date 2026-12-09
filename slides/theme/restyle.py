"""Restyle the CSBB dataviz deck in a TU Delft theme (A, B or C).

    python restyle.py IN.pptx OUT.pptx THEME [--only v1,v12,...]

* Hidden slides are left alone and do not count for the slide number.
* Pictures, videos, tables and groups are never moved or resized.
* Re-running is safe: shapes this script adds are named "thm_*" and are removed first.
"""
import re, sys, copy, math
from lxml import etree
from pptx import Presentation
from pptx.util import Emu, Pt, Inches
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE, MSO_SHAPE_TYPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.dml import MSO_LINE
from pptx.opc.constants import RELATIONSHIP_TYPE as RT

A_NS = "http://schemas.openxmlformats.org/drawingml/2006/main"
P_NS = "http://schemas.openxmlformats.org/presentationml/2006/main"
qa = lambda t: "{%s}%s" % (A_NS, t)
IN = 914400

CYAN, DBLUE, DGREEN = "00A6D6", "0C2340", "009B77"
YELLOW, ORANGE, PINK, PURPLE, LGREEN = "FFB81C", "EC6842", "EF60A3", "6F1D77", "6CC24A"
INK, MUTED, TRACK = "1A1A1A", "5C6670", "E3E8EE"

# blocks in visible-slide numbers (first, last, short name)
BLOCKS = [(1, 4, "Why"), (5, 11, "Where"), (12, 37, "Plots"), (38, 54, "Aesthetics"), (55, 59, "Project")]

THEMES = {
    "A": dict(name="Clean Delft", major="Roboto Slab", minor="Arial", title_col=DBLUE, title_sz=32, div_sz=48,
              bar=[CYAN] * 5, num_col=CYAN, logo="bl", accent="pill", divider="pill"),
    "B": dict(name="Delft Blocks", major="Arial", minor="Arial", title_col=DBLUE, title_sz=30, div_sz=48, title_bold=True,
              bar=[DBLUE] * 5, num_col=DBLUE, logo="tr", accent="band", divider="cyan"),
    "C": dict(name="Delft Doodle", major="Roboto Slab", minor="Arial", title_col=DBLUE, title_sz=32, div_sz=48,
              bar=[CYAN, YELLOW, DGREEN, PINK, ORANGE], num_col=DBLUE, logo="bl", accent="doodle", divider="blob"),
}

KEEP_FONTS = re.compile(r"(courier|consol|menlo|mono|symbol|wingding|webdings|cambria math)", re.I)
SIZES = [10, 11, 12, 14, 16, 18, 20, 24, 28, 32, 36, 40, 48, 54, 60, 72, 96]

# British spelling (whole words; runs with links or web addresses are skipped)
SPELL = [(r"\b([Vv])isuali[z]ation", r"\1isualisation"), (r"\b([Vv])isuali[z](e|ed|es|ing)\b", r"\1isualis\2"),
         (r"\b([Cc])olor[- ]?blind(ness|edness)?\b", lambda m: m.group(1) + "olour-blind" + (m.group(2) or "")),
         (r"\b([Cc])olormap(s)?\b", lambda m: m.group(1) + "olour map" + (m.group(2) or "")),
         (r"\b([Cc])olor(s|ed|ing|ful)?\b", lambda m: m.group(1) + "olour" + (m.group(2) or "")),
         (r"\b([Gg])r[ae]y[- ]scale\b", r"\1reyscale"), (r"\b([Gg])rayscale\b", r"\1reyscale"), (r"\b([Gg])ray\b", r"\1rey"),
         (r"\b([Cc])enter(s|ed)?\b", lambda m: m.group(1) + "entre" + (m.group(2) or "")),
         (r"\b([Aa])naly[z](e|ed|es|ing)\b", r"\1nalys\2"), (r"\b([Bb])ehavior", r"\1ehaviour"),
         (r"\b([Oo])ptimi[z](e|ed|es|ing|ation)\b", r"\1ptimis\2")]


def hexc(s):
    return RGBColor.from_string(s)


def tint(hx, f):
    """mix colour with white: f=0 -> colour, f=1 -> white"""
    r, g, b = (int(hx[i:i + 2], 16) for i in (0, 2, 4))
    return "%02X%02X%02X" % tuple(round(c + (255 - c) * f) for c in (r, g, b))


# ------------------------------------------------------------------ theme part
def set_theme(prs, th):
    part = prs.slide_master.part.part_related_by(RT.THEME)
    root = etree.fromstring(part.blob)
    cs = root.find(".//" + qa("clrScheme"))
    want = {"dk1": INK, "lt1": "FFFFFF", "dk2": DBLUE, "lt2": "EEF2F6", "accent1": CYAN, "accent2": DBLUE,
            "accent3": DGREEN, "accent4": YELLOW, "accent5": PINK, "accent6": PURPLE, "hlink": "0076A8", "folHlink": PURPLE}
    cs.set("name", "TU Delft")
    for k, v in want.items():
        el = cs.find(qa(k))
        for c in list(el):
            el.remove(c)
        etree.SubElement(el, qa("srgbClr")).set("val", v)
    fs = root.find(".//" + qa("fontScheme"))
    fs.set("name", "TU Delft")
    fs.find(qa("majorFont")).find(qa("latin")).set("typeface", th["major"])
    fs.find(qa("minorFont")).find(qa("latin")).set("typeface", th["minor"])
    part._blob = etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone=True)


# ------------------------------------------------------------------ text helpers
def runs_of(shape):
    if not shape.has_text_frame:
        return []
    return [r for p in shape.text_frame.paragraphs for r in p.runs]


def all_text_shapes(shapes):
    for sh in shapes:
        if sh.shape_type == MSO_SHAPE_TYPE.GROUP:
            yield from all_text_shapes(sh.shapes)
        elif sh.has_text_frame:
            yield sh


def fix_spelling(run):
    t = run.text
    if not t or "http" in t or ".org" in t or ".com" in t or "www." in t or "brewer" in t.lower():
        return
    if run.hyperlink is not None and run.hyperlink.address:
        return
    new = t
    for pat, rep in SPELL:
        new = re.sub(pat, rep, new)
    if new != t:
        run.text = new


def body_font(run):
    rpr = run._r.find(qa("rPr"))
    if rpr is None:
        return
    for tag in ("latin", "ea", "cs"):
        el = rpr.find(qa(tag))
        if el is not None and not KEEP_FONTS.search(el.get("typeface", "")) and not el.get("typeface", "").startswith("+"):
            rpr.remove(el)
    sz = rpr.get("sz")
    if sz:
        v = int(sz) / 100
        snap = min(SIZES, key=lambda s: (abs(s - v), s))
        rpr.set("sz", str(int(snap * 100)))


def style_title(shape, th, size):
    try:
        shape.fill.background()
    except Exception:
        pass
    for p in shape.text_frame.paragraphs:
        for r in p.runs:
            r.font.name = "+mj-lt"
            r.font.size = Pt(size)
            r.font.color.rgb = hexc(th["title_col"])
            r.font.bold = th.get("title_bold", False)
            rpr = r._r.find(qa("rPr"))
            for tag in ("ea", "cs"):
                el = rpr.find(qa(tag))
                if el is not None:
                    rpr.remove(el)
    bp = shape.text_frame._txBody.find(qa("bodyPr"))
    for c in list(bp):            # no shrink-on-overflow: one fixed title size
        if c.tag in (qa("normAutofit"), qa("spAutoFit")):
            bp.remove(c)


def geom(sh, left=None, top=None, width=None, height=None):
    """set position/size; first copies inherited values, so a placeholder never ends up with half an xfrm"""
    l, t, w, h = sh.left, sh.top, sh.width, sh.height
    sh.left, sh.top, sh.width, sh.height = (Emu(int(left if left is not None else l)), Emu(int(top if top is not None else t)),
                                            Emu(int(width if width is not None else w)), Emu(int(height if height is not None else h)))


def no_autofit(sh):
    bp = sh.text_frame._txBody.find(qa("bodyPr"))
    for c in list(bp):
        if c.tag in (qa("normAutofit"), qa("spAutoFit")):
            bp.remove(c)


# ------------------------------------------------------------------ text measuring (Liberation Sans = Arial metrics)
from PIL import ImageFont
_FONTS = {}
def _font(kind, pt):
    path = {"slab": "/root/.fonts/RobotoSlab.ttf", "arial": "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
            "arialb": "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"}[kind]
    k = (kind, pt)
    if k not in _FONTS:
        _FONTS[k] = ImageFont.truetype(path, int(round(pt * 10)))
    return _FONTS[k]


def text_w_in(t, kind, pt):
    """width of one line of text in inches"""
    return _font(kind, pt).getlength(t) / 10 / 72


def title_lines(title, size):
    inner = title.width / IN - 0.2
    n = 0
    for p in title.text_frame.paragraphs:
        t = "".join(r.text for r in p.runs).strip()
        if not t:
            continue
        n += max(1, math.ceil(text_w_in(t, "slab", size) / max(inner, 0.5)))
    return max(n, 1)


def fit_labels(slide):
    """short one-line labels that Arial makes wider than their box: shrink the font until it fits"""
    for sh in slide.shapes:
        if not sh.has_text_frame or sh.is_placeholder or sh.name.startswith("thm"):
            continue
        paras = [p for p in sh.text_frame.paragraphs if "".join(r.text for r in p.runs).strip()]
        if len(paras) != 1 or len("".join(r.text for r in paras[0].runs)) > 40:
            continue
        runs = [r for r in paras[0].runs if r.text]
        if not runs:
            continue
        tf = sh.text_frame
        inner = (sh.width - (tf.margin_left or 91440) - (tf.margin_right or 91440)) / IN
        t = "".join(r.text for r in runs)
        size = runs[0].font.size.pt if runs[0].font.size else 18
        if " " in t.strip() and tf.word_wrap is not False:
            continue                      # multi-word text that may wrap: leave it
        while size > 10 and text_w_in(t, "arialb" if runs[0].font.bold else "arial", size) > inner:
            size -= 1
        if runs[0].font.size and size < runs[0].font.size.pt:
            for r in runs:
                r.font.size = Pt(size)


def content_rects(slide, skip=()):
    """rectangles (inches) of the slide's own content: pictures, media, tables, groups, text with text"""
    out = []
    for sh in slide.shapes:
        if sh.name.startswith("thm") or sh in skip or sh.width is None:
            continue
        if sh.has_text_frame and not sh.text_frame.text.strip() and sh.shape_type != MSO_SHAPE_TYPE.PICTURE:
            continue
        out.append((sh.left / IN, sh.top / IN, (sh.left + sh.width) / IN, (sh.top + sh.height) / IN, sh))
    return out


def hits(rect, rects, pictures_only=False):
    x0, y0, x1, y1 = rect
    for a0, b0, a1, b1, sh in rects:
        if pictures_only and sh.shape_type not in (MSO_SHAPE_TYPE.PICTURE, MSO_SHAPE_TYPE.GROUP, MSO_SHAPE_TYPE.MEDIA):
            continue
        if a0 < x1 and a1 > x0 and b0 < y1 and b1 > y0:
            return True
    return False


# ------------------------------------------------------------------ drawing helpers
def box(slide, kind, x, y, w, h, fill=None, line=None, name="thm", lw=None, dash=None, adj=None, back=False, alpha=None):
    sh = slide.shapes.add_shape(kind, Emu(int(x * IN)), Emu(int(y * IN)), Emu(int(w * IN)), Emu(int(h * IN)))
    sh.name = name
    if fill:
        sh.fill.solid(); sh.fill.fore_color.rgb = hexc(fill)
        if alpha is not None:
            sf = sh.fill._xPr.find(qa("solidFill"))
            etree.SubElement(sf.find(qa("srgbClr")), qa("alpha")).set("val", str(int(alpha * 100000)))
    else:
        sh.fill.background()
    if line:
        sh.line.color.rgb = hexc(line); sh.line.width = Pt(lw or 1)
        if dash:
            sh.line.dash_style = dash
    else:
        sh.line.fill.background()
    if adj is not None:
        sh.adjustments[0] = adj
    sh.shadow.inherit = False
    if sh.has_text_frame:
        sh.text_frame.text = ""
    if back:
        to_back(slide, sh)
    return sh


def text(slide, x, y, w, h, s, size, col, bold=False, font="+mn-lt", align=PP_ALIGN.LEFT, name="thm_txt", anchor=MSO_ANCHOR.TOP, alpha=None, spacing=None):
    tb = slide.shapes.add_textbox(Emu(int(x * IN)), Emu(int(y * IN)), Emu(int(w * IN)), Emu(int(h * IN)))
    tb.name = name
    tf = tb.text_frame; tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = anchor
    p = tf.paragraphs[0]; p.alignment = align
    r = p.add_run(); r.text = s
    r.font.size = Pt(size); r.font.bold = bold; r.font.name = font; r.font.color.rgb = hexc(col)
    rpr = r._r.find(qa("rPr"))
    if alpha is not None:
        etree.SubElement(rpr.find(qa("solidFill")).find(qa("srgbClr")), qa("alpha")).set("val", str(int(alpha * 100000)))
    if spacing:
        rpr.set("spc", str(spacing))
    return tb


def to_back(slide, sh):
    tree = slide.shapes._spTree
    tree.remove(sh._element)
    tree.insert(2, sh._element)


def wave(slide, x0, x1, y, amp, periods, col, lw=2.0, name="thm_wave", dash=MSO_LINE.DASH):
    n = 60
    pts = [(x0 + (x1 - x0) * i / n, y + amp * math.sin(2 * math.pi * periods * i / n)) for i in range(n + 1)]
    fb = slide.shapes.build_freeform(Emu(int(pts[0][0] * IN)), Emu(int(pts[0][1] * IN)), scale=1.0)
    fb.add_line_segments([(Emu(int(px * IN)), Emu(int(py * IN))) for px, py in pts[1:]], close=False)
    sh = fb.convert_to_shape()
    sh.name = name
    sh.fill.background(); sh.line.color.rgb = hexc(col); sh.line.width = Pt(lw); sh.line.dash_style = dash
    sh.shadow.inherit = False
    return sh


# ------------------------------------------------------------------ decorations
BAR_X, BAR_W, BAR_Y0, BAR_Y1 = 13.19, 0.05, 0.42, 6.86
SAFE_R = 12.95          # nothing of the content may reach right of this (text only is moved)


def block_of(v):
    for i, (a, b, n) in enumerate(BLOCKS):
        if a <= v <= b:
            return i
    return len(BLOCKS) - 1


def progress(slide, v, N, th):
    L = BAR_Y1 - BAR_Y0
    box(slide, MSO_SHAPE.ROUNDED_RECTANGLE, BAR_X, BAR_Y0, BAR_W, L, fill=TRACK, name="thm_bar_track", adj=0.5)
    for i, (a, b, n) in enumerate(BLOCKS):
        if v < a:
            break
        y = BAR_Y0 + (a - 1) / N * L
        h = (min(v, b) - a + 1) / N * L
        box(slide, MSO_SHAPE.ROUNDED_RECTANGLE, BAR_X, y, BAR_W, h, fill=th["bar"][i], name="thm_bar_fill", adj=0.5)
    for i, (a, b, n) in enumerate(BLOCKS[1:], 1):        # small ticks where a new block starts
        y = BAR_Y0 + (a - 1) / N * L
        done = v >= a
        d = 0.11
        box(slide, MSO_SHAPE.OVAL, BAR_X + BAR_W / 2 - d / 2, y - d / 2, d, d, fill=th["bar"][i] if done else "FFFFFF",
            line=th["bar"][i] if done else "B8C2CC", lw=1.0, name="thm_bar_tick")
    text(slide, 12.78, 6.95, 0.55, 0.3, str(v), 14, th["num_col"], bold=True, font="+mj-lt", align=PP_ALIGN.RIGHT, name="thm_num")


LOGO_DIR = __import__("os").path.join(__import__("os").path.dirname(__import__("os").path.abspath(__file__)), "logo")
LOGO_H = 0.35                     # inches; the file is 509 x 211 px, never stretched


def logo(slide, where, on_dark=False):
    w = LOGO_H * 509 / 211
    x, y = {"bl": (0.42, 6.98), "tr": (12.62 - w, 0.22)}[where]
    if hits((x, y, x + w, y + LOGO_H), content_rects(slide), pictures_only=True):
        return None                     # a picture already sits there: no logo on this slide
    f = "tudelft_white.png" if on_dark else "tudelft_reg.png"
    pic = slide.shapes.add_picture(__import__("os").path.join(LOGO_DIR, f), Emu(int(x * IN)), Emu(int(y * IN)), height=Emu(int(LOGO_H * IN)))
    pic.name = "thm_logo"
    return pic


def kind_of(slide, v, title):
    if v == 1:
        return "title"
    has_media = any(sh.shape_type in (MSO_SHAPE_TYPE.PICTURE, MSO_SHAPE_TYPE.MEDIA, MSO_SHAPE_TYPE.TABLE,
                                      MSO_SHAPE_TYPE.GROUP, MSO_SHAPE_TYPE.CHART) or getattr(sh, "has_table", False)
                    for sh in slide.shapes)
    if slide.slide_layout.name == "Title Slide":
        return "divider"
    if title is not None and not has_media and title.top > 1.7 * IN:
        words = sum(len(s.text_frame.text.split()) for s in slide.shapes if s.has_text_frame and s is not title)
        if words <= 20:
            return "divider"
    return "content"


def restyle_slide(slide, v, N, th):
    tree = slide.shapes._spTree
    for el in [e for e in tree.iterchildren() if (e.find(".//{%s}cNvPr" % P_NS) is not None and
                                                   e.find(".//{%s}cNvPr" % P_NS).get("name", "").startswith("thm"))]:
        tree.remove(el)
    title = slide.shapes.title
    kind = kind_of(slide, v, title)
    bi = block_of(v)

    # fonts, sizes, spelling
    for sh in all_text_shapes(slide.shapes):
        for r in runs_of(sh):
            fix_spelling(r)
            if title is None or sh.shape_id != title.shape_id:
                body_font(r)
    # keep text clear of the progress bar (text-only shapes; never pictures/media)
    for sh in slide.shapes:
        if sh.has_text_frame and sh.shape_type in (MSO_SHAPE_TYPE.TEXT_BOX, MSO_SHAPE_TYPE.AUTO_SHAPE, MSO_SHAPE_TYPE.PLACEHOLDER):
            over = sh.left + sh.width - int(SAFE_R * IN)
            if over > 0 and sh.left < (SAFE_R - 1.0) * IN:
                is_title = title is not None and sh.shape_id == title.shape_id
                room = sh.left - int(0.3 * IN)
                if not is_title and room >= over and not sh.is_placeholder:
                    geom(sh, left=sh.left - over)       # slide it left, keep its width (no new line breaks)
                else:
                    geom(sh, width=int(SAFE_R * IN) - sh.left)

    # source lines at the foot of a slide: Arial is wider than Calibri, so give them 30 % more room to the left
    for sh in slide.shapes:
        if (sh.has_text_frame and not sh.is_placeholder and not sh.name.startswith("thm") and sh.top > 6.5 * IN
                and sh.height < 0.6 * IN and sh.width < 8 * IN and len(sh.text_frame.paragraphs) == 1):
            right = sh.left + sh.width
            want = int(sh.width * 1.3)
            new_left = max(int(1.5 * IN), right - want)
            new_right = min(int(SAFE_R * IN), new_left + want)
            geom(sh, left=new_left, width=new_right - new_left)
            for p in sh.text_frame.paragraphs:
                p.alignment = PP_ALIGN.RIGHT if sh.left > 6 * IN else p.alignment
    fit_labels(slide)
    acc = th["accent"]
    if kind == "content":
        if title is not None:
            style_title(title, th, th["title_sz"])
            title.text_frame.word_wrap = True
            right = 11.3 if th["logo"] == "tr" else SAFE_R
            if title.left + title.width > right * IN:
                geom(title, width=int(right * IN) - title.left)
            tb = (title.top + title.height) / IN
            bp = title.text_frame._txBody.find(qa("bodyPr"))
            top_anchor = bp is None or bp.get("anchor") in (None, "t")
            if acc == "doodle" and top_anchor:
                n = title_lines(title, th["title_sz"])
                lh = th["title_sz"] * 1.2 / 72
                geom(title, height=int((0.1 + n * lh) * IN))
                tb = title.top / IN + 0.05 + n * lh + 0.2      # LibreOffice/PowerPoint put the baseline lower than 1.2 x size
            if acc == "pill":
                box(slide, MSO_SHAPE.ROUNDED_RECTANGLE, title.left / IN + 0.1, tb + 0.02, 0.9, 0.09, fill=CYAN, name="thm_pill", adj=0.5)
            elif acc == "band":
                box(slide, MSO_SHAPE.RECTANGLE, 0, title.top / IN - 0.22, 13.02, title.height / IN + 0.4, fill="E6F6FB", name="thm_band", back=True)
                box(slide, MSO_SHAPE.RECTANGLE, 0, title.top / IN - 0.22, 0.16, title.height / IN + 0.4, fill=CYAN, name="thm_band_edge")
            elif acc == "doodle":
                col = th["bar"][bi]
                d = 0.2
                lh = th["title_sz"] * 1.2 / 72
                yc = title.top / IN + 0.05 + lh / 2 + 0.02
                box(slide, MSO_SHAPE.OVAL, title.left / IN - 0.32, yc - d / 2, d, d, fill=col, name="thm_dot")
                wx0, wx1, wy = title.left / IN + 0.08, title.left / IN + 2.35, tb + 0.06
                if not hits((wx0, wy - 0.12, wx1, wy + 0.1), content_rects(slide, skip=(title,))):
                    wave(slide, wx0, wx1, wy, 0.045, 2.75, col, lw=1.75)
        logo(slide, th["logo"])
    else:
        big = kind in ("divider", "title")
        if title is not None:
            style_title(title, th, th["div_sz"] if kind == "divider" else 40)
        dv = th["divider"]
        if kind == "divider":
            num = "%02d" % (bi + 1)
            if dv == "pill":
                if title is not None:
                    tl, tt = title.left / IN, title.top / IN
                    box(slide, MSO_SHAPE.ROUNDED_RECTANGLE, 0.9, tt - 0.55, 1.2, 0.12, fill=CYAN, name="thm_pill", adj=0.5)
                    text(slide, 0.9, tt - 0.95, 6, 0.3, f"PART {bi + 1} OF {len(BLOCKS)}", 13, CYAN, bold=True, spacing=200)
                    for p in title.text_frame.paragraphs:
                        p.alignment = PP_ALIGN.LEFT
                    geom(title, left=0.82 * IN, width=11.5 * IN)
                    for sh in slide.shapes:
                        if sh.has_text_frame and sh is not title and not sh.name.startswith("thm"):
                            for p in sh.text_frame.paragraphs:
                                p.alignment = PP_ALIGN.LEFT
                            geom(sh, left=0.9 * IN, width=11.4 * IN); no_autofit(sh)
                logo(slide, th["logo"])
            elif dv == "cyan":
                bg = slide.background.fill; bg.solid(); bg.fore_color.rgb = hexc(CYAN)
                text(slide, 8.4, 3.9, 4.4, 3.4, num, 240, "FFFFFF", bold=True, font="+mj-lt", align=PP_ALIGN.RIGHT,
                     name="thm_bignum", alpha=0.25, anchor=MSO_ANCHOR.BOTTOM)
                to_back(slide, slide.shapes[-1])
                text(slide, 0.9, (title.top / IN if title is not None else 3) - 0.6, 6, 0.3, f"PART {bi + 1} OF {len(BLOCKS)}", 13, "FFFFFF", bold=True, spacing=200)
                for sh in slide.shapes:
                    if sh.has_text_frame and not sh.name.startswith("thm"):
                        for p in sh.text_frame.paragraphs:
                            p.alignment = PP_ALIGN.LEFT
                        geom(sh, left=(0.82 if sh is title else 0.9) * IN, width=9.0 * IN); no_autofit(sh)
                for sh in all_text_shapes(slide.shapes):
                    if not sh.name.startswith("thm"):
                        for r in runs_of(sh):
                            r.font.color.rgb = hexc("FFFFFF")
                logo(slide, th["logo"], on_dark=True)
            elif dv == "blob":
                col = th["bar"][bi]
                box(slide, MSO_SHAPE.OVAL, -1.6, -1.9, 6.2, 6.2, fill=tint(col, 0.82), name="thm_blob", back=True)
                box(slide, MSO_SHAPE.OVAL, 10.3, 4.9, 2.2, 2.2, fill=tint(col, 0.65), name="thm_blob2", back=True)
                for i, (c, x, y, d) in enumerate([(CYAN, 11.4, 1.0, 0.28), (YELLOW, 12.1, 1.6, 0.18), (PINK, 11.0, 1.9, 0.14)]):
                    box(slide, MSO_SHAPE.OVAL, x, y, d, d, fill=c, name="thm_dots")
                tt = title.top / IN + title.height / IN if title is not None else 4.0
                wave(slide, 1.0, 9.5, min(tt + 1.25, 6.4), 0.12, 2.5, col, lw=2.25)
                logo(slide, th["logo"])
        else:   # title slide
            for sh in slide.shapes:
                if sh.has_text_frame and sh is not title and not sh.name.startswith("thm") and sh.top < 0.8 * IN:
                    for r in runs_of(sh):
                        r.font.size = Pt(14); r.font.color.rgb = hexc(MUTED)
            if dv == "cyan":
                box(slide, MSO_SHAPE.RECTANGLE, 0, 6.82, 13.02, 0.68, fill="E6F6FB", name="thm_band", back=True)
            elif dv == "blob":
                for c, x, y, d in [(CYAN, 0.55, 1.45, 0.26), (YELLOW, 0.95, 1.2, 0.16), (PINK, 1.2, 1.55, 0.12)]:
                    box(slide, MSO_SHAPE.OVAL, x, y, d, d, fill=c, name="thm_dots")
                wave(slide, 0.9, 5.6, 5.0, 0.1, 2, CYAN, lw=2)
            else:
                if title is not None:
                    cx = (title.left + title.width / 2) / IN
                    box(slide, MSO_SHAPE.ROUNDED_RECTANGLE, cx - 0.6, title.top / IN - 0.3, 1.2, 0.12, fill=CYAN, name="thm_pill", adj=0.5)
            logo(slide, "bl" if th["logo"] == "tr" else th["logo"])
    progress(slide, v, N, th)
    return kind


def run(src, dst, theme, only=None):
    th = THEMES[theme]
    prs = Presentation(src)
    set_theme(prs, th)
    slides = list(prs.slides)
    vis = [s for s in slides if s._element.get("show") != "0"]
    N = len(vis)
    kinds = {}
    for v, s in enumerate(vis, 1):
        if only and v not in only:
            continue
        kinds[v] = restyle_slide(s, v, N, th)
    if only:
        keep = {id(vis[v - 1]) for v in only}
        lst = prs.slides._sldIdLst
        for sid, s in zip(list(lst), slides):
            if id(s) not in keep:
                prs.part.drop_rel(sid.get("{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"))
                lst.remove(sid)
    prs.save(dst)
    return kinds


if __name__ == "__main__":
    a = sys.argv[1:]
    only = None
    if "--only" in a:
        i = a.index("--only"); only = [int(x.strip("v")) for x in a[i + 1].split(",")]; a = a[:i] + a[i + 2:]
    print(run(a[0], a[1], a[2], only))
