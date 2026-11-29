"""Poster v2: the four sections Santhosh's part changes, one per slide, as editable PowerPoint shapes.

    python3 deck/builders/build_poster_sections.py   ->  docs/Poster_v2_Sections.pptx

Each section is drawn at its true size on the Canva poster (72 x 36 in, 6912 x 3456 px) on a 24 x 31 in slide, so a pasted block keeps its size. Each section is
one group at its true poster size, top-left, with a small grey note above it:
  1 Model Building (16.46 x 12.5 in)   2 Methodology and Framework (16.38 x 26.88 in)
  3 Results, RAG half (16.46 x 7.13 in, sits under the ML team's three cards)   4 Tools and Technology (16.46 x 5.06 in)
docs/Poster_v2_Sections_Canva.pdf (72 x 36 in pages, made from the same layouts) is the file that goes into Canva.
Coordinates are written in the pixels of the approved HTML drafts (docs/poster_assets/*_source.html) and scaled.
Numbers: see docs/Poster_v2_Proposal.md for the source of each one.
"""
from __future__ import annotations

from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Emu, Inches, Pt

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "docs" / "Poster_v2_Sections.pptx"
LOGOS = ROOT / "docs" / "poster_assets" / "tool_logos"
FONT = "Arial"

NAVY, BLUE, GREY, INK, LINE, SOFT, BARGREY = "1E2F6B", "0053E2", "6B7280", "1F2937", "D9DEE5", "EEF3FC", "C7CDD6"
CARD = "24366F"
LEFT, TOP = 1.5, 3.0          # where each section starts on its slide (inches)
K = 1.5                       # the Canva poster is 72 x 36 in (6912 x 3456 px at 96 px/in); drafts were sized for 48 x 24


def rgb(h): return RGBColor.from_string(h)


class Canvas:
    """Draws into one group; x, y, w, h in section pixels; s = inches per pixel."""

    def __init__(self, slide, s: float):
        self.g = slide.shapes.add_group_shape()
        self.s = s * K

    def e(self, v): return Emu(int(Inches(v * self.s)))
    def pt(self, px): return Pt(px * self.s * 72)
    def box(self, x, y, w, h): return self.e(x) + Inches(LEFT), self.e(y) + Inches(TOP), self.e(w), self.e(h)

    def rect(self, x, y, w, h, fill=None, line=None, lw=1.0, radius=None, dash=False):
        shp = self.g.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE if radius else MSO_SHAPE.RECTANGLE, *self.box(x, y, w, h))
        if radius:
            shp.adjustments[0] = min(0.5, radius / max(1, min(w, h)))
        if fill:
            shp.fill.solid(); shp.fill.fore_color.rgb = rgb(fill)
        else:
            shp.fill.background()
        if line:
            shp.line.color.rgb = rgb(line); shp.line.width = self.pt(lw)
            if dash:
                from pptx.enum.dml import MSO_LINE
                shp.line.dash_style = MSO_LINE.DASH
        else:
            shp.line.fill.background()
        shp.shadow.inherit = False
        shp.text_frame.text = ""
        return shp

    def oval(self, x, y, d, fill):
        shp = self.g.shapes.add_shape(MSO_SHAPE.OVAL, *self.box(x, y, d, d))
        shp.fill.solid(); shp.fill.fore_color.rgb = rgb(fill); shp.line.fill.background(); shp.shadow.inherit = False
        return shp

    def line(self, x1, y1, x2, y2, color=LINE, lw=1.5, arrow=False):
        a = self.box(x1, y1, 0, 0); b = self.box(x2, y2, 0, 0)
        c = self.g.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, a[0], a[1], b[0], b[1])
        c.line.color.rgb = rgb(color); c.line.width = self.pt(lw)
        if arrow:
            ln = c.line._get_or_add_ln()
            from lxml import etree
            tail = etree.SubElement(ln, "{http://schemas.openxmlformats.org/drawingml/2006/main}tailEnd")
            tail.set("type", "triangle"); tail.set("w", "med"); tail.set("len", "med")
        return c

    def text(self, x, y, w, h, runs, size=14, color=INK, bold=False, align="l", anchor="t", lh=1.25, shape=None):
        """runs: str, or list of paragraphs; a paragraph is a str or a list of (text, {bold,color,size}) pieces."""
        tb = shape or self.g.shapes.add_textbox(*self.box(x, y, w, h))
        tf = tb.text_frame
        tf.word_wrap = True
        tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
        tf.vertical_anchor = {"t": MSO_ANCHOR.TOP, "m": MSO_ANCHOR.MIDDLE, "b": MSO_ANCHOR.BOTTOM}[anchor]
        paras = runs if isinstance(runs, list) else [runs]
        for i, p in enumerate(paras):
            para = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
            para.alignment = {"l": PP_ALIGN.LEFT, "c": PP_ALIGN.CENTER, "r": PP_ALIGN.RIGHT}[align]
            para.line_spacing = lh
            pieces = [(p, {})] if isinstance(p, str) else [(x, {}) if isinstance(x, str) else x for x in p]
            for t, st in pieces:
                r = para.add_run(); r.text = t
                f = r.font; f.name = FONT; f.size = self.pt(st.get("size", size))
                f.bold = st.get("bold", bold); f.italic = st.get("italic", False)
                f.color.rgb = rgb(st.get("color", color))
        return tb

    def image(self, path, x, y, w=None, h=None):
        return self.g.shapes.add_picture(str(path), *self.box(x, y, 0, 0)[:2],
                                         width=self.e(w) if w else None, height=self.e(h) if h else None)


def note(slide, title, size_in, extra=""):
    tb = slide.shapes.add_textbox(Inches(LEFT), Inches(0.5), Inches(21), Inches(1.5))
    tf = tb.text_frame; tf.word_wrap = True
    p = tf.paragraphs[0]
    for t, b, c in [(title, True, NAVY), (f"\n{size_in} on the poster · one group: click once to select, then copy into the poster"
                                         + (f" · {extra}" if extra else ""), False, GREY)]:
        r = p.add_run(); r.text = t; r.font.name = FONT; r.font.size = Pt(36 if b else 22); r.font.bold = b; r.font.color.rgb = rgb(c)


B = {"bold": True}
def nb(t): return (t, {"bold": True, "color": NAVY})
def bb(t): return (t, {"bold": True, "color": BLUE})


# ------------------------------------------------------------------------------------------ 1 Model Building
def model_building(prs):
    sl = prs.slides.add_slide(prs.slide_layouts[6])
    note(sl, "MODEL BUILDING (new)", "16.46 × 12.5 in", "goes under the MODEL BUILDING header")
    c = Canvas(sl, 1 / 72)
    c.rect(0, 0, 786, 600, fill="FFFFFF")

    def title(n, y, t):
        c.oval(4, y + 2, 24, NAVY)
        c.text(4, y + 2, 24, 24, n, size=14, color="FFFFFF", bold=True, align="c", anchor="m")
        c.text(36, y, 700, 28, t, size=18, color=NAVY, bold=True)

    def k(x, y, t, w=460):
        c.text(x, y, w, 16, t.upper(), size=12.5, color=GREY, bold=True)

    def pick(y, h, head, lines, head_size=18):
        c.rect(486, y, 296, h, fill=SOFT)
        c.rect(486, y, 4, h, fill=BLUE)
        c.text(500, y + 6, 276, 24, head, size=head_size, color=BLUE, bold=True)
        if lines:
            c.text(500, y + 32, 276, h - 34, lines, size=14, lh=1.12)

    # 1 forecasting
    title("1", 4, "Forecasting model: predict what each department should sell")
    k(4, 36, "What we tried · 10 models")
    c.text(4, 54, 466, 60, "Moving averages (4, 8, 12 weeks), Ridge, Random Forest, Gradient Boosting, HistGradientBoosting, "
           "LightGBM, XGBoost, Extra Trees; tested on weeks they never saw.", size=14.5, lh=1.12)
    c.text(4, 116, 466, 18, "Next best: XGBoost 8.02%. Simple 8-week average: 11.72%.", size=13.5, color=GREY)
    pick(36, 98, "Chosen: Extra Trees", [[("Misses actual sales by ", {}), nb("7.86%"), (" (WAPE)", {})],
                                          [nb("$1,280"), (" average miss per dept-week (MAE)", {})],
                                          [("Lowest error in all ", {}), nb("3"), (" validation periods", {})]])
    c.line(0, 142, 786, 142)

    # 2 exception rule
    title("2", 150, "Exception rule: decide when a drop is unusual")
    k(4, 180, "Threshold study · share of department-weeks flagged")
    rows = [("Fixed 10% below forecast", 26.4, 0), ("Top 10% of past errors (P90)", 7.9, 0), ("Top 5% of past errors (P95)", 4.1, 0),
            ("Global MAD ✓", 10.3, 1), ("MAD per store type", 10.3, 0)]
    for i, (lab, v, on) in enumerate(rows):
        y = 198 + i * 18.6
        c.text(4, y, 196, 18, lab, size=13.5, color=BLUE if on else INK, bold=bool(on))
        c.rect(200, y + 3, 226 * v / 26.4, 12, fill=BLUE if on else BARGREY)
        c.text(428, y, 42, 18, f"{v}%", size=13.5, color=BLUE if on else INK, bold=bool(on), align="r")
    pick(180, 130, "Chosen: Global MAD", [[("Final rule: flag a department at ", {}), nb("$3,072+"),
                                           (" below forecast (median − 3 × MAD, 94,243 past errors) → ", {}), nb("127"), (" store-weeks", {})],
                                          [("Study: ", {}), nb("61% fewer"), (" flags than fixed 10%", {})],
                                          [("Store-type MAD: same top 20", {})]])
    c.text(4, 316, 780, 18, [[("Isolation Forest was also tested. Requiring it to agree cut the top-20 gap from ", {"color": GREY}),
                              ("$2.91M to $1.27M", {"bold": True}), (", so it is a supporting signal only.", {"color": GREY})]], size=13.5)
    c.line(0, 343, 786, 343)

    # 3 retrieval
    title("3", 350, "Retrieval setup (RAG): find the report passage behind a drop")
    k(4, 382, "What we tried · 7 RAG setups")
    c.text(6, 398, 270, 16, "Setup (chunking · retrieval)", size=11.5, color=GREY, bold=True)
    c.text(280, 398, 190, 16, "Hit@5 (34 test questions)", size=11.5, color=GREY, bold=True)
    c.line(4, 415, 470, 415, color=BARGREY)
    setups = [("Fixed-size", "BM25", 21, 0), ("Fixed-size", "Dense", 21, 0), ("Fixed-size", "Dense + filter", 35, 0),
              ("Fixed-size", "Hybrid", 35, 0), ("Section-aware", "Hybrid", 68, 0), ("Section-aware", "Hybrid + filter ✓", 88, 1),
              ("Section-aware", "Hybrid + filter + reranker", 88, 0)]
    for i, (ch, rt, h, on) in enumerate(setups):
        y = 419 + i * 19.6
        if on:
            c.rect(4, y - 1, 466, 19, fill=SOFT)
        col = BLUE if on else INK
        c.text(8, y, 270, 18, [[(ch, {"bold": True, "color": col}), (" · " + rt, {"color": col, "bold": bool(on)})]], size=13)
        c.rect(280, y + 3, 152 * h / 88, 12, fill=BLUE if on else BARGREY)
        c.text(434, y, 36, 18, f"{h}%", size=13, color=col, bold=bool(on), align="r")
    c.text(4, 557, 470, 36, "Hit@5 = right passage in the top 5 · Dense = vector · BM25 = keyword · Hybrid = both · "
           "Filter = report date + Fed district · Reranker = 2nd model re-sorts", size=12, color=GREY, lh=1.08)
    c.rect(486, 380, 296, 210, fill=SOFT)
    c.rect(486, 380, 4, 210, fill=BLUE)
    c.text(500, 385, 280, 20, "Chosen: Section-aware · Hybrid + filter", size=14, color=BLUE, bold=True)
    kp = [("Hit@5 (in top 5)", .88, "88%", 1), ("Hit@1 (ranked 1st)", .44, "44%", 0), ("MRR@10 (rank)", .60, "0.60", 0),
          ("nDCG@10 (rank)", .68, "0.68", 0), ("Correct (Haiku)", .88, "88%", 1), ("Correct (Sonnet)", .87, "87%", 1),
          ("Faithful", 1.0, "100%", 0), ("RAGAS correct.", .68, "0.68", 0)]
    for i, (lab, v, s, on) in enumerate(kp):
        y = 409 + i * 16.6
        c.text(500, y, 122, 16, lab, size=12.8, color=BLUE if on else INK, bold=bool(on))
        c.rect(624, y + 3, 102, 11, fill="FFFFFF", line=LINE, lw=1)
        c.rect(624, y + 3, 102 * v, 11, fill=BLUE if on else "9AA5B4")
        c.text(728, y, 46, 16, s, size=12.8, color=BLUE if on else INK, bold=True, align="r")
    c.rect(500, 545, 272, 24, fill="FFFFFF", line=BLUE, lw=1.5, radius=5)
    c.text(506, 548, 262, 18, [[bb("128 ms"), (" per search vs 819 ms with reranker", {})]], size=13, align="c")


# ------------------------------------------------------------------------------------------ 2 Methodology
def methodology(prs):
    sl = prs.slides.add_slide(prs.slide_layouts[6])
    note(sl, "METHODOLOGY AND FRAMEWORK (new)", "16.38 × 26.88 in", "goes under the METHODOLOGY AND FRAMEWORK header")
    c = Canvas(sl, 1 / 72)
    c.rect(0, 0, 786, 1290, fill="FFFFFF")
    WHO = {"Data": "8A94A3", "ML model": "6D4AC2", "Code": BLUE, "Language model": "E0A100", "Analyst": "2E7D32"}
    LAB = {"Language model": "B07F00"}
    c.text(0, 0, 786, 28, "System architecture: from a sales drop to checked evidence", size=21, color=NAVY, bold=True)
    c.text(0, 32, 140, 18, "Who does each step:", size=13, color="374151")
    x = 142
    for n, col in WHO.items():
        c.rect(x, 39, 22, 5, fill=col)
        c.text(x + 27, 32, 120, 18, n, size=13, color="374151")
        x += 27 + {"Data": 40, "ML model": 72, "Code": 40, "Language model": 112, "Analyst": 60}[n] + 14

    c.text(0, 84, 400, 18, "DETECT AND PRIORITIZE", size=13, color=GREY, bold=True)
    c.text(0, 560, 400, 18, "INVESTIGATE AND VERIFY", size=13, color=GREY, bold=True)
    c.rect(500, 76, 3, 36, fill="FFC220")
    c.text(512, 76, 274, 20, "Follow one case", size=15, color=NAVY, bold=True)
    c.text(512, 96, 274, 18, "Store 27 · week ending Sep 14, 2012", size=13, color=GREY)

    steps = [
        (114, "1", "Walmart sales data", "Data", "421,570 weekly sales rows · 45 stores · 81 departments · Feb 2010 – Oct 2012",
         [["A large store in New York (region inferred); one of 675 store-weeks in the test period"]]),
        (226, "2", "Extra Trees forecast", "ML model", "Predicts what every department in every store should sell that week",
         [[("Expected ", {}), nb("$1.75M"), ("; actual sales ", {}), nb("$1.51M")]]),
        (338, "3", "Global MAD flag", "ML model", "Flags a department that sells $3,072+ below its forecast, a limit learned from 94,243 past forecast errors",
         [[nb("25 of 69"), (" departments flagged; the biggest gap is Stationery, $34,988 below", {})]]),
        (450, "4", "Store-week rule and ranking", "ML model",
         "A store-week is flagged when ≥10% of its departments are flagged and it is below forecast overall; 127 are ranked by $ gap",
         [[("$240,020", {"bold": True, "color": "C2002F"}), (" below forecast → ", {}), nb("rank 1 of 127")]]),
        (592, "5", "Evidence", "Code", "Compares each flagged department with all other stores and the same region; adds holiday, fuel and weather",
         [[("Stationery fell at ", {}), nb("43 of 44"), (" other stores (shared). Electronics fell ", {}), nb("28.4%"), (" only here (local)", {})]]),
        (704, "6", "Orchestrator", "Language model", "Picks the departments with the biggest gaps and writes 2–4 questions for the reports",
         [["Asked what Walmart's Q3 results said about stationery and back-to-school, and what the New York Fed said about electronics and spending"]]),
        (816, "7", "RAG search", "Code", "Searches 68 Walmart and Federal Reserve reports (7,829 passages), only from the same weeks and the store's Fed district",
         [[nb("6 passages"), (": New York and national Fed Beige Books, Walmart's Q3 earnings release and call", {})]]),
        (928, "8", "Reasoning", "Language model", "Writes why the drop may have happened and what to check, using only the evidence (step 5) and passages (step 7)",
         [["Broad drop, also at other New York stores; Electronics looks local, so check its stock, pricing and displays"]]),
        (1040, "9", "7 automatic checks", "Code",
         "Every number, quote and citation must match the evidence and no rule may be broken; a failure marks it “needs a check”",
         [[bb("7 of 7 passed"), (" · evidence rated ", {}), nb("Strong")]]),
        (1152, "10", "Dashboard", "Analyst", "Shows the answer, its sources and a follow-up chat; the analyst decides what to do",
         [[("Status: ", {}), nb("Needs analyst review")]]),
    ]
    for i, (y, n, name, who, desc, ex) in enumerate(steps):
        col = WHO[who]
        c.rect(24, y, 452, 86, fill="FFFFFF", line=LINE, lw=1.5, radius=7)
        c.rect(24, y, 452, 5, fill=col)
        c.oval(0, y + 26, 20, NAVY)
        c.text(0, y + 26, 20, 20, n, size=11 if len(n) > 1 else 12, color="FFFFFF", bold=True, align="c", anchor="m")
        c.text(36, y + 11, 330, 22, name, size=17, color=NAVY, bold=True)
        c.text(330, y + 14, 134, 16, who.upper(), size=11, color=LAB.get(who, col), bold=True, align="r")
        c.text(36, y + 35, 428, 46, desc, size=14.3, color="374151", lh=1.08)
        c.line(500, y, 500, y + 86, color=BARGREY, lw=1.5)
        c.text(510, y, 276, 86, ex, size=14, color="374151", anchor="m", lh=1.1)
        if i < len(steps) - 1:
            nxt = steps[i + 1][0]
            c.line(250, y + 86, 250, nxt - 4, color="9AA3AE", lw=3, arrow=True)


# ------------------------------------------------------------------------------------------ 3 Results, RAG half
def results_rag(prs):
    sl = prs.slides.add_slide(prs.slide_layouts[6])
    note(sl, "RESULTS · AI agent and RAG cards (new)", "16.46 × 7.13 in", "goes under the ML team's three Results cards")
    c = Canvas(sl, 10.97 / 1786)
    c.rect(0, 0, 1786, 774, fill="FFFFFF")

    def card(x, y, w, h, t, st):
        c.rect(x, y, w, h, fill="FFFFFF", line=CARD, lw=2.5, radius=14)
        c.text(x + 18, y + 14, w - 36, 36, t, size=30, color="1A1A1A", bold=True, align="c")
        c.text(x + 18, y + 54, w - 36, 22, st, size=19, color="222222", align="c")

    def finding(x, y, w, t, foot=None):
        c.text(x, y, w, 60, [[("Finding: ", {"bold": True}), (t, {})]], size=22, color="1A1A1A", lh=1.1)
        if foot:
            c.text(x, y + 60, w, 20, foot, size=15, color="555555")

    # card 1
    card(28, 8, 807, 430, "AI Agent Answers on the Top 20 Store-Weeks", "20 highest-priority flags · Claude Haiku 5.5 · 7 automatic checks per answer")
    tiles = [("20 / 20", "answers passed all 7 checks"), ("~24 s", "per store-week (19–30 s)"),
             ("19 / 20", "cite a Walmart or Fed report"), ("20 / 20", "follow-up chat questions correct*")]
    for i, (v, l) in enumerate(tiles):
        x = 48 + i * 194
        c.rect(x, 102, 184, 102, fill=SOFT, radius=10)
        c.text(x + 6, 110, 172, 46, v, size=38, color="1F4BA5", bold=True, align="c")
        c.text(x + 10, 158, 164, 42, l, size=16.5, color="333333", align="c", lh=1.05)
    c.text(48, 224, 400, 22, "Evidence found per answer", size=17)
    c.rect(48, 250, 767 * 14 / 20, 38, fill="1F4BA5")
    c.rect(48 + 767 * 14 / 20, 250, 767 * 6 / 20, 38, fill="7FA3EE")
    c.text(60, 250, 300, 38, "Strong · 14", size=19, color="FFFFFF", bold=True, anchor="m")
    c.text(60 + 767 * 14 / 20, 250, 200, 38, "Some · 6", size=19, color="FFFFFF", bold=True, anchor="m")
    c.text(48, 292, 200, 20, "Little · 0", size=17, color="555555")
    finding(48, 342, 767, "All 20 answers trace back to the data and reports; none was marked “needs a check”.")
    c.text(48, 404, 767, 20, "* graded by Claude Sonnet 5.5 on 20 test questions (earlier 40-case set)", size=15, color="555555")

    # card 2: RAGAS
    card(847, 8, 878, 430, "First Version vs Final Retrieval (RAGAS)", "37 benchmark questions · score 0–1 · higher is better")
    m = [("Faithfulness", .521, .549), ("Answer relevancy", .397, .734), ("Context precision", .346, .627),
         ("Context recall", .455, .897), ("Answer correctness", .342, .675)]
    x0, base, H, gw, bw = 870, 282, 176, 834 / 5, 52
    c.line(x0, base, x0 + 834, base, color="888888", lw=1.5)
    for i, (n, a, e) in enumerate(m):
        cx = x0 + i * gw + gw / 2
        for j, (v, col) in enumerate([(a, "B8C4D9"), (e, "1F4BA5")]):
            bx = cx - bw - 3 + j * (bw + 6)
            c.rect(bx, base - v * H, bw, v * H, fill=col)
            c.text(bx - 10, base - v * H - 24, bw + 20, 20, f"{v:.2f}", size=17, color="1F4BA5" if j else "555555",
                   bold=bool(j), align="c")
        c.text(cx - 80, base + 6, 160, 44, n.replace(" ", "\n", 1).split("\n"), size=17, color="222222", align="c", lh=1.1)
    c.rect(1056, 334, 18, 18, fill="B8C4D9"); c.text(1080, 331, 120, 22, "First version", size=18)
    c.rect(1200, 334, 18, 18, fill="1F4BA5"); c.text(1224, 331, 330, 22, "Final (section-aware + hybrid + filter)", size=18)
    finding(867, 366, 840, "Context recall doubled (0.46 → 0.90) and answer correctness rose from 0.34 to 0.68.")

    # card 3: waffle
    card(28, 452, 1697, 312, "Sources of the Agent's Findings on the Top 20 Test Store-Weeks",
         "108 findings · 1 square = 1 finding · test period Jul–Oct 2012")
    groups = [("This store's other departments", 23, "1F4BA5"), ("Same department at other stores", 20, "3D73D6"),
              ("All 45 stores that week", 17, "7FA3EE"), ("Stores in the same region", 14, "B5CAF3"),
              ("Walmart and Fed reports (RAG)", 22, "F2B705"), ("Holiday, fuel and weather", 12, "9AA3AE")]
    cells = [col for _, k, col in groups for _ in range(k)]
    sz, gap, wx, wy = 22, 4, 48, 540
    for i, col in enumerate(cells):
        c.rect(wx + (i // 6) * (sz + gap), wy + (i % 6) * (sz + gap), sz, sz, fill=col, radius=3)

    def legend(x, y, head, items):
        c.text(x, y, 520, 20, [[(head[0], {"bold": True, "color": "555555"}), (head[1], {"bold": True, "color": "1A1A1A"}),
                                (head[2], {"bold": True, "color": "555555"})]], size=16)
        for j, (n, k, col) in enumerate(items):
            yy = y + 24 + j * 27.5
            c.rect(x, yy + 3, 20, 20, fill=col, radius=4)
            c.text(x + 30, yy, 420, 26, n, size=19)
            c.text(x + 460, yy, 50, 26, str(k), size=19, bold=True, align="r")
    legend(552, 548, ("SALES DATA COMPARISONS · ", "74", " (69%)"), groups[:4])
    legend(1142, 548, ("REPORTS · ", "22", " (20%)"), groups[4:5])
    legend(1142, 612, ("OUTSIDE FACTORS · ", "12", " (11%)"), groups[5:])
    finding(48, 722, 1660, "About 7 in 10 findings come from sales comparisons and 1 in 5 from Walmart and Fed reports.")


# ------------------------------------------------------------------------------------------ 4 Tools
def transparent(src: Path) -> Path:
    """Logo with its near-white background made transparent (the crops from the old poster carry off-white boxes)."""
    from PIL import Image
    out = src.with_name(src.stem + "_t.png")
    im = Image.open(src).convert("RGBA")
    im.putdata([(r, g, b, 0) if min(r, g, b) > 232 else (r, g, b, a) for r, g, b, a in im.getdata()])
    im.save(out)
    return out



def tools(prs):
    sl = prs.slides.add_slide(prs.slide_layouts[6])
    note(sl, "TOOLS AND TECHNOLOGY (new)", "16.46 × 5.06 in", "goes under the TOOLS AND TECHNOLOGY header")
    c = Canvas(sl, 1 / 72)
    c.rect(0, 0, 790, 243, fill="FFFFFF")
    items = [("python", "Python", None), ("pandas", "pandas", None), ("sklearn", "scikit-learn", None), ("colab", "Google Colab", None),
             ("langchain", "LangChain", "LangGraph"), ("chroma", "ChromaDB", None), ("claude", "Claude", "via OpenRouter"),
             ("ragas", "RAGAS", None), ("streamlit", "Streamlit", None), ("github", "GitHub", None)]
    from PIL import Image
    colw = 770 / 5
    for i, (f, name, sub) in enumerate(items):
        cx = 10 + (i % 5) * colw + colw / 2
        y0 = 6 + (i // 5) * 118
        p = transparent(LOGOS / f"{f}.png")
        w, h = Image.open(p).size
        sc = min(120 / w, 66 / h) if f != "langchain" else min(112 / w, 66 / h)
        dw, dh = w * sc, h * sc
        c.image(p, cx - dw / 2, y0 + 70 - dh, w=dw, h=dh)
        c.text(cx - colw / 2, y0 + 76, colw, 20, name, size=17, color=NAVY, bold=True, align="c")
        if sub:
            c.text(cx - colw / 2, y0 + 95, colw, 16, sub, size=12.5, color=GREY, bold=True, align="c")


def strip_styles(prs):
    """Drop the theme style on every shape (it adds shadows and theme lines); fills and lines are set explicitly."""
    ns = "{http://schemas.openxmlformats.org/presentationml/2006/main}style"
    for sl in prs.slides:
        for el in sl.shapes._spTree.iter(ns):
            el.getparent().remove(el)


def main():
    prs = Presentation()
    prs.slide_width, prs.slide_height = Inches(24), Inches(31)   # holds the tallest section at true poster size
    model_building(prs)
    methodology(prs)
    results_rag(prs)
    tools(prs)
    strip_styles(prs)
    prs.save(OUT)
    print(OUT)


if __name__ == "__main__":
    main()
