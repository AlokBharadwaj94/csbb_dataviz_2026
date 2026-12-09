"""Build csbb_dataviz_2026_v6.pptx: theme C on every visible slide, light text fixes, British spelling.

    python build_v6.py IN.pptx OUT.pptx [changes.txt]
"""
import re, sys
from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE_TYPE
import restyle as R

# light fixes: (visible slide, old text, new text). Written in the original (pre-spelling) form.
EDITS = [
    (13, "What is a plot? ", "What is a plot?"), (13, "Basic elements,", "Basic elements:"), (13, "Other elements,", "Other elements:"),
    (13, "Statistical markers,", "Statistical markers:"), (13, "Number of datapoints", "Number of data points"),
    (31, "KDE with histogram, ", "KDE with histogram"),
    (31, "Violin with box, Violin with swarmplot, Split violin plots etc, ", "Violin with box, violin with swarm plot, split violin plots, etc."),
    (37, "Same data: Different conclusion?", "Same data: different conclusion?"),
    (39, "What is a plot? ", "What is a plot?"), (39, "Basic elements,", "Basic elements:"), (39, "Other elements,", "Other elements:"),
    (39, "Statistical markers,", "Statistical markers:"),
    (41, "What should be the limit(s) of axis?", "What should be the limit(s) of the axis?"),
    (41, "Set as the range of parameter plotted", "Set as the range of the parameter plotted"),
    (41, "(GitHub)| Crudata", "(GitHub) | Crudata"),
    (42, "Cone cells in the eye are affected,", "Cone cells in the eye are affected:"),
    (42, "black&white", "black & white"), (42, "Test on,", "Test on:"), (42, "Dalton colorblind simulator", "DaltonLens colour-blind simulator"),
    (43, "Rainbow colors highlights", "Rainbow colours highlight"),
    (44, "Cyclic: Same start and end", "Cyclic: same start and end"),
    (46, "Use raw-data for analysis; Processed images for visualization only!", "Use raw data for analysis; processed images for visualisation only!"),
    (47, "Do all images show same information? Can you read same information?", "Do all images show the same information? Can you read the same information?"),
    (47, "Color only if needed, & present separate grey-scale channels", "Colour only if needed, and present separate greyscale channels"),
    (48, "Image |Size , Pixel & scaling", "Image | Size, pixels & scaling"),
    (48, "Is information same across all the images? ", "Is the information the same across all the images?"),
    (48, "(bi-linear)", "(bilinear)"), (48, "(bi-cubic)", "(bicubic)"),
    (49, "pro/cons", "pros/cons"),
    (52, "Avoid Pie charts", "Avoid pie charts"), (52, "E.g. Bar chart allows", "E.g. a bar chart allows"),
    (53, "Tick mark? Legend, Error bars", "Tick marks? Legend, error bars"),
    (57, "Your project! ", "Your project!"),
    (57, "15 mins to prepare a visualisation with your groups. (just one PNG file)", "15 min to prepare a visualisation with your group (just one PNG file)"),
    (42, "Partly Borrowed", "Partly borrowed"),   # notes
]
# titles of external sources keep their own spelling
PROTECT = re.compile(r"LocScale|Nature Communications|ColorBrewer|Color Brewer|Story telling with data|data-viz-workshop", re.I)
_fix = R.fix_spelling
def _guarded(run):
    if PROTECT.search(run.text or ""):
        return
    _fix(run)
R.fix_spelling = _guarded

NOTE_SKIP = re.compile(r"data-viz-workshop|http|\.html|\.org|\.com", re.I)


def walk(shapes):
    for sh in shapes:
        if sh.shape_type == MSO_SHAPE_TYPE.GROUP:
            yield from walk(sh.shapes)
        else:
            yield sh


def paragraphs(slide, notes=True):
    for sh in walk(slide.shapes):
        if sh.name.startswith("thm"):
            continue
        if sh.has_text_frame:
            yield from sh.text_frame.paragraphs
        if getattr(sh, "has_table", False) and sh.has_table:
            for row in sh.table.rows:
                for c in row.cells:
                    yield from c.text_frame.paragraphs
    if notes and slide.has_notes_slide:
        yield from slide.notes_slide.notes_text_frame.paragraphs


def ptext(p):
    return "".join(r.text for r in p.runs)


def snapshot(slide):
    return [ptext(p) for p in paragraphs(slide)]


def apply_edit(slide, old, new):
    for p in paragraphs(slide):
        runs = list(p.runs)
        for r in runs:
            if old in r.text:
                r.text = r.text.replace(old, new)
                return True
        t = ptext(p)
        if old in t and runs:                     # spread over several runs: put it in the first run
            runs[0].text = t.replace(old, new)
            for r in runs[1:]:
                r.text = ""
            return True
    return False


def table_fonts(slide):
    for sh in walk(slide.shapes):
        if getattr(sh, "has_table", False) and sh.has_table:
            for row in sh.table.rows:
                for c in row.cells:
                    for p in c.text_frame.paragraphs:
                        for r in p.runs:
                            R.fix_spelling(r)
                            R.body_font(r)


def notes_spelling(slide):
    if not slide.has_notes_slide:
        return
    for p in slide.notes_slide.notes_text_frame.paragraphs:
        if NOTE_SKIP.search(ptext(p)):
            continue
        for r in p.runs:
            R.fix_spelling(r)


def main(src, dst, log_path):
    prs = Presentation(src)
    R.set_theme(prs, R.THEMES["C"])
    vis = [s for s in prs.slides if s._element.get("show") != "0"]
    N = len(vis)
    before = {v: snapshot(s) for v, s in enumerate(vis, 1)}
    failed = []
    for v, old, new in EDITS:
        if not apply_edit(vis[v - 1], old, new):
            failed.append((v, old))
    # v42: the five wheel labels sit side by side; Arial is wider than Calibri, so make them smaller
    from pptx.util import Pt
    for sh in walk(vis[41].shapes):
        if sh.has_text_frame and sh.text_frame.text.strip() in ("RGB", "Protanopia", "Deuteranopia", "Tritanopia", "B/W"):
            for p_ in sh.text_frame.paragraphs:
                for r in p_.runs:
                    r.font.size = Pt(12)
    kinds = {}
    for v, s in enumerate(vis, 1):
        keep = [(list(p.runs), [r.text for r in p.runs]) for p in paragraphs(s) if PROTECT.search(ptext(p))]
        kinds[v] = R.restyle_slide(s, v, N, R.THEMES["C"])
        for runs, texts in keep:            # external titles: put their own spelling back
            for r, t in zip(runs, texts):
                r.text = t
        table_fonts(s)
        notes_spelling(s)
    prs.save(dst)
    with open(log_path, "w") as f:
        for v, s in enumerate(vis, 1):
            after = snapshot(s)
            # restyle may add shapes (number etc.); compare only the original paragraphs, in order
            for x, y in zip(before[v], after):
                if x != y:
                    f.write(f"v{v}: {x!r} -> {y!r}\n")
        for v, old in failed:
            f.write(f"NOT FOUND v{v}: {old!r}\n")
    print("kinds:", kinds)
    print("failed edits:", failed)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else "changes.txt")
