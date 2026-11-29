"""Poster v3 mockups: Model Building (card format + RAG + Agent) and 3 Methodology options.
CSS px = Canva px / 2 ; screenshots at device scale 2 -> true Canva size."""
import re, pathlib
H = pathlib.Path(__file__).parent
ICON = H / "icons"

def ic(name, color, size=34, sw=1.8):
    s = (ICON / f"{name}.svg").read_text()
    s = re.sub(r'<!--.*?-->', '', s, flags=re.S)
    s = s.replace('<svg', f'<svg data-icon="{name}"', 1)
    s = s.replace('stroke="currentColor"', f'stroke="{color}"').replace('stroke-width="2"', f'stroke-width="{sw}"')
    s = re.sub(r'width="24"', f'width="{size}"', s, count=1)
    s = re.sub(r'height="24"', f'height="{size}"', s, count=1)
    return s

NAVY = "#23377a"
C = {  # stage colours: fill, border, strong
    "blue":   ("#e8f1fc", "#b7d0f2", "#1f5fbf"),
    "green":  ("#e8f5eb", "#b3dcbc", "#25854a"),
    "amber":  ("#fff5da", "#efd38a", "#b07800"),
    "purple": ("#f1ebfb", "#cfbdf0", "#6a47c4"),
    "grey":   ("#f3f5f8", "#d5dbe4", "#4b5563"),
}

CSS = f"""
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:opsz,wght@9..40,400;9..40,500;9..40,600;9..40,700;9..40,800&display=block');
*{{box-sizing:border-box;margin:0;padding:0}}
body{{font-family:'DM Sans',sans-serif;color:#111;background:#fff}}
.sec{{background:#fff;padding:0 0 14px}}
.hdr{{background:{NAVY};color:#fff;font-weight:700;font-size:40px;letter-spacing:.5px;text-align:center;padding:6px 0 7px}}
.lead{{font-weight:700;font-size:15px;line-height:1.3;margin:7px 4px 7px}}
.row{{display:grid;grid-template-columns:140px 1fr;gap:10px;align-items:center;border:2px solid;border-radius:10px;padding:6px 10px;margin:0 0 6px}}
.rt{{display:flex;flex-direction:column;align-items:center;text-align:center;gap:4px}}
.rt b{{font-size:16.5px;line-height:1.15;font-weight:700}}
.rt .tag{{font-size:11px;font-weight:700;letter-spacing:.6px;text-transform:uppercase}}
table{{border-collapse:collapse;width:100%;font-size:13px}}
th{{text-align:left;font-weight:700;font-size:12.5px;border-bottom:2px solid #222;padding:2px 6px}}
td{{padding:1.5px 6px;font-weight:600}}
td.n,th.n{{text-align:right}}
tr.pick td{{background:#bcd7ee;font-weight:800}}
.note{{font-size:11.5px;line-height:1.28;margin-top:4px;color:#222}}
.note b{{font-weight:800}}
.chips{{display:grid;grid-template-columns:1fr 1fr;gap:6px}}
.chip{{border:1.5px solid #333;border-radius:7px;background:#fff;text-align:center;padding:2px 6px}}
.chip b{{display:block;font-size:13.5px;font-weight:700}}
.chip span{{font-size:11px;color:#333}}
.chip.pick{{background:#d4f0d0;border-color:#4a9a55}}
.flow{{display:flex;align-items:stretch;gap:0}}
.box{{border:1.5px solid;border-radius:8px;background:#fff;padding:5px 7px;text-align:center;flex:1;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:2px}}
.box b{{font-size:13px;line-height:1.15;font-weight:700}}
.box span{{font-size:10.5px;line-height:1.2;color:#333}}
.arr{{display:flex;align-items:center;justify-content:center;width:18px;color:#555;font-size:16px;font-weight:700}}
.varr{{text-align:center;color:#555;font-size:16px;line-height:16px;font-weight:700}}
.badge{{font-size:9px;font-weight:800;letter-spacing:.5px;border-radius:4px;padding:1px 5px;color:#fff;display:inline-block;margin-top:2px}}
.llm{{background:#e0a100}} .code{{background:#1f5fbf}} .ml{{background:#25854a}} .ppl{{background:#6b7280}}
.lane{{border:2px solid;border-radius:10px;padding:7px 8px 8px;margin-bottom:6px}}
.lt{{font-size:12.5px;font-weight:800;letter-spacing:.5px;text-transform:uppercase;margin-bottom:5px;display:flex;align-items:center;gap:6px}}
.sub{{font-size:17px;font-weight:700;color:{NAVY};margin:10px 2px 6px;display:flex;align-items:center;gap:8px}}
.sub:after{{content:"";flex:1;height:2px;background:{NAVY};opacity:.35}}
.legend{{display:flex;gap:12px;font-size:11px;color:#333;margin:0 2px 6px;flex-wrap:wrap;align-items:center}}
"""

def page(body, w, fill=None, zmax=1.35):
    if not fill:
        return f"<!doctype html><html><head><meta charset=utf-8><style>{CSS}</style></head><body><div class=sec style='width:{w}px'>{body}</div></body></html>"
    hdr, rest = body.split("</div>", 1)
    js = (f"<script>document.fonts.ready.then(()=>{{const c=document.getElementById('c');let z=1;"
          f"for(let i=0;i<8;i++){{c.style.zoom=z;c.style.width=({w}/z)+'px';"
          f"const h=c.getBoundingClientRect().height;z=Math.min({zmax},z*({fill})/h);}}"
          f"c.style.zoom=z;c.style.width=({w}/z)+'px';document.title='z='+z.toFixed(3);}});</script>")
    return (f"<!doctype html><html><head><meta charset=utf-8><style>{CSS}</style></head><body>"
            f"<div class=sec style='width:{w}px'>{hdr}</div><div id=c>{rest}</div></div>{js}</body></html>")

def row(color, icon, title, tag, content):
    f, b, s = C[color]
    return (f"<div class=row style='background:{f};border-color:{b}'>"
            f"<div class=rt>{ic(icon, '#111', 36, 1.5)}<b>{title}</b><span class=tag style='color:{s}'>{tag}</span></div>"
            f"<div>{content}</div></div>")

# ---------------- MODEL BUILDING ----------------
mb = "<div class=hdr>MODEL BUILDING</div>"
mb += "<p class=lead>Three choices, each made by testing the options on the same held-out data.</p>"
mb += row("blue", "brain-circuit", "Forecasting Model", "Step 1 · predict", """
<table><tr><th>Model tried</th><th class=n>WAPE</th><th class=n>MAE</th></tr>
<tr class=pick><td>Extra Trees ✓</td><td class=n>7.86%</td><td class=n>$1,280</td></tr>
<tr><td>XGBoost</td><td class=n>8.02%</td><td class=n>$1,306</td></tr>
<tr><td>Random Forest</td><td class=n>8.27%</td><td class=n>$1,348</td></tr></table>
<p class=note><b>Extra Trees selected:</b> lowest error of 10 models; gives the expected sales for every department-week.</p>""")
mb += row("green", "scan-search", "Exception Rule", "Step 2 · flag", """
<div class=chips>
<div class='chip pick'><b>Extra Trees + Global MAD ✓</b><span>Flag ≥ $3,072 below forecast</span></div>
<div class=chip><b>Isolation Forest A</b><span>Raw-feature anomaly detection</span></div>
<div class=chip><b>Isolation Forest B</b><span>Residual-enhanced detection</span></div>
<div class=chip><b>Hybrid ET + IF</b><span>Agreement-based screening</span></div></div>
<p class=note><b>Global MAD selected:</b> targets sales drops in dollars; 127 store-weeks ranked for review. Isolation Forest kept as a second signal.</p>""")
mb += row("amber", "file-search", "Report Retrieval (RAG)", "Step 3 · search", """
<table><tr><th>Retrieval setup (chunking · search)</th><th class=n>Hit@5</th><th class=n>Correct*</th><th class=n>Time</th></tr>
<tr><td>Fixed-size chunks · vector search</td><td class=n>21%</td><td class=n>53%</td><td class=n>148 ms</td></tr>
<tr><td>Fixed-size chunks · keyword search (BM25)</td><td class=n>21%</td><td class=n>33%</td><td class=n>5 ms</td></tr>
<tr><td>Fixed-size chunks · hybrid search</td><td class=n>35%</td><td class=n>44%</td><td class=n>130 ms</td></tr>
<tr><td>Fixed-size chunks · vector search · filter (first version)</td><td class=n>35%</td><td class=n>64%</td><td class=n>119 ms</td></tr>
<tr><td>Section-aware chunks · hybrid search</td><td class=n>68%</td><td class=n>74%</td><td class=n>146 ms</td></tr>
<tr class=pick><td>Section-aware chunks · hybrid search · date + region filter ✓</td><td class=n>88%</td><td class=n>88%</td><td class=n>128 ms</td></tr>
<tr><td>… plus reranker</td><td class=n>88%</td><td class=n>84%</td><td class=n>819 ms</td></tr></table>
<p class=note><b>Hit@5</b> = right passage in the top 5, on 37 test questions. <b>*Correct</b> = answers graded correct by Claude Haiku. <b>Selected:</b> best Hit@5 and answers, 6× faster than adding a reranker.</p>""")
(H / "mb.html").write_text(page(mb, 785))
(H / "mb_x.html").write_text(page(mb, 785, 9999, 1.0))

# ---------------- METHODOLOGY helpers ----------------
def bx(color, icon, title, sub="", badge=None, w=None, ih=26):
    f, b, s = C[color]
    st = f"border-color:{b};" + (f"flex:0 0 {w}px;" if w else "")
    bd = f"<span class='badge {badge[0]}'>{badge[1]}</span>" if badge else ""
    i = ic(icon, s, ih, 1.8) if icon else ""
    sp = f"<span>{sub}</span>" if sub else ""
    return f"<div class=box style='{st}'>{i}<b>{title}</b>{sp}{bd}</div>"

A = "<div class=arr>→</div>"
LEG = ("<div class=legend><b style='color:#111'>Who does each step:</b>"
       "<span><span class='badge ml'>ML MODEL</span></span><span><span class='badge code'>CODE</span></span>"
       "<span><span class='badge llm'>LLM</span></span><span><span class='badge ppl'>PEOPLE</span></span></div>")

def lane(color, title, icon, inner, extra=""):
    f, b, s = C[color]
    return (f"<div class=lane style='background:{f};border-color:{b};{extra}'>"
            f"<div class=lt style='color:{s}'>{ic(icon, s, 18, 2.2)}{title}</div>{inner}</div>")

def flow(*boxes):
    return "<div class=flow>" + A.join(boxes) + "</div>"

# ---------------- OPTION A: midterm diagram extended ----------------
a = "<div class=hdr>METHODOLOGY AND FRAMEWORK</div>"
a += "<div class=sub>System architecture: from a sales drop to checked evidence</div>" + LEG
a += "<div style='display:flex;gap:10px'>"
a += "<div style='flex:1'>" + bx("grey", "database", "Walmart sales data", "421,570 rows · 45 stores · 81 depts", w=None) + "</div>"
a += "<div style='flex:1'>" + bx("grey", "newspaper", "68 public reports", "Walmart releases, calls, 10-K · Fed Beige Book · NRF · EIA") + "</div></div>"
a += "<div style='display:flex'><div class=varr style='flex:1'>↓</div><div class=varr style='flex:1'>↓</div></div>"
a += "<div style='display:flex;gap:10px'>"
a += "<div style='flex:1'>" + lane("blue", "Find the exceptions", "trending-down",
      "<div style='display:flex;flex-direction:column;gap:3px'>"
      + bx("blue", "table", "Feature engineering", "lags, moving averages, holidays", ("code", "CODE"))
      + "<div class=varr>↓</div>" + bx("blue", "brain-circuit", "Extra Trees forecast", "expected sales per dept-week", ("ml", "ML MODEL"))
      + "<div class=varr>↓</div>" + bx("blue", "triangle-alert", "Global MAD flag", "≥ $3,072 below forecast", ("ml", "ML MODEL"))
      + "<div class=varr>↓</div>" + bx("blue", "list-ordered", "Rank store-weeks", "127 cases, biggest $ gap first", ("code", "CODE"))
      + "</div>") + "</div>"
a += "<div style='flex:1'>" + lane("amber", "Build the knowledge base", "layers",
      "<div style='display:flex;flex-direction:column;gap:3px'>"
      + bx("amber", "file-text", "Section-aware chunks", "split reports by heading", ("code", "CODE"))
      + "<div class=varr>↓</div>" + bx("amber", "sparkles", "Embeddings", "MiniLM model", ("ml", "ML MODEL"))
      + "<div class=varr>↓</div>" + bx("amber", "database", "Vector + keyword index", "ChromaDB + BM25", ("code", "CODE"))
      + "<div class=varr>↓</div>" + bx("amber", "filter", "Date + region filter", "same quarter, same Fed district", ("code", "CODE"))
      + "</div>") + "</div></div>"
a += "<div style='display:flex'><div class=varr style='flex:1'>↓ flagged store-week</div><div class=varr style='flex:1'>↓ report passages</div></div>"
f, b, s = C["purple"]
a += lane("purple", "AI investigation agent (one run per flagged store-week)", "bot",
      flow(bx("purple", "split", "Orchestrator", "picks checks, writes searches", ("llm", "LLM")),
           "<div style='flex:1.15;display:flex;flex-direction:column;gap:4px'>"
           + bx("purple", "calculator", "Evidence", "compares with other stores, region, depts", ("code", "CODE"))
           + bx("purple", "search", "RAG search", "hybrid search over the reports", ("code", "CODE")) + "</div>",
           bx("purple", "message-square-text", "Reasoning", "writes possible factors from evidence only", ("llm", "LLM")),
           bx("purple", "shield-check", "7 checks", "numbers, dates, sources", ("code", "CODE"))))
a += "<div class=varr>↓</div>"
a += lane("green", "Deliver", "layout-dashboard",
      flow(bx("green", "layout-dashboard", "Streamlit dashboard", "ranked list · answer · sources · chat", ("code", "CODE")),
           bx("green", "user-check", "Store analyst decides", "confirms or dismisses each case", ("ppl", "PEOPLE"))))
a += ("<div class=sub>Example: one flagged store-week</div>"
      "<div class=flow style='gap:0'>"
      + bx("blue", None, "Store 27 · Sep 14 2012", "$240K below forecast · rank 1")
      + A + bx("amber", None, "6 report passages", "NY Fed Beige Book, Walmart Q3")
      + A + bx("purple", None, "Broad drop", "Electronics looks local")
      + A + bx("green", None, "7 / 7 checks", "evidence: Strong") + "</div>")
(H / "meth_a.html").write_text(page(a, 820, 1335))

# ---------------- OPTION B: Group-4 style lanes ----------------
bb = "<div class=hdr>METHODOLOGY AND FRAMEWORK</div>"
bb += "<div class=sub>System architecture</div>" + LEG
bb += lane("blue", "Forecast lane", "chart-line", flow(
    bx("blue", None, "Walmart data", "sales, stores, features"),
    bx("blue", None, "16 features", "lags, averages, holidays"),
    bx("blue", None, "10 models compared", "time-ordered test"),
    bx("blue", None, "Extra Trees", "expected sales", ("ml", "ML MODEL"))))
bb += lane("green", "Exception lane", "trending-down", flow(
    bx("green", None, "Actual vs expected", "gap per dept-week"),
    bx("green", None, "Global MAD", "≥ $3,072 below", ("ml", "ML MODEL")),
    bx("green", None, "≥ 10% of depts", "store-week rule"),
    bx("green", None, "127 store-weeks", "ranked by $ gap", ("code", "CODE"))))
bb += lane("amber", "Evidence lane", "newspaper", flow(
    bx("amber", None, "68 public reports", "Walmart · Fed · NRF · EIA"),
    bx("amber", None, "Section-aware chunks", "split by heading"),
    bx("amber", None, "Hybrid search", "vector + keyword"),
    bx("amber", None, "Date + region filter", "same quarter & district")))
bb += "<div style='display:flex'><div class=varr style='flex:1'>↓</div><div class=varr style='flex:1'>↓</div><div class=varr style='flex:1'>↓</div></div>"
bb += flow(bx("purple", "bot", "AI agent", "plan → evidence → explain", ("llm", "LLM + CODE")),
           bx("purple", "shield-check", "7 automatic checks", "fail = needs a check", ("code", "CODE")),
           bx("green", "layout-dashboard", "Dashboard", "cases, answer, sources", ("code", "CODE")),
           bx("grey", "user-check", "Analyst decides", "final call", ("ppl", "PEOPLE")))

def steps(color, items):
    f, b, s = C[color]
    out = "<div style='display:grid;grid-template-columns:190px 1fr;gap:5px 12px;align-items:center'>"
    for i, (t, d) in enumerate(items):
        out += (f"<div style='background:{s};color:#fff;border-radius:7px;text-align:center;font-weight:700;font-size:13px;padding:6px 4px'>{t}</div>"
                f"<div style='font-size:12.5px;line-height:1.3'>{d}</div>")
    return out + "</div>"

bb += "<div class=sub>Exception detection pipeline</div>"
bb += steps("blue", [("Walmart data", "train, features and stores files joined by store and week."),
                     ("Feature engineering", "Sales lags (1, 2, 4, 8 wks), moving averages, holidays, markdowns."),
                     ("Extra Trees forecast", "Expected sales for each store × department × week."),
                     ("Global MAD flag", "Flag a department ≥ $3,072 below its forecast."),
                     ("Ranked store-weeks", "Store-week flagged when ≥ 10% of its departments are; ranked by $ gap.")])
bb += "<div class=sub>AI agent pipeline</div>"
bb += steps("purple", [("Orchestrator · LLM", "Reads the flag, picks the checks and writes report searches."),
                       ("Evidence · code", "Same dept at other stores, same region, this store's other depts."),
                       ("RAG search · code", "Top passages from reports of the same quarter and Fed district."),
                       ("Reasoning · LLM", "Writes possible factors using only the evidence and passages."),
                       ("7 checks · code", "Every number, date and source must match; else 'needs a check'.")])
bb += ("<div class=sub>Example: one flagged store-week</div>"
      "<div class=flow style='gap:0'>"
      + bx("blue", None, "Store 27 · Sep 14 2012", "$240K below forecast · rank 1")
      + A + bx("amber", None, "6 report passages", "NY Fed Beige Book, Walmart Q3")
      + A + bx("purple", None, "Broad drop", "Electronics looks local")
      + A + bx("green", None, "7 / 7 checks", "evidence: Strong") + "</div>")
(H / "meth_b.html").write_text(page(bb, 820, 1335))

# ---------------- OPTION C: three stage blocks with icon tiles ----------------
def tile(color, icon, t, d, badge):
    f, b, s = C[color]
    return (f"<div style='background:#fff;border:1.5px solid {b};border-radius:10px;padding:16px 6px;text-align:center;display:flex;flex-direction:column;align-items:center;gap:5px'>"
            f"<div style='width:52px;height:52px;border-radius:50%;background:{f};display:flex;align-items:center;justify-content:center'>{ic(icon, s, 30, 1.8)}</div>"
            f"<b style='font-size:13.5px;line-height:1.15'>{t}</b><span style='font-size:11px;color:#333;line-height:1.2'>{d}</span>"
            f"<span class='badge {badge[0]}'>{badge[1]}</span></div>")

def stage(color, num, title, q, tiles, ex):
    f, b, s = C[color]
    tl = "".join(tiles)
    return (f"<div style='display:grid;grid-template-columns:1fr 165px;gap:8px;margin-bottom:6px'>"
            f"<div style='background:{f};border:2px solid {b};border-radius:12px;padding:8px'>"
            f"<div style='display:flex;align-items:baseline;gap:8px;margin-bottom:6px'><span style='background:{s};color:#fff;border-radius:50%;width:26px;height:26px;display:inline-flex;align-items:center;justify-content:center;font-weight:800'>{num}</span>"
            f"<b style='font-size:19px;color:{s}'>{title}</b><span style='font-size:12.5px;color:#333'>{q}</span></div>"
            f"<div style='display:grid;grid-template-columns:repeat({len(tiles)},1fr);gap:6px'>{tl}</div></div>"
            f"<div style='border:2px dashed {b};border-radius:12px;padding:8px;font-size:12.5px;line-height:1.45;background:#fff;display:flex;flex-direction:column;justify-content:center'>{ex}</div></div>")

c = "<div class=hdr>METHODOLOGY AND FRAMEWORK</div>"
c += "<div class=sub>How it works: detect → investigate → check</div>" + LEG
c += ("<div style='display:grid;grid-template-columns:1fr 165px;gap:8px;margin:0 0 4px'><div></div>"
      "<div style='text-align:center;font-weight:800;font-size:12.5px;color:#333'>EXAMPLE · STORE 27</div></div>")
c += stage("blue", 1, "Detect", "Which store-weeks sold far less than expected?", [
    tile("blue", "database", "Walmart data", "45 stores · 81 depts · 2010–12", ("ppl", "DATA")),
    tile("blue", "brain-circuit", "Forecast", "Extra Trees · expected sales", ("ml", "ML MODEL")),
    tile("blue", "triangle-alert", "Flag", "Global MAD · ≥ $3,072 below", ("ml", "ML MODEL")),
    tile("blue", "list-ordered", "Rank", "127 store-weeks by $ gap", ("code", "CODE"))],
    "<b>Week of Sep 14, 2012</b><br>Expected $1.75M<br>Actual $1.51M<br><b style='color:#1f5fbf'>Rank 1 of 127</b>")
c += "<div class=varr style='width:calc(100% - 173px)'>↓</div>"
c += stage("amber", 2, "Investigate", "What could explain the drop?", [
    tile("amber", "split", "Plan", "picks checks, writes searches", ("llm", "LLM")),
    tile("amber", "calculator", "Compare", "other stores, region, depts", ("code", "CODE")),
    tile("amber", "file-search", "Search reports", "68 reports · hybrid + filter", ("code", "CODE")),
    tile("amber", "message-square-text", "Explain", "possible factors, cited", ("llm", "LLM"))],
    "Other New York stores fell too<br>6 passages: NY Fed Beige Book, Walmart Q3 call<br><b style='color:#b07800'>Broad drop; Electronics looks local</b>")
c += "<div class=varr style='width:calc(100% - 173px)'>↓</div>"
c += stage("green", 3, "Check & deliver", "Can a store analyst trust and act on it?", [
    tile("green", "shield-check", "7 checks", "numbers, dates, sources", ("code", "CODE")),
    tile("green", "layout-dashboard", "Dashboard", "list, answer, sources, chat", ("code", "CODE")),
    tile("green", "user-check", "Analyst", "confirms or dismisses", ("ppl", "PEOPLE"))],
    "<b style='color:#25854a'>7 / 7 checks passed</b><br>Evidence: Strong<br>Status: analyst review")
c += ("<div class=sub>Knowledge sources for the agent</div><div class=flow>"
      + bx("grey", "newspaper", "Walmart reports", "earnings releases, calls, 10-K, 10-Q")
      + "<div style='width:8px'></div>" + bx("grey", "store", "Federal Reserve", "Beige Book, 12 districts")
      + "<div style='width:8px'></div>" + bx("grey", "chart-column", "NRF + EIA", "holiday forecast, fuel prices") + "</div>")
(H / "meth_c.html").write_text(page(c, 820, 1335, 1.3))
print("ok")
