"""Four more Methodology versions (diagram-first). CSS px = Canva px / 2. Content area 820 x 1340 under the header."""
import re, pathlib
H = pathlib.Path(__file__).parent
ICON = H / "icons"
NAVY = "#23377a"
COL = {"data": "#4b5563", "code": "#1f5fbf", "ml": "#25854a", "llm": "#c98a00", "ppl": "#6a47c4"}
TINT = {"data": "#f3f5f8", "code": "#eaf1fc", "ml": "#e9f5ec", "llm": "#fff6dc", "ppl": "#f1ecfb"}
LBL = {"data": "DATA", "code": "CODE", "ml": "ML MODEL", "llm": "LLM", "ppl": "PEOPLE"}

def ic(name, color, size=22, sw=2):
    s = (ICON / f"{name}.svg").read_text()
    s = re.sub(r'<!--.*?-->', '', s, flags=re.S)
    s = s.replace('stroke="currentColor"', f'stroke="{color}"').replace('stroke-width="2"', f'stroke-width="{sw}"')
    s = re.sub(r'width="24"', f'width="{size}"', s, count=1)
    return re.sub(r'height="24"', f'height="{size}"', s, count=1)

CSS = f"""@import url('https://fonts.googleapis.com/css2?family=DM+Sans:opsz,wght@9..40,400;9..40,500;9..40,700;9..40,800&display=block');
*{{box-sizing:border-box;margin:0;padding:0}} body{{font-family:'DM Sans',sans-serif;color:#111;background:#fff}}
.hdr{{background:{NAVY};color:#fff;font-weight:700;font-size:40px;text-align:center;padding:6px 0 7px;width:820px}}
.sub{{font-size:17px;font-weight:700;color:{NAVY};margin:8px 2px 6px;display:flex;align-items:center;gap:8px;width:816px}}
.sub:after{{content:"";flex:1;height:2px;background:{NAVY};opacity:.35}}
.n{{position:absolute;display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center;border-radius:10px;padding:4px 6px;gap:1px}}
.n b{{font-size:13.5px;line-height:1.15}} .n span{{font-size:11px;line-height:1.2;color:#333}}
.bd{{font-size:9px;font-weight:800;letter-spacing:.5px;border-radius:4px;padding:1px 5px;color:#fff;margin-top:2px}}
.t{{position:absolute}} .n svg{{flex-shrink:0}}
"""

class D:
    def __init__(self, h): self.h, self.d, self.s, self.bg = h, [], [], []
    def node(self, x, y, w, h, title, sub="", kind=None, fill="#fff", stroke=None, tc="#111", r=10, badge=True, icon=None, fs=13.5, extra=""):
        stroke = stroke or (COL[kind] if kind else "#999")
        b = f"<div class=bd style='background:{COL[kind]}'>{LBL[kind]}</div>" if (kind and badge) else ""
        i = ic(icon, tc if fill not in ("#fff", "#ffffff") else stroke, 20) if icon else ""
        sp = f"<span style='color:{tc if tc != '#111' else '#333'}'>{sub}</span>" if sub else ""
        self.d.append(f"<div class=n style='left:{x}px;top:{y}px;width:{w}px;height:{h}px;background:{fill};border:2px solid {stroke};border-radius:{r}px;{extra}'>{i}<b style='color:{tc};font-size:{fs}px'>{title}</b>{sp}{b}</div>")
        return (x, y, w, h)
    def text(self, x, y, w, html, style=""):
        self.d.append(f"<div class=t style='left:{x}px;top:{y}px;width:{w}px;{style}'>{html}</div>")
    def path(self, pts, color="#555555", dash=False, arrow=True, sw=2):
        p = "M" + " L".join(f"{a},{b}" for a, b in pts)
        mk = f"marker-end='url(#a{color[1:]})'" if arrow else ""
        da = "stroke-dasharray='6 5'" if dash else ""
        self.s.append(f"<path d='{p}' fill='none' stroke='{color}' stroke-width='{sw}' {da} {mk}/>")
    def elbow(self, a, b, color="#555555", dash=False, ym=None):
        x1, y1 = a[0] + a[2] / 2, a[1] + a[3]; x2, y2 = b[0] + b[2] / 2, b[1]
        ym = ym if ym is not None else (y1 + y2) / 2
        self.path([(x1, y1), (x1, ym), (x2, ym), (x2, y2 - 1)] if abs(x1 - x2) > 1 else [(x1, y1), (x2, y2 - 1)], color, dash)
    def poly(self, pts, fill, stroke, sw=2):
        self.s.append(f"<polygon points='{' '.join(f'{a},{b}' for a,b in pts)}' fill='{fill}' stroke='{stroke}' stroke-width='{sw}'/>")
    def diamond(self, cx, cy, w, h, title, sub="", fill="#fff", stroke="#25854a"):
        self.s2 = getattr(self, "s2", [])
        self.s2.append(f"<polygon points='{cx},{cy-h/2} {cx+w/2},{cy} {cx},{cy+h/2} {cx-w/2},{cy}' fill='{fill}' stroke='{stroke}' stroke-width='2.5'/>")
        self.text(cx - w * .36, cy - 22, w * .72, f"<div style='text-align:center;font-size:13px;font-weight:700;line-height:1.15'>{title}</div><div style='text-align:center;font-size:10.5px;color:#444'>{sub}</div>")
        return (cx - w / 2, cy - h / 2, w, h)
    def cyl(self, x, y, w, h, title, sub="", stroke="#4b5563", fill="#f3f5f8"):
        e = 9
        self.s2 = getattr(self, "s2", [])
        self.s2.append(f"<path d='M{x},{y+e} A{w/2},{e} 0 0 1 {x+w},{y+e} L{x+w},{y+h-e} A{w/2},{e} 0 0 1 {x},{y+h-e} Z' fill='{fill}' stroke='{stroke}' stroke-width='2'/>"
                       f"<path d='M{x},{y+e} A{w/2},{e} 0 0 0 {x+w},{y+e}' fill='none' stroke='{stroke}' stroke-width='2'/>")
        self.text(x, y + 2 * e, w, f"<div style='text-align:center;font-size:12.5px;font-weight:700;line-height:1.15'>{title}</div><div style='text-align:center;font-size:10.5px;color:#333;line-height:1.2'>{sub}</div>")
        return (x, y, w, h)
    def html(self):
        cols = set(re.findall(r"url\(#a([0-9a-f]{6})\)", "".join(self.s)))
        defs = "".join(f"<marker id='a{c}' markerWidth='9' markerHeight='9' refX='8' refY='4.5' orient='auto'><path d='M0,0 L9,4.5 L0,9 z' fill='#{c}'/></marker>" for c in cols)
        s2 = "".join(getattr(self, "s2", []))
        return (f"<div style='position:relative;width:820px;height:{self.h}px'>" + "".join(self.bg) +
                f"<svg width='820' height='{self.h}' style='position:absolute;left:0;top:0'><defs>{defs}</defs>{''.join(self.s)}{s2}</svg>"
                + "".join(self.d) + "</div>")

def page(title_sub, body):
    return f"<!doctype html><html><head><meta charset=utf-8><style>{CSS}</style></head><body><div class=hdr>METHODOLOGY AND FRAMEWORK</div><div class=sub>{title_sub}</div>{body}</body></html>"

def legend(d, x, y, keys=("data", "ml", "code", "llm", "ppl")):
    h = "<span style='font-size:11.5px;font-weight:800;margin-right:6px'>Who does each step:</span>" + "".join(
        f"<span class=bd style='background:{COL[k]};margin-right:6px'>{LBL[k]}</span>" for k in keys)
    d.text(x, y, 800, f"<div style='display:flex;align-items:center'>{h}</div>")

# ======================= V1: swimlanes by who does the work (G5 legend / G7 lanes) =======================
d = D(1300)
L = {"data": (0, 146), "code": (152, 238), "ml": (396, 146), "llm": (548, 146), "ppl": (700, 120)}
for k, (x, w) in L.items():
    d.bg.append(f"<div style='position:absolute;left:{x}px;top:0;width:{w}px;height:1300px;background:{TINT[k]};border-radius:10px'></div>")
    d.bg.append(f"<div style='position:absolute;left:{x}px;top:0;width:{w}px;height:46px;background:{COL[k]};border-radius:10px 10px 0 0;color:#fff;font-weight:800;font-size:15px;letter-spacing:.6px;display:flex;align-items:center;justify-content:center'>{LBL[k]}</div>")
P, Y0, NH = 112, 64, 74
def nd(k, row, title, sub, icon=None, sl=None):
    x, w = L[k]
    if sl is not None: x, w = x + 7 + sl * 116, 108
    else: x, w = x + 7, w - 14
    return d.node(x, Y0 + row * P, w, NH, title, sub, k, badge=False, icon=icon, fs=13)
n0 = nd("data", 0, "Walmart sales", "421,570 rows · 45 stores", "database")
n1 = nd("code", 1, "Feature engineering", "lags, moving averages, holidays", "table")
n2 = nd("ml", 2, "Extra Trees", "forecasts expected sales", "brain-circuit")
n3 = nd("ml", 3, "Global MAD flag", "≥ $3,072 below forecast", "triangle-alert")
n4 = nd("code", 4, "Store-week rule + rank", "127 cases by $ gap", "list-ordered")
n5 = nd("llm", 5, "Orchestrator", "picks checks, writes searches", "split")
r6 = nd("code", 6, "RAG search", "hybrid + filter", "search", sl=0)
e6 = nd("code", 6, "Evidence", "compare stores", "calculator", sl=1)
d6 = nd("data", 6, "68 reports", "7,829 passages", "newspaper")
m6 = nd("ml", 6, "Forecasts", "all stores & depts", "chart-line")
n7 = nd("llm", 7, "Reasoning", "possible factors, cited", "message-square-text")
n8 = nd("code", 8, "7 automatic checks", "numbers, dates, sources", "shield-check")
n9 = nd("code", 9, "Dashboard", "cases, answer, sources", "layout-dashboard")
c10 = nd("llm", 10, "Follow-up chat", "answers questions", "message-square-text")
a10 = nd("ppl", 10, "Analyst", "decides", "user-check")
G = "#555555"
d.elbow(n0, n1); d.elbow(n1, n2); d.elbow(n2, n3); d.elbow(n3, n4); d.elbow(n4, n5)
yt = r6[1] - 18
d.path([(n5[0] + n5[2] / 2, n5[1] + n5[3]), (n5[0] + n5[2] / 2, yt), (r6[0] + r6[2] / 2, yt), (r6[0] + r6[2] / 2, r6[1] - 1)], G)
d.path([(e6[0] + e6[2] / 2, yt), (e6[0] + e6[2] / 2, e6[1] - 1)], G)
d.path([(d6[0] + d6[2], d6[1] + 37), (r6[0] - 1, r6[1] + 37)], G)
d.path([(m6[0], m6[1] + 37), (e6[0] + e6[2] + 1, e6[1] + 37)], G)
yb = r6[1] + NH + 18
d.path([(r6[0] + r6[2] / 2, r6[1] + NH), (r6[0] + r6[2] / 2, yb), (n7[0] + n7[2] / 2, yb), (n7[0] + n7[2] / 2, n7[1] - 1)], G)
d.path([(e6[0] + e6[2] / 2, e6[1] + NH), (e6[0] + e6[2] / 2, yb)], G, arrow=False)
d.elbow(n7, n8); d.elbow(n8, n9)
d.elbow(n9, a10)
d.path([(a10[0], a10[1] + 37), (c10[0] + c10[2] + 1, c10[1] + 37)], "#6a47c4", dash=True)
d.text(n8[0] + n8[2] / 2 + 6, n8[1] + NH + 6, 200, "<span style='font-size:10.5px;color:#444'>pass, or flagged “needs a check”</span>")
d.text(n5[0] + n5[2] / 2 + 6, n5[1] + NH + 1, 140, "<span style='font-size:10.5px;color:#444'>one run per case</span>")
for row, lab, k in [(2, "1 · DETECT", "code"), (5, "2 · INVESTIGATE", "llm"), (9, "3 · CHECK &amp; DELIVER", "ml")]:
    d.text(10, Y0 + row * P + 22, 126, f"<div style='border:2px dashed {COL[k]};border-radius:8px;text-align:center;font-size:12px;font-weight:800;color:{COL[k]};padding:6px 2px;background:#fff'>{lab}</div>")
(H / "m4_lanes.html").write_text(page("Who does each step: data → ML model → code → LLM → people", d.html()))

# ======================= V2: decision flowchart (G5 router style) =======================
d = D(1300)
cx, BW = 330, 340
def sp(y, h, title, sub, kind, icon=None):
    return d.node(cx - BW / 2, y, BW, h, title, sub, kind, icon=icon, fs=14)
b1 = sp(0, 66, "Weekly sales by store × department", "Walmart · 45 stores · 2010–2012", "data", "database")
b2 = sp(100, 66, "Forecast expected sales", "Extra Trees · lowest error of 10 models", "ml", "brain-circuit")
dm1 = d.diamond(cx, 262, 330, 120, "At least $3,072 below forecast?", "Global MAD rule")
b3 = sp(358, 56, "Department flagged", "", "ml")
dm2 = d.diamond(cx, 512, 330, 120, "≥ 10% of the store’s departments flagged?", "and the store is below forecast")
b4 = sp(608, 66, "Store-week case, ranked by $ gap", "127 cases · top 20 investigated", "code", "list-ordered")
# agent group
gy = 708
d.node(cx - BW / 2, gy, BW, 196, "", "", None, fill="#fbf7ff", stroke="#cfbdf0", r=12)
d.text(cx - BW / 2, gy + 8, BW, "<div style='text-align:center;font-size:14px;font-weight:800;color:#6a47c4'>AI agent investigates</div>")
cw, ch = 158, 66
q = [("Plan", "picks checks + searches", "llm", "split"), ("Compare", "stores, region, depts", "code", "calculator"),
     ("Search reports", "68 Walmart + Fed reports", "code", "file-search"), ("Explain", "possible factors, cited", "llm", "message-square-text")]
for i, (t, s, k, icn) in enumerate(q):
    d.node(cx - BW / 2 + 8 + (i % 2) * (cw + 8), gy + 36 + (i // 2) * (ch + 8), cw, ch, t, s, k, icon=icn, fs=13)
dm3 = d.diamond(cx, 1000, 300, 110, "All 7 checks pass?", "numbers, dates, sources")
b6 = sp(1092, 60, "Dashboard: answer + sources", "possible factors, report quotes, chat", "code", "layout-dashboard")
b7 = sp(1188, 60, "Store analyst decides", "confirms or dismisses", "ppl", "user-check")
for a, b in [(b1, b2), (b2, dm1), (dm1, b3), (b3, dm2), (dm2, b4), (b4, (cx - BW / 2, gy, BW, 196)), ((cx - BW / 2, gy, BW, 196), dm3), (dm3, b6), (b6, b7)]:
    d.elbow(a, b)
RX, RW = 560, 250
no1 = d.node(RX, 236, RW, 52, "No flag: normal week", "", None, fill="#f3f5f8", stroke="#aab2bd", fs=13)
no2 = d.node(RX, 486, RW, 52, "Not a store-week case", "", None, fill="#f3f5f8", stroke="#aab2bd", fs=13)
no3 = d.node(RX, 974, RW, 52, "Shown as “needs a check”", "", None, fill="#fff3f0", stroke="#e08a72", fs=13)
for (dm, no) in [(dm1, no1), (dm2, no2), (dm3, no3)]:
    y = dm[1] + dm[3] / 2
    d.path([(dm[0] + dm[2], y), (RX - 1, y)], "#888888")
    d.text(dm[0] + dm[2] + 8, y - 20, 40, "<b style='font-size:12px;color:#b03a2e'>No</b>")
    d.text(cx + 8, dm[1] + dm[3] + 2, 40, "<b style='font-size:12px;color:#25854a'>Yes</b>")
d.path([(RX + RW / 2, no3[1] + 52), (RX + RW / 2, b7[1] + 30), (cx + BW / 2 + 1, b7[1] + 30)], "#e08a72", dash=True)
d.text(RX + RW / 2 + 6, no3[1] + 62, 110, "<span style='font-size:10.5px;color:#9a4a36'>analyst still reviews</span>")
# example notes on the right
ex = [(18, "Store 27, week of Sep 14 2012"), (118, "expected $1.75M · actual $1.51M"), (360, "25 of 69 departments"),
      (626, "$240K below forecast → rank 1"), (790, "6 report passages found"), (1110, "evidence rated Strong")]
for y, t in ex:
    d.text(RX, y, RW, f"<div style='font-size:11.5px;color:#555;font-style:italic;border-left:3px solid #cfd6e0;padding-left:8px'>e.g. {t}</div>")
for (y0, y1, lab, col) in [(0, 674, "DETECT", COL["code"]), (708, 904, "INVESTIGATE", COL["llm"]), (946, 1248, "CHECK &amp; DELIVER", COL["ml"])]:
    d.d.append(f"<div style='position:absolute;left:0;top:{y0}px;width:30px;height:{y1-y0}px;background:{col};border-radius:8px;display:flex;align-items:center;justify-content:center'><div style='transform:rotate(-90deg);white-space:nowrap;color:#fff;font-weight:800;font-size:13px;letter-spacing:1px'>{lab}</div></div>")
(H / "m4_flow.html").write_text(page("Decision flow: when does a sales drop reach the analyst?", d.html()))

# ======================= V3: midterm "System Architecture: End-to-End", extended with ML =======================
d = D(1300)
d.bg.append("<div style='position:absolute;left:0;top:0;width:820px;height:238px;background:#f2f9f4;border:2px dashed #b3dcbc;border-radius:12px'></div>")
d.text(14, 8, 400, f"<b style='font-size:13px;color:{COL['ml']};letter-spacing:.6px'>FIND THE EXCEPTIONS (MACHINE LEARNING)</b>")
c0 = d.cyl(18, 52, 160, 120, "Walmart sales", "421,570 rows · 45 stores · 81 depts")
k1 = d.node(222, 64, 168, 96, "Feature engineering", "lags, moving averages, holidays, markdowns", "code", fs=13)
k2 = d.node(426, 64, 168, 96, "Extra Trees", "expected sales per dept-week · WAPE 7.86%", "ml", fs=13)
k3 = d.node(630, 64, 172, 96, "Global MAD flag", "≥ $3,072 below forecast → 127 store-weeks", "ml", fs=13)
for a, b in [(c0, k1), (k1, k2), (k2, k3)]:
    d.path([(a[0] + a[2], a[1] + a[3] / 2 if a is not c0 else 112), (b[0] - 1, b[1] + b[3] / 2)], "#555555")
d.text(18, 190, 680, "<div style='font-size:11.5px;color:#2d5a3a'>Trained on 2010–2012 with a time-ordered split; flags are made by the ML model and never re-judged by the agent.</div>")
# payload + orchestrator
pl = (10, 282, 240, 150)
d.d.append(f"<div style='position:absolute;left:10px;top:282px;width:240px;height:150px;border:2px solid #1d1d1d;border-radius:10px;background:#fff;padding:8px 12px;font-family:ui-monospace,Menlo,monospace;font-size:12.5px;line-height:1.45'><b style=\"font-family:'DM Sans';font-size:14px\">Flagged store-week</b><br>store 27 · New York<br>week 2012-09-14<br>expected $1.75M<br>actual&nbsp;&nbsp; $1.51M &nbsp;<b style='color:#c0392b'>−13.7%</b></div>")
d.path([(716, 160), (716, 262), (130, 262), (130, 281)], "#555555")
orc = d.node(300, 292, 260, 130, "Orchestrator", "LLM picks the checks and writes report searches", None, fill="#13294b", stroke="#13294b", tc="#fff", fs=17, extra="color:#fff")
d.text(300 + 100, 280, 60, "<div class=bd style='background:#e0a100;text-align:center;font-size:11px'>LLM</div>")
d.path([(250, 357), (299, 357)], "#555555")
d.text(606, 300, 200, "<div style='font-size:11.5px;color:#555;line-height:1.35'>One run per flagged store-week<br>~24 s · Claude Haiku 5.5</div>")
# agents
ev = d.node(150, 500, 240, 112, "Evidence", "pandas · compares the same dept at other stores, the region and this store’s other depts", None, fill="#1f5fbf", stroke="#1f5fbf", tc="#fff", fs=17)
rg = d.node(430, 500, 236, 112, "RAG search", "section-aware chunks · hybrid search · date + Fed-district filter", None, fill="#cfe2fb", stroke="#7fa3ee", tc="#0d2f66", fs=17)
d.path([(430, 422), (430, 460), (270, 460), (270, 499)], "#555555"); d.path([(430, 460), (548, 460), (548, 499)], "#555555")
d.text(212, 437, 70, "<span style='font-size:11px;color:#444'>checks</span>"); d.text(556, 437, 80, "<span style='font-size:11px;color:#444'>searches</span>")
cy1 = d.cyl(8, 506, 126, 100, "Sales + forecasts", "all stores &amp; depts")
cy2 = d.cyl(684, 500, 128, 112, "Vector DB", "ChromaDB + BM25 keyword index")
d.path([(134, 556), (149, 556)], "#555555"); d.path([(683, 556), (667, 556)], "#555555")
d.node(624, 636, 188, 64, "68 reports indexed offline", "7,829 passages · Walmart + Fed + NRF + EIA", None, fill="#fff", stroke="#9aa3ae", fs=12, extra="border-style:dashed")
d.path([(748, 636), (748, 613)], "#9aa3ae", dash=True)
rs = d.node(220, 742, 380, 108, "Reasoning", "LLM writes possible factors using only the facts and quotes it was given", None, fill="#f7c948", stroke="#e0a100", tc="#3b2a00", fs=17)
d.text(220 + 160, 730, 60, "<div class=bd style='background:#c98a00;text-align:center;font-size:11px'>LLM</div>")
d.path([(270, 612), (270, 741)], "#555555"); d.path([(548, 612), (548, 741)], "#555555")
d.text(278, 660, 60, "<b style='font-size:12px;color:#1f5fbf'>facts</b>"); d.text(556, 660, 60, "<b style='font-size:12px;color:#0d2f66'>quotes</b>")
evl = d.node(250, 890, 320, 96, "Evaluation: 7 checks", "code checks every number, date and source; a failure marks the answer “needs a check”", None, fill="#25854a", stroke="#25854a", tc="#fff", fs=17)
d.path([(410, 850), (410, 889)], "#555555")
db = d.node(170, 1030, 480, 110, "Streamlit dashboard", "ranked store-weeks · possible factors + evidence strength · report quotes · follow-up chat", None, fill="#fff", stroke="#1d1d1d", fs=18)
d.path([(410, 986), (410, 1029)], "#555555")
an = d.node(290, 1180, 240, 76, "Store analyst decides", "confirms or dismisses each case", "ppl", fs=14)
d.path([(410, 1140), (410, 1179)], "#555555")
d.path([(650, 1085), (806, 1085), (806, 357), (561, 357)], "#6a47c4", dash=True)
d.text(812 - 150, 1060, 140, "<span style='font-size:11px;color:#6a47c4;font-weight:700'>follow-up questions</span>")
(H / "m4_midterm.html").write_text(page("System architecture: end to end (midterm design + ML)", d.html()))

# ======================= V4: hub and spoke + 4 phases (old G4 hub / G7 phases) =======================
d = D(1300)
cxh, cyh, R = 410, 330, 118
d.s2 = [f"<circle cx='{cxh}' cy='{cyh}' r='{R+14}' fill='#efe9fb'/><circle cx='{cxh}' cy='{cyh}' r='{R}' fill='#6a47c4'/>"]
d.text(cxh - 100, cyh - 52, 200, f"<div style='text-align:center;color:#fff'>{ic('bot','#ffffff',34,1.8)}<div style='font-size:19px;font-weight:800;line-height:1.1'>AI investigation agent</div><div style='font-size:11.5px;opacity:.9'>plan · compare · search · explain</div></div>")
sats = [((cxh - 130, 0, 260, 76), "Flagged store-week", "Extra Trees forecast + Global MAD flag", "ml", "triangle-alert", "in"),
        ((0, 150, 240, 84), "This store’s other departments", "is the drop store-wide?", "code", "store", "in"),
        ((0, 420, 240, 84), "Other stores and the region", "same dept elsewhere · all 45 stores that week", "code", "chart-column", "in"),
        ((580, 150, 240, 84), "68 Walmart and Fed reports", "earnings calls, 10-K, Beige Book (RAG)", "llm", "newspaper", "in"),
        ((580, 420, 240, 84), "Holiday, fuel and weather", "calendar, EIA fuel prices, NRF", "data", "calculator", "in"),
        ((cxh - 150, 580, 300, 84), "Answer: possible factors + sources", "7 checks → dashboard → analyst", "ppl", "shield-check", "out")]
for (x, y, w, h), t, s, k, icn, io in sats:
    d.node(x, y, w, h, t, s, None, fill=TINT[k], stroke=COL[k], icon=icn, fs=13.5)
    sx, sy = x + w / 2, y + h / 2
    import math
    ang = math.atan2(cyh - sy, cxh - sx)
    ex, ey = cxh - math.cos(ang) * (R + 16), cyh - math.sin(ang) * (R + 16)
    # start at box edge
    if y == 0: st = (sx, y + h)
    elif io == "out": st = (sx, y); ex, ey = cxh, cyh + R + 16
    elif x == 0: st = (x + w, sy)
    else: st = (x, sy)
    if io == "out": d.path([(cxh, cyh + R + 2), (sx, y - 1)], COL[k])
    else: d.path([st, (ex, ey)], COL[k])
d.text(0, 690, 820, "<div class=sub style='margin:0'>Four phases</div>")
ph = [("1", "Prepare", "database", "code", ["join sales, stores, features", "lags + moving averages", "split by date: train · validate · test"], "421,570 weekly rows"),
      ("2", "Detect", "brain-circuit", "ml", ["10 forecast models compared", "Extra Trees: WAPE 7.86%", "Global MAD → 127 store-weeks"], "Store 27: $240K below forecast, rank 1"),
      ("3", "Investigate", "file-search", "llm", ["LLM plans checks + searches", "code compares and searches 68 reports", "LLM writes possible factors"], "other NY stores fell too; 6 report passages"),
      ("4", "Check &amp; deliver", "layout-dashboard", "ppl", ["7 automatic checks", "dashboard + follow-up chat", "analyst makes the call"], "7 / 7 checks · evidence Strong")]
for i, (n, t, icn, k, bl, eg) in enumerate(ph):
    x = i * 207
    d.d.append(f"<div style='position:absolute;left:{x}px;top:736px;width:199px;height:500px;display:flex;flex-direction:column;background:{TINT[k]};border:2px solid {COL[k]};border-radius:12px;padding:14px 12px'>"
               f"<div style='display:flex;align-items:center;gap:8px'><div style='width:34px;height:34px;border-radius:50%;background:{COL[k]};color:#fff;font-weight:800;font-size:18px;display:flex;align-items:center;justify-content:center'>{n}</div>{ic(icn, COL[k], 30, 1.8)}</div>"
               f"<div style='font-size:22px;font-weight:800;color:{COL[k]};margin:12px 0 14px'>{t}</div>"
               + "".join(f"<div style='font-size:16px;line-height:1.3;margin:0 0 16px;padding-left:13px;position:relative'><span style='position:absolute;left:0;color:{COL[k]};font-weight:800'>•</span>{b}</div>" for b in bl)
               + f"<div style='margin-top:auto;border-top:2px dashed {COL[k]};padding-top:10px;font-size:13.5px;font-style:italic;color:#333'>e.g. {eg}</div></div>")
(H / "m4_hub.html").write_text(page("What the agent looks at, and the four phases", d.html()))
print("ok")
