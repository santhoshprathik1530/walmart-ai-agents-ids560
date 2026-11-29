"""Sales Exceptions: the store app for the ML model's flagged store-weeks (v4, 127 store-weeks). Rebuilt 2026-11-29.

    python3 -m streamlit run dashboard.py          (from app/; reads data/insights_v4.json, built by agents/insights.py)

The ML model decides what is an exception (flag, departments, priority). The AI agent answers the store user's question
for every flagged week: is the drop Walmart-wide (no store action), region-wide (for the regional team) or only this
store (the store should act), is the whole store down, what do Walmart's and the Fed's reports say, and what to check.

Users (demo sign-in, ?u=...): store27 = Store 27 manager, nyregion = New York State regional manager,
txregion = Texas regional manager, national = national sales analyst (also sees the agent's steps and the LLM run).
"""
from __future__ import annotations

import base64
import html
import json
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

APP = Path(__file__).parent
DATA = APP / "data"
st.set_page_config(page_title="Sales Exceptions · Walmart", page_icon="🛒", layout="wide",
                   initial_sidebar_state="collapsed")

# Walmart brand colours
BLUE, NAVY, SPARK, INK, GREY, LINE, LIGHT, SKY = ("#0053E2", "#001E60", "#FFC220", "#1A1A1A", "#5A5F66", "#E3E6EA",
                                                  "#F5F7FA", "#EAF1FF")
RED, RED_BG, GOLD, GOLD_BG = "#C8102E", "#FDECEE", "#7A5200", "#FFF4D1"
TONE = {  # where the drop sits -> (label, colour, background, chip text)
    "chain": ("Walmart-wide", BLUE, SKY, "Walmart-wide"),
    "region": ("Region-wide", GOLD, GOLD_BG, "Region-wide"),
    "store": ("Only this store", RED, RED_BG, "Store issue"),
}
BAR = {"chain": BLUE, "region": SPARK, "store": RED}

USERS = {
    "store27": dict(name="Store 27 manager", badge="27", scope="store", store=27, blurb="Store 27 · New York State"),
    "nyregion": dict(name="New York regional manager", badge="NY", scope="region", region="New York State",
                     blurb="Stores 15, 19, 24 and 27"),
    "txregion": dict(name="Texas regional manager", badge="TX", scope="region", region="Texas",
                     blurb="14 Texas stores"),
    "national": dict(name="National sales analyst", badge="US", scope="all",
                     blurb="All 45 stores, plus how the agent works"),
}
TEAM = ["Veronica Dinh", "Michaela Dennis", "Santhosh Kasam", "Labeeb Ahmed"]

# ------------------------------------------------------------------------------------------------ style
st.markdown(f"""<style>
  .stApp {{background:#fff;}}
  header[data-testid="stHeader"], [data-testid="stToolbar"], [data-testid="stDecoration"], footer {{display:none !important;}}
  .block-container {{padding:0 2.5rem 3rem; max-width:1240px;}}
  html, body, .stApp, button, input {{font-family:"Helvetica Neue", Helvetica, Arial, sans-serif;}}
  div.stButton > button {{border-radius:999px; font-weight:700;}}
  div.stButton > button[kind="primary"] {{background:{BLUE}; border-color:{BLUE};}}

  /* app bar */
  .st-key-appbar {{background:{BLUE}; width:calc(100% + 5rem) !important; max-width:none !important;
                   margin:-1rem -2.5rem 28px !important; padding:10px 2.5rem; min-height:64px; justify-content:center;}}
  .st-key-appbar [data-testid="stHorizontalBlock"] {{align-items:center;}}
  .st-key-appbar [data-testid="stMarkdownContainer"] {{margin:0;}}
  .brand {{display:flex; align-items:center; gap:12px; color:#fff;}}
  .brand img {{height:34px;}}
  .brand b {{font-size:1.3rem; font-weight:800; letter-spacing:-.01em;}}
  .brand span {{opacity:.85; font-size:.85rem; border-left:1px solid rgba(255,255,255,.45); padding-left:12px;}}
  .who {{display:flex; align-items:center; gap:10px; justify-content:flex-end; color:#fff;}}
  .who .av {{width:34px; height:34px; border-radius:50%; background:{SPARK}; color:{NAVY}; font-weight:900; font-size:.8rem;
            display:flex; align-items:center; justify-content:center;}}
  .who .nm {{font-weight:700; font-size:.9rem; line-height:1.15; text-align:right;}}
  .who .nm small {{display:block; font-weight:500; opacity:.85; font-size:.75rem;}}
  .st-key-appbar button {{background:transparent !important; color:#fff !important; border:1px solid rgba(255,255,255,.6) !important;}}
  .st-key-appbar button:hover {{background:#fff !important; color:{BLUE} !important;}}

  /* type */
  .crumb {{color:{GREY}; font-size:.85rem; margin-bottom:6px;}}
  .h1 {{color:{NAVY}; font-size:1.9rem; font-weight:800; line-height:1.15; margin:0; letter-spacing:-.01em;}}
  .h2 {{color:{NAVY}; font-size:1.2rem; font-weight:800; margin:34px 0 4px;}}
  .sub {{color:{GREY}; font-size:.98rem; margin-top:6px;}}
  .muted {{color:{GREY}; font-size:.88rem;}}
  .k {{color:{GREY}; font-size:.72rem; font-weight:800; text-transform:uppercase; letter-spacing:.07em;}}
  .chip {{display:inline-flex; align-items:center; gap:6px; font-size:.75rem; font-weight:800; border-radius:999px;
         padding:3px 10px; white-space:nowrap;}}
  .chip i {{width:7px; height:7px; border-radius:50%; display:inline-block;}}

  /* clickable cards: the whole card is one invisible button */
  [class*="st-key-row"] {{position:relative; border:1px solid {LINE}; border-radius:12px; padding:14px 18px;
                         background:#fff; transition:border-color .12s, box-shadow .12s; gap:0 !important;}}
  [class*="st-key-row"]:hover {{border-color:{BLUE}; box-shadow:0 2px 10px rgba(0,83,226,.10);}}
  [class*="st-key-row"] [data-testid="stMarkdownContainer"] {{margin-bottom:0 !important;}}
  [class*="st-key-rowond_"] {{border:2px solid {BLUE} !important; background:{SKY} !important;}}
  [class*="st-key-go_"] {{position:absolute !important; inset:0; width:auto !important; z-index:4; margin:0 !important;}}
  [class*="st-key-go_"] > div, [class*="st-key-go_"] .stButton {{width:100% !important; height:100% !important;}}
  [class*="st-key-go_"] button {{width:100% !important; height:100% !important; opacity:0; cursor:pointer;}}
  [class*="st-key-rowd"] {{padding:9px 14px;}}
  [data-testid="stVerticalBlock"]:has(> [class*="st-key-rowd"]) {{gap:8px;}}
  [class*="st-key-rowond"] {{padding:8px 13px !important;}}

  /* week list */
  .wk {{display:grid; grid-template-columns:64px 1fr 150px; gap:18px; align-items:center;}}
  .date {{text-align:center; border-right:1px solid {LINE}; padding-right:14px;}}
  .date b {{display:block; color:{NAVY}; font-size:1.5rem; font-weight:800; line-height:1;}}
  .date span {{color:{GREY}; font-size:.72rem; font-weight:800; letter-spacing:.06em;}}
  .wk-t {{color:{NAVY}; font-weight:800; font-size:1.02rem; display:flex; gap:10px; align-items:center; flex-wrap:wrap;}}
  .wk-l {{color:{INK}; font-size:.9rem; margin-top:4px; line-height:1.4; display:-webkit-box; -webkit-line-clamp:2;
         -webkit-box-orient:vertical; overflow:hidden;}}
  .wk-n {{text-align:right;}}
  .wk-n b {{display:block; color:{NAVY}; font-size:1.15rem; font-weight:800;}}
  .wk-n span {{color:{GREY}; font-size:.82rem;}}

  /* summary tiles */
  .tiles {{display:grid; grid-template-columns:repeat(4, 1fr); gap:14px; margin:22px 0 6px;}}
  .tile {{border:1px solid {LINE}; border-radius:12px; padding:14px 16px; background:#fff;}}
  .tile b {{display:block; font-size:1.7rem; font-weight:800; color:{NAVY}; line-height:1.1;}}
  .tile span {{color:{GREY}; font-size:.85rem;}}
  .tile.t-store {{border-top:4px solid {RED};}} .tile.t-region {{border-top:4px solid {SPARK};}}
  .tile.t-chain {{border-top:4px solid {BLUE};}} .tile.t-all {{border-top:4px solid {NAVY};}}

  /* sign in */
  .hero {{text-align:center; margin:26px auto 30px; max-width:720px;}}
  .hero h1 {{color:{NAVY}; font-size:2.3rem; font-weight:800; margin:0 0 10px; letter-spacing:-.02em;}}
  .hero p {{color:{GREY}; font-size:1.05rem; line-height:1.55; margin:0;}}
  .steps {{display:grid; grid-template-columns:repeat(3,1fr); gap:14px; max-width:900px; margin:0 auto 34px;}}
  .step {{background:{LIGHT}; border-radius:12px; padding:14px 16px; font-size:.9rem; color:{INK}; line-height:1.45;}}
  .step b {{display:block; color:{NAVY}; margin-bottom:2px;}}
  .user {{text-align:center; padding:8px 4px;}}
  .user .av {{width:58px; height:58px; border-radius:50%; background:{BLUE}; color:#fff; font-weight:900; font-size:1.15rem;
             display:flex; align-items:center; justify-content:center; margin:0 auto 12px;}}
  .user b {{display:block; color:{NAVY}; font-size:1.02rem;}}
  .user span {{display:block; color:{GREY}; font-size:.85rem; margin-top:2px;}}
  .user em {{display:inline-block; font-style:normal; margin-top:10px; color:{BLUE}; font-weight:800; font-size:.85rem;}}

  /* week page */
  .verdict {{border-radius:14px; padding:22px 26px; margin:22px 0 0;}}
  .verdict h2 {{font-size:1.6rem; font-weight:800; margin:6px 0 8px; line-height:1.2; color:{NAVY}; padding:0;}}
  .verdict p {{font-size:1.02rem; line-height:1.55; margin:0; color:{INK};}}
  .verdict .act {{display:inline-block; margin-top:12px; font-weight:800; font-size:.85rem; border-radius:999px; padding:4px 12px;
                 background:#fff;}}
  .panel {{border:1px solid {LINE}; border-radius:14px; padding:18px 22px; background:#fff;}}
  .ph {{color:{NAVY}; font-size:1.05rem; font-weight:800; margin:0 0 12px;}}
  .ladder {{display:grid; grid-template-columns:170px 1fr 70px; gap:12px 14px; align-items:center;}}
  .ladder .lab {{font-size:.9rem; color:{INK}; font-weight:700;}}
  .ladder .lab small {{display:block; color:{GREY}; font-weight:500; font-size:.78rem;}}
  .track {{position:relative; height:22px; background:{LIGHT}; border-radius:6px;}}
  .track .zero {{position:absolute; top:-4px; bottom:-4px; width:2px; background:#9AA1A9;}}
  .track .bar {{position:absolute; top:3px; bottom:3px; border-radius:4px;}}
  .ladder .val {{font-weight:800; color:{NAVY}; text-align:right; font-size:.95rem;}}
  .split {{display:flex; height:14px; border-radius:7px; overflow:hidden; margin:8px 0 8px; background:{LIGHT};}}
  .legend {{display:flex; gap:16px; flex-wrap:wrap; font-size:.85rem; color:{INK};}}
  .legend span {{display:inline-flex; align-items:center; gap:6px;}}
  .legend i {{width:10px; height:10px; border-radius:3px; display:inline-block;}}
  ul.why {{margin:0; padding-left:0; list-style:none;}}
  ul.why li {{padding:9px 0; border-bottom:1px solid {LINE}; font-size:.93rem; line-height:1.5; color:{INK}; margin:0;}}
  ul.why li:last-child {{border-bottom:none;}}
  ul.why li .k {{display:block; margin-bottom:1px;}}
  .why2 {{display:grid; grid-template-columns:1fr 1fr; gap:0 34px;}}
  .q {{border-left:3px solid {BLUE}; padding:2px 0 2px 12px; margin:6px 0 2px; font-style:italic; color:{INK};}}
  .src {{color:{GREY}; font-size:.8rem;}}
  .src a {{color:{BLUE}; text-decoration:none; font-weight:700;}}
  .st-key-todo {{border-radius:14px !important; padding:18px 22px !important; height:100%;}}
  .st-key-todo [data-testid="stCheckbox"] p {{font-size:.93rem; line-height:1.45;}}

  /* departments */
  .d-row {{display:grid; grid-template-columns:1fr 82px 92px; gap:10px; align-items:center; font-size:.92rem;}}
  .d-row b {{color:{NAVY};}}
  .d-row .r {{text-align:right; color:{INK}; line-height:1.2;}}
  .d-row .r small {{display:block; color:{GREY}; font-size:.74rem;}}
  .grp {{display:flex; align-items:center; gap:8px; margin:18px 0 10px; font-weight:800; color:{NAVY}; font-size:.92rem;}}
  .st-key-detail {{border:1px solid {LINE}; border-radius:14px; padding:20px 22px; border-top:5px solid {BLUE};}}
  .d-name {{color:{NAVY}; font-size:1.35rem; font-weight:800; line-height:1.2;}}
  .cmp {{display:grid; grid-template-columns:repeat(3,1fr); gap:10px; margin:14px 0 4px;}}
  .cmp div {{background:{LIGHT}; border-radius:10px; padding:10px 12px;}}
  .cmp b {{display:block; font-size:1.25rem; color:{NAVY};}}
  .cmp span {{color:{GREY}; font-size:.78rem; line-height:1.3; display:block;}}
  .qcard {{border:1px solid {LINE}; border-radius:10px; padding:10px 14px; margin:8px 0;}}
  .tag {{font-size:.7rem; font-weight:800; border-radius:999px; padding:2px 8px; margin-left:6px; white-space:nowrap;}}
  .tag.ex {{background:{SKY}; color:{BLUE};}} .tag.co {{background:{RED_BG}; color:{RED};}}
  .tag.af {{background:{LIGHT}; color:{GREY};}}
  .answer {{background:{LIGHT}; border-radius:12px; padding:14px 18px; font-size:.95rem; line-height:1.55; color:{INK};
           margin-top:10px;}}

  /* region grid */
  .grid {{border-collapse:separate; border-spacing:4px; width:100%;}}
  .grid th {{color:{GREY}; font-size:.68rem; font-weight:800; text-align:center; padding:2px; line-height:1.2;}}
  .grid td.s {{color:{NAVY}; font-weight:800; font-size:.86rem; white-space:nowrap; padding-right:8px;}}
  .grid td.c {{height:30px; min-width:30px; border-radius:6px; background:{LIGHT}; text-align:center; font-size:.72rem;
              font-weight:800; padding:0;}}
  .grid td.c a {{display:block; line-height:30px; color:#fff; text-decoration:none;}}
  .grid td.c a:hover {{outline:2px solid {NAVY}; border-radius:6px;}}
  .regbar {{display:flex; height:10px; border-radius:5px; overflow:hidden; background:{LIGHT}; min-width:120px;}}
  .regtab, .grid, .regtab tr, .grid tr {{border:none !important; background:none !important;}}
  .grid td, .grid th {{border:none !important;}}
  .regtab td {{padding:9px 8px; border:none !important; border-bottom:1px solid {LINE} !important;}}
  .regtab tr:last-child td {{border-bottom:none;}}

  /* footer */
  .foot {{margin-top:56px; padding-top:16px; border-top:1px solid {LINE}; color:{GREY}; font-size:.8rem;}}
  .team {{display:flex; gap:26px; flex-wrap:wrap; margin:12px 0 14px;}}
  .team img {{height:160px;}}
  @media (max-width:760px) {{ .wk {{grid-template-columns:52px 1fr;}} .wk-n {{display:none;}}
     .tiles, .steps, .why2 {{grid-template-columns:1fr 1fr;}} .block-container {{padding:0 1rem 2rem;}}
     .st-key-appbar {{width:calc(100% + 2rem) !important; margin:-1rem -1rem 18px !important; padding:10px 1rem;}}
     .brand span, .who .nm {{display:none;}} .ladder {{grid-template-columns:110px 1fr 56px;}} }}
</style>""", unsafe_allow_html=True)


# ------------------------------------------------------------------------------------------------ helpers
def h(t) -> str:
    return html.escape(str(t)).replace("$", "&#36;")


def html_(s: str, where=st):
    where.markdown(s, unsafe_allow_html=True)


def usd(x: float) -> str:
    x = float(x)
    if abs(x) >= 1e6:
        return f"${x / 1e6:,.2f}M"
    if abs(x) >= 10000:
        return f"${x / 1000:,.0f}K"
    return f"${x / 1000:,.1f}K" if abs(x) >= 1000 else f"${x:,.0f}"


def pct(x) -> str:
    return "—" if x is None else f"{x:+.1f}%"


def p0(x: float) -> str:
    return f"{x:+.1f}%" if abs(x) < 10 else f"{x:+.0f}%"


def day(d: str, fmt: str = "%b %-d, %Y") -> str:
    return pd.Timestamp(d).strftime(fmt)


def chip(tone: str, label: str | None = None) -> str:
    _, fg, bg, txt = TONE[tone]
    return f"<span class='chip' style='background:{bg};color:{fg}'><i style='background:{fg}'></i>{h(label or txt)}</span>"


def img64(f: Path) -> str:
    mime = {".svg": "image/svg+xml", ".png": "image/png", ".jpg": "image/jpeg"}[f.suffix.lower()]
    return f"data:{mime};base64,{base64.b64encode(f.read_bytes()).decode()}"


def spark() -> str:
    """Official Walmart Spark (brandcenter.walmart.com), never redrawn, not next to the wordmark."""
    f = APP / "assets" / "walmart_spark.svg"
    return f"<img src='{img64(f)}' alt='Walmart Spark'>" if f.exists() else ""


def nav(**params):
    u = st.query_params.get("u")
    st.query_params.clear()
    if u and "u" not in params:
        st.query_params["u"] = u
    for k, v in params.items():
        if v is not None:
            st.query_params[k] = str(v)
    st.rerun()


# ------------------------------------------------------------------------------------------------ data
@st.cache_data(show_spinner=False)
def load(mtime: float):
    d = json.loads((DATA / "insights_v4.json").read_text())
    rows = [dict(CaseID=k, Store=c["store"], Date=c["date"], Region=c["region"], Rank=c["rank"], Net=c["net"],
                 Pct=c["store_pct"], Top=c["top"], Whole=c["whole_store"], Head=c["headline"], Lead=c["lead"],
                 Flagged=c["n_flagged"]) for k, c in d["cases"].items()]
    return d, pd.DataFrame(rows)


@st.cache_data(show_spinner=False)
def llm_runs() -> dict:
    f = DATA / "agent_outputs_v3_v4.json"
    if not f.exists():
        return {}
    return {k: v for k, v in json.loads(f.read_text()).items() if "findings" in v.get("report", {})}


@st.cache_data(show_spinner=False)
def ml_depts() -> pd.DataFrame | None:
    f = DATA / "ml_v33_complete" / "per_store_mad_experiment" / "per_store_mad_department_flags.csv"
    if not f.exists():
        return None
    m = pd.read_csv(f, usecols=["Store", "Dept", "Date", "Actual", "Expected"])
    m = m[m.Expected > 0]
    return m.assign(Pct=(m.Actual / m.Expected - 1) * 100)


D, cases = load((DATA / "insights_v4.json").stat().st_mtime)
C, REGIONS = D["cases"], {int(k): v for k, v in D["regions"].items()}
uid = st.query_params.get("u")
user = USERS.get(uid)
cid = st.query_params.get("case")


def visible(u: dict) -> pd.DataFrame:
    if u["scope"] == "store":
        return cases[cases.Store == u["store"]]
    if u["scope"] == "region":
        return cases[cases.Region == u["region"]]
    return cases


def week_pct(store: int, date: str) -> float | None:
    return next((x["pct"] for x in D["trend"][str(store)] if x["date"] == date), None)


# ------------------------------------------------------------------------------------------------ shell
def app_bar(u: dict | None):
    with st.container(key="appbar"):
        a, b, c = st.columns([3, 2.4, 0.9] if u else [3, 0.1, 0.1], vertical_alignment="center")
        html_(f"<div class='brand'>{spark()}<b>Sales Exceptions</b><span>Why did sales come in below expected?</span>"
              f"</div>", a)
        if u:
            html_(f"<div class='who'><div class='nm'>{h(u['name'])}<small>{h(u['blurb'])}</small></div>"
                  f"<div class='av'>{h(u['badge'])}</div></div>", b)
            if c.button("Switch user", key="signout", width="stretch"):
                nav(u=None)


def team_html() -> str:
    out = []
    for n in TEAM:
        f = APP / "assets" / "team" / f"{n.lower().replace(' ', '_')}.png"
        if f.exists():
            out.append(f"<img src='{img64(f)}' alt='{h(n)}, photo and LinkedIn QR code'>")
    return "<div class='team'>" + "".join(out) + "</div>" if out else ""


def footer(team: bool):
    t = (f"<div style='color:{NAVY};font-weight:800;font-size:.95rem;margin-top:12px'>Meet the team "
         f"<span class='muted' style='font-weight:500'>· scan a code to connect on LinkedIn</span></div>{team_html()}"
         if team else "")
    html_(f"<div class='foot'>Flags and expected sales come from the ML team's model; the AI agent only explains them. "
          f"IDS 560 Team 2 · Fall 2026 · public Kaggle Walmart data (2012) and public Walmart, Federal Reserve and EIA "
          f"reports. Department and region names are publicly inferred. Student project, not an official Walmart tool."
          f"{t}</div>")


# ------------------------------------------------------------------------------------------------ sign in
def sign_in():
    html_(f"<div class='hero'><h1>Every flagged week, explained.</h1><p>The ML model flags the weeks where a store sold "
          f"well below expected. The AI agent then checks whether the drop happened across Walmart, across the region, "
          f"or only in this store, and says who should act.</p></div>"
          f"<div class='steps'><div class='step'><b>1 · The ML model flags</b>store-weeks and departments that came in far "
          f"below expected sales.</div><div class='step'><b>2 · The agent compares</b>the same week at all 45 stores, the "
          f"region's stores and every department of the store.</div><div class='step'><b>3 · It explains</b>with Walmart's "
          f"own reports and the Fed Beige Book, and lists what to check.</div></div>"
          f"<div style='text-align:center;color:{NAVY};font-weight:800;margin-bottom:12px'>Sign in as</div>")
    _, mid, _ = st.columns([0.3, 5, 0.3])
    for col, (k, u) in zip(mid.columns(len(USERS), gap="medium"), USERS.items()):
        v = visible(u)
        with col.container(key=f"row_user_{k}"):
            html_(f"<div class='user'><div class='av'>{h(u['badge'])}</div><b>{h(u['name'])}</b><span>{h(u['blurb'])}</span>"
                  f"<span>{len(v)} flagged week{'s' if len(v) != 1 else ''}</span><em>Sign in →</em></div>")
            if st.button("Sign in", key=f"go_user_{k}"):
                nav(u=k)


# ------------------------------------------------------------------------------------------------ home
def tiles(v: pd.DataFrame):
    n = v.Top.value_counts()
    html_(f"<div class='tiles'>"
          f"<div class='tile t-all'><b>{len(v)}</b><span>flagged weeks · {usd(v.Net.sum())} below expected</span></div>"
          f"<div class='tile t-store'><b>{n.get('store', 0)}</b><span>mostly a store issue: the store should act</span></div>"
          f"<div class='tile t-region'><b>{n.get('region', 0)}</b><span>mostly region-wide: for the regional team</span></div>"
          f"<div class='tile t-chain'><b>{n.get('chain', 0)}</b><span>mostly Walmart-wide: no store action</span></div>"
          f"</div>")


def week_list(v: pd.DataFrame, key: str, show_store: bool, per: int = 12):
    if v.empty:
        html_("<div class='muted' style='padding:18px 0'>No flagged weeks match.</div>")
        return
    pk = f"page_{key}"
    pages = max(1, -(-len(v) // per))
    page = min(st.session_state.get(pk, 0), pages - 1)
    for r in v.iloc[page * per:(page + 1) * per].itertuples():
        with st.container(key=f"row_{r.CaseID}"):
            who = f"Store {r.Store} · " if show_store else ""
            html_(f"<div class='wk'><div class='date'><span>{day(r.Date, '%b').upper()}</span><b>{day(r.Date, '%-d')}</b>"
                  f"<span>2012</span></div><div><div class='wk-t'>{h(who)}{h(r.Head)} {chip(r.Top)}</div>"
                  f"<div class='wk-l'>{h(r.Lead)}</div></div><div class='wk-n'><b>{usd(r.Net)} short</b>"
                  f"<span>{r.Pct:+.1f}% vs expected</span></div></div>")
            if st.button("Open", key=f"go_{r.CaseID}"):
                nav(case=r.CaseID)
    if pages > 1:
        a, b, c = st.columns([1, 2, 1])
        if a.button("← Previous", disabled=page == 0, key=f"prev_{key}"):
            st.session_state[pk] = page - 1
            st.rerun()
        html_(f"<div class='muted' style='text-align:center;padding-top:8px'>Page {page + 1} of {pages} · "
              f"{len(v)} weeks</div>", b)
        if c.button("Next →", disabled=page >= pages - 1, key=f"next_{key}", width="stretch"):
            st.session_state[pk] = page + 1
            st.rerun()


def filters(v: pd.DataFrame, key: str, stores: bool, regions: bool) -> pd.DataFrame:
    cols = st.columns([2.6] + ([1.1] if regions else []) + ([1.1] if stores else []), vertical_alignment="bottom")
    pick = cols[0].segmented_control("Show", ["All", "Store issue", "Region-wide", "Walmart-wide"], default="All",
                                     key=f"seg_{key}")
    m = {"Store issue": "store", "Region-wide": "region", "Walmart-wide": "chain"}
    if pick in m:
        v = v[v.Top == m[pick]]
    i = 1
    if regions:
        r = cols[i].selectbox("Region", ["All regions"] + sorted(cases.Region.unique()), key=f"reg_{key}")
        if r != "All regions":
            v = v[v.Region == r]
        i += 1
    if stores:
        s = cols[i].selectbox("Store", ["All stores"] + [f"Store {x}" for x in sorted(v.Store.unique())], key=f"st_{key}")
        if s != "All stores":
            v = v[v.Store == int(s.split()[1])]
    return v


def trend_chart(store: int, flagged: pd.DataFrame):
    t = pd.DataFrame(D["trend"][str(store)])
    t["chain"] = t.date.map(pd.Series(D["chain_trend"]))
    x = pd.to_datetime(t.date)
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=x, y=t.chain, name="Walmart overall", mode="lines",
                             line=dict(color="#9AA1A9", width=2, dash="dot"),
                             hovertemplate="Walmart overall %{y:+.1f}%<extra></extra>"))
    fig.add_trace(go.Scatter(x=x, y=t.pct, name=f"Store {store}", mode="lines", line=dict(color=NAVY, width=2.5),
                             hovertemplate=f"Store {store} %{{y:+.1f}}%<extra></extra>"))
    f = flagged.merge(t, left_on="Date", right_on="date")
    fig.add_trace(go.Scatter(x=pd.to_datetime(f.Date), y=f.pct, mode="markers", name="Flagged week",
                             marker=dict(size=13, color=[BAR[k] for k in f.Top], line=dict(color="#fff", width=2)),
                             hovertemplate="Flagged week · %{y:+.1f}%<extra></extra>"))
    fig.add_hline(y=0, line=dict(color=LINE, width=1))
    fig.update_layout(height=240, margin=dict(l=0, r=0, t=30, b=0), plot_bgcolor="#fff", paper_bgcolor="#fff",
                      yaxis=dict(ticksuffix="%", gridcolor=LIGHT, zeroline=False), xaxis=dict(showgrid=False),
                      legend=dict(orientation="h", y=1.15, x=0), font=dict(color=INK, size=12), hovermode="x unified")
    st.plotly_chart(fig, width="stretch", config=dict(displayModeBar=False))


def home_store(u: dict):
    v = visible(u).sort_values("Date", ascending=False)
    s = u["store"]
    html_(f"<div class='h1'>Store {s}</div><div class='sub'>{h(REGIONS[s])} · {len(v)} weeks flagged by the ML model "
          f"between Jul 20 and Oct 26, 2012</div>")
    tiles(v)
    html_("<div class='h2'>Your store vs expected, week by week</div><div class='muted'>Sales vs the ML model's expected "
          "sales, all departments. Dots are the flagged weeks, coloured by where the drop comes from.</div>")
    trend_chart(s, v)
    html_("<div class='h2'>Flagged weeks</div><div class='muted' style='margin-bottom:12px'>Newest first. Open a week to "
          "see where the drop comes from and what to check.</div>")
    v = filters(v, "s", stores=False, regions=False)
    week_list(v, "s", show_store=False)


def region_grid(u: dict, v: pd.DataFrame):
    stores = sorted(k for k, r in REGIONS.items() if r == u["region"])
    weeks = sorted(D["chain_trend"])
    flagged = {(r.Store, r.Date): r for r in v.itertuples()}
    head = "".join(f"<th>{day(w, '%b')}<br>{day(w, '%-d')}</th>" for w in weeks)
    body = []
    for s in stores:
        cells = []
        for w in weeks:
            r = flagged.get((s, w))
            if r is None:
                cells.append("<td class='c'></td>")
                continue
            fg = NAVY if r.Top == "region" else "#fff"
            cells.append(f"<td class='c' style='background:{BAR[r.Top]}'><a href='?u={uid}&amp;case={r.CaseID}' "
                         f"target='_self' style='color:{fg}' title='Store {s}, week ending {day(w)}: {h(r.Head)}'>"
                         f"{r.Pct:+.0f}</a></td>")
        body.append(f"<tr><td class='s'>Store {s}</td>{''.join(cells)}</tr>")
    html_(f"<div class='panel' style='overflow-x:auto'><table class='grid'><tr><th></th>{head}</tr>{''.join(body)}</table>"
          f"<div class='legend' style='margin-top:12px'><span><i style='background:{RED}'></i>Store issue</span>"
          f"<span><i style='background:{SPARK}'></i>Region-wide</span><span><i style='background:{BLUE}'></i>Walmart-wide"
          f"</span><span><i style='background:{LIGHT};border:1px solid {LINE}'></i>Not flagged</span></div>"
          f"<div class='muted' style='margin-top:6px'>Number = store vs expected sales that week, in %. Click a square to "
          f"open the week.</div></div>")


def shared_weeks(v: pd.DataFrame):
    """Weeks where two or more of the region's stores were flagged: worth a look together."""
    g = v.groupby("Date").agg(n=("Store", "nunique"), stores=("Store", lambda s: sorted(s)),
                              reg=("Top", lambda t: int((t == "region").sum())))
    g = g[g.n >= 2].sort_values(["n", "reg"], ascending=False)
    if g.empty:
        html_("<div class='panel'><div class='ph'>Weeks to look at together</div><div class='muted'>No week had two or more "
              "of your stores flagged.</div></div>")
        return
    items = "".join(f"<li><span class='k'>Week ending {day(d)}</span>{r.n} stores flagged together "
                    f"(Stores {', '.join(map(str, r.stores))})"
                    f"{' · ' + str(r.reg) + ' look region-wide' if r.reg else ''}</li>" for d, r in g.head(5).iterrows())
    html_(f"<div class='panel'><div class='ph'>Weeks to look at together</div><ul class='why'>{items}</ul></div>")


def home_region(u: dict):
    v = visible(u)
    stores = sorted(k for k, r in REGIONS.items() if r == u["region"])
    html_(f"<div class='h1'>{h(u['region'])}</div><div class='sub'>{len(stores)} stores · {len(v)} weeks flagged by the ML "
          f"model · {v.Store.nunique()} stores with at least one flag</div>")
    tiles(v)
    html_("<div class='h2'>Your stores, week by week</div><div class='muted' style='margin-bottom:10px'>A column with "
          "several coloured squares is a week where your stores fell together.</div>")
    a, b = st.columns([2.4, 1], gap="medium")
    with a:
        region_grid(u, v)
    with b:
        shared_weeks(v)
    html_("<div class='h2'>Flagged weeks</div><div class='muted' style='margin-bottom:12px'>Store issues first, then "
          "region-wide, then Walmart-wide; newest first within each.</div>")
    v = filters(v, "r", stores=True, regions=False)
    v = v.assign(o=v.Top.map({"store": 0, "region": 1, "chain": 2})).sort_values(["o", "Date"], ascending=[True, False])
    week_list(v, "r", show_store=True)


def home_national(u: dict):
    v = cases.sort_values("Rank")
    html_(f"<div class='h1'>All stores</div><div class='sub'>45 stores · {len(v)} weeks flagged by the ML model, "
          f"Jul 20 – Oct 26, 2012</div>")
    tiles(v)
    html_("<div class='h2'>By region</div><div class='muted' style='margin-bottom:10px'>Where each region's flagged weeks "
          "come from.</div>")
    rows = []
    for reg, x in sorted(v.groupby("Region"), key=lambda kv: -len(kv[1])):
        n = x.Top.value_counts()
        bar = "".join(f"<div style='width:{n.get(k, 0) / len(x) * 100:.1f}%;background:{BAR[k]}'></div>"
                      for k in ("store", "region", "chain"))
        rows.append(f"<tr><td style='color:{NAVY};font-weight:800'>{h(reg)}</td><td class='muted'>{x.Store.nunique()} "
                    f"stores flagged</td><td style='color:{NAVY};font-weight:800'>{len(x)} weeks</td><td style='width:38%'>"
                    f"<div class='regbar'>{bar}</div></td><td class='muted' style='white-space:nowrap'>"
                    f"{n.get('store', 0)} store · {n.get('region', 0)} region · {n.get('chain', 0)} Walmart</td>"
                    f"<td style='text-align:right;color:{NAVY};font-weight:700'>{usd(x.Net.sum())}</td></tr>")
    html_(f"<div class='panel'><table style='width:100%;border-collapse:collapse' class='regtab'>{''.join(rows)}</table>"
          f"<div class='legend' style='margin-top:12px'><span><i style='background:{RED}'></i>Store issue</span>"
          f"<span><i style='background:{SPARK}'></i>Region-wide</span><span><i style='background:{BLUE}'></i>"
          f"Walmart-wide</span></div></div>")
    html_("<div class='h2'>Flagged weeks</div><div class='muted' style='margin-bottom:12px'>In the ML model's priority "
          "order.</div>")
    v = filters(v, "n", stores=True, regions=True)
    week_list(v, "n", show_store=True, per=15)


# ------------------------------------------------------------------------------------------------ week page
def ladder(c: dict) -> str:
    rows = [("Walmart overall", f"all {c['chain_stores'] + 1} stores", c["chain_pct"], BLUE)]
    if c["region_pct"] is not None:
        rows.append((f"{c['region']} stores", f"Stores {', '.join(map(str, c['region_peers']))}", c["region_pct"], SPARK))
    rows.append((f"Store {c['store']}", "this store", c["store_pct"], RED))
    m = max(abs(r[2]) for r in rows) * 1.08 or 1
    zero = 97 if all(r[2] <= 0 for r in rows) else 62
    out = []
    for lab, small, p, col in rows:
        w = abs(p) / m * (zero if p < 0 else 100 - zero)
        left = zero - w if p < 0 else zero
        out.append(f"<div class='lab'>{h(lab)}<small>{h(small)}</small></div><div class='track'>"
                   f"<div class='bar' style='left:{left:.1f}%;width:{w:.1f}%;background:{col}'></div>"
                   f"<div class='zero' style='left:{zero}%'></div></div><div class='val'>{p:+.1f}%</div>")
    lv, region, s = c["level"], c["region"], c["store"]
    parts = [("chain", "shared by all of Walmart"), ("region", f"extra in {region}"), ("store", f"only at Store {s}")]
    split = "".join(f"<div style='width:{lv[k] * 100:.1f}%;background:{BAR[k]}'></div>" for k, _ in parts if lv[k] > 0)
    leg = "".join(f"<span><i style='background:{BAR[k]}'></i><b>{lv[k]:.0%}</b>&nbsp;{h(t)}</span>" for k, t in parts
                  if lv[k] > 0.005)
    basis = ("How the store's gap splits" if c["store_pct"] < 0
             else "How the flagged departments' shortfall splits")
    return (f"<div class='panel'><div class='ph'>Where the drop comes from</div>"
            f"<div class='muted' style='margin:-6px 0 14px'>Sales vs expected that week, all departments</div>"
            f"<div class='ladder'>{''.join(out)}</div>"
            f"<div class='k' style='margin-top:20px'>{h(basis)}</div><div class='split'>{split}</div>"
            f"<div class='legend'>{leg}</div></div>")


def why_list(c: dict) -> str:
    items = []
    wk = ("It was the weakest week of the summer for Walmart overall" if c["week_rank"] == 1 else
          f"Walmart overall was {c['chain_pct']:+.1f}% vs expected")
    items.append(("Walmart that week", f"{wk}; {c['chain_below']} of {c['chain_stores']} other stores came in below "
                                       f"expected."))
    if c["region_pct"] is not None:
        items.append((c["region"], f"The other {c['region']} stores were {c['region_pct']:+.1f}% together "
                                   f"({c['region_below']} of {c['region_stores']} below expected)."))
    typ = round(c["typical_share"] * c["depts_total"])
    items.append(("Inside the store", f"{c['depts_below']} of {c['depts_total']} departments came in below expected "
                                      f"(a typical store that week: {typ})."
                                      + (" Most of the store is down, which points to a store-wide cause."
                                         if c["whole_store"] else "")))
    for o in c["outside"]:
        items.append((o["k"], o["t"]))
    left = "".join(f"<li><span class='k'>{h(k)}</span>{h(t)}</li>" for k, t in items)
    ex = [q for q in c["store_quotes"] if q["stance"] == "explains"]
    co = [q for q in c["store_quotes"] if q["stance"] == "contrast"]
    ex.sort(key=lambda q: "Fed district" not in q["scope"])            # the store's own Fed district first
    qs = (ex[:1] + co[:1]) if c["top"] == "store" else (ex[:2] or co[:1])
    right = "".join(f"<li><span class='k'>{h(q['scope'])}</span>{h(q['why'])}<div class='q'>“{h(q['quote'])}”</div>"
                    f"<div class='src'>{h(q['source'])}, {day(q['published'])}"
                    f"{' · published after the week' if q['after_week'] else ''} · "
                    f"<a href='{h(q['url'])}' target='_blank'>open</a></div></li>" for q in qs)
    right = right or "<li class='muted'>No report line for this period and district.</li>"
    return (f"<div class='panel'><div class='ph'>Why it happened</div><div class='why2'><div><div class='k' "
            f"style='margin-bottom:4px;color:{NAVY}'>What the numbers show</div><ul class='why'>{left}</ul></div><div>"
            f"<div class='k' style='margin-bottom:4px;color:{NAVY}'>What Walmart and the Fed said</div>"
            f"<ul class='why'>{right}</ul></div></div></div>")


def todo_list(c: dict):
    with st.container(key="todo", border=True):
        html_("<div class='ph'>What to do next</div>")
        for i, p in enumerate(c["plan"]):
            html_(f"<div style='margin:8px 0 2px'>{chip(p['level'], p['who'])}</div>")
            if p["level"] == "chain":
                html_(f"<div style='font-size:.93rem;line-height:1.45;margin:4px 0 6px'>{h(p['what'])}</div>")
            else:
                st.checkbox(p["what"].replace("$", "\\$"), key=f"todo_{c['case_id']}_{i}")


def dept_rows(c: dict) -> int:
    sel_key = f"sel_{c['case_id']}"
    ds = c["departments"]
    order = [("store", "Only at this store"), ("region", f"Across {c['region']}"), ("chain", "Across Walmart")]
    first = next((d["dept"] for k, _ in order for d in ds if d["where"] == k), ds[0]["dept"])
    chosen = st.session_state.get(sel_key, first)
    for k, lab in order:
        g = [d for d in ds if d["where"] == k]
        if not g:
            continue
        html_(f"<div class='grp'>{chip(k, lab)}<span class='muted'>{len(g)} department{'s' if len(g) > 1 else ''} · "
              f"{usd(sum(d['short'] for d in g))} short</span></div>")
        for d in g:
            on = d["dept"] == chosen
            with st.container(key=f"row{'ond' if on else 'd'}_{c['case_id']}_{d['dept']}"):
                html_(f"<div class='d-row'><div><b>{h(d['name'])}</b></div><div class='r'>{usd(d['short'])}"
                      f"<small>short</small></div><div class='r'><b style='color:{TONE[k][1]}'>{d['pct']:+.0f}%</b>"
                      f"<small>Walmart {p0(d['chain_pct'])}</small></div></div>")
                if st.button("Select", key=f"go_d_{c['case_id']}_{d['dept']}"):
                    st.session_state[sel_key] = d["dept"]
                    st.rerun()
    return chosen


def dept_detail(c: dict, dept: int):
    d = next(x for x in c["departments"] if x["dept"] == dept)
    lab = TONE[d["where"]][0]
    with st.container(key="detail"):
        html_(f"<div style='display:flex;justify-content:space-between;gap:10px;align-items:center;flex-wrap:wrap'>"
              f"<div class='d-name'>{h(d['name'])}</div>{chip(d['where'], lab)}</div>"
              f"<div class='muted' style='margin-top:4px'>Sold {usd(d['actual'])} vs {usd(d['expected'])} expected · "
              f"{usd(d['short'])} short</div>"
              f"<div class='cmp'><div><b style='color:{RED}'>{d['pct']:+.0f}%</b><span>Store {c['store']}</span></div>"
              f"<div><b>{pct(d['region_pct'])}</b><span>other {h(c['region'])} stores ({d['region_below']} of "
              f"{d['region_stores']} below)</span></div><div><b>{d['chain_pct']:+.1f}%</b><span>all other stores "
              f"({d['chain_below']} of {d['chain_stores']} below)</span></div></div>"
              f"<div style='font-size:.95rem;line-height:1.55;margin-top:10px'>{h(d['why'])}</div>")
        m = ml_depts()
        if m is not None:
            g = m[(m.Dept == dept) & (m.Date == c["date"])].sort_values("Pct")
            peers = set(c["region_peers"])
            cols = [RED if s == c["store"] else SPARK if s in peers else "#C9D6F2" for s in g.Store]
            fig = go.Figure(go.Bar(x=[f"Store {s}" for s in g.Store], y=g.Pct.clip(-100, 100), marker_color=cols,
                                   hovertemplate="%{x}: %{y:+.1f}% vs expected<extra></extra>"))
            fig.update_layout(height=170, margin=dict(l=0, r=0, t=10, b=0), plot_bgcolor="#fff", paper_bgcolor="#fff",
                              xaxis=dict(showticklabels=False), yaxis=dict(ticksuffix="%", gridcolor=LIGHT,
                                                                           zerolinecolor="#9AA1A9"), bargap=.18)
            st.plotly_chart(fig, width="stretch", config=dict(displayModeBar=False), key=f"ev_{c['case_id']}_{dept}")
            html_(f"<div class='src' style='margin-top:-8px'>{h(d['name'])} at every store that week, vs expected. "
                  f"<b style='color:{RED}'>Red</b> = Store {c['store']}, <b style='color:{GOLD}'>yellow</b> = other "
                  f"{h(c['region'])} stores.</div>")
        if d["quotes"]:
            html_("<div class='k' style='margin:18px 0 4px'>What Walmart and the Fed said</div>")
            for q in d["quotes"][:3]:
                tag = ("<span class='tag co'>Category did well: look at the store</span>" if q["stance"] == "contrast"
                       else "<span class='tag af'>Background: a Walmart-wide trend</span>" if d["where"] == "store"
                       else "<span class='tag ex'>Explains the drop</span>")
                after = " · published after the week" if q["after_week"] else ""
                html_(f"<div class='qcard'><div style='font-size:.92rem'>{h(q['why'])} {tag}</div>"
                      f"<div class='q'>“{h(q['quote'])}”</div><div class='src'>{h(q['source'])}, {day(q['published'])} · "
                      f"{h(q['scope'])}{after} · <a href='{h(q['url'])}' target='_blank'>open</a></div></div>")
        html_("<div class='k' style='margin:18px 0 6px'>What to check</div>")
        if d["checks"]:
            for i, s in enumerate(d["checks"]):
                st.checkbox(s.replace("$", "\\$"), key=f"chk_{c['case_id']}_{dept}_{i}")
        else:
            html_("<div style='font-size:.93rem'>Nothing at the store: most Walmart stores fell in this department too. "
                  "Keep normal ordering and watch next week.</div>")


def breadth_chart(c: dict):
    sd = sorted(c["store_depts"], key=lambda x: x["pct"])
    cols = [RED if x["flagged"] else "#F2A3AE" if x["pct"] < 0 else "#B7C9EE" for x in sd]
    fig = go.Figure(go.Bar(x=[x["name"] for x in sd], y=[x["pct"] for x in sd], marker_color=cols,
                           hovertemplate="%{x}: %{y:+.1f}% vs expected<extra></extra>"))
    fig.update_layout(height=210, margin=dict(l=0, r=0, t=10, b=0), plot_bgcolor="#fff", paper_bgcolor="#fff",
                      xaxis=dict(showticklabels=False), yaxis=dict(ticksuffix="%", gridcolor=LIGHT, zerolinecolor="#9AA1A9"),
                      bargap=.15)
    st.plotly_chart(fig, width="stretch", config=dict(displayModeBar=False), key=f"br_{c['case_id']}")


def ask(c: dict):
    s, region, lv = c["store"], c["region"], c["level"]
    own = [d for d in c["departments"] if d["where"] == "store"]
    peers = {p: week_pct(p, c["date"]) for p in c["region_peers"]}
    qa = {
        "Is this just my store?":
            {"store": "Mostly yes.", "region": f"Mostly no: it is mostly a {region} drop.",
             "chain": "Mostly no: most of it happened across Walmart."}[c["top"]]
            + f" {c['nums']} Of the gap, {lv['store']:.0%} was only at Store {s}, {lv['chain']:.0%} was shared by all "
              f"of Walmart and {lv['region']:.0%} was extra in {region}."
            + (f" {c['depts_below']} of the store's {c['depts_total']} departments were below expected, so look for a "
               f"store-wide cause first." if c["whole_store"] else ""),
        f"How did the other {region} stores do?":
            ("That week, vs expected: " + "; ".join(f"Store {p} {v:+.1f}%" for p, v in
                                                    sorted(peers.items(), key=lambda kv: kv[1]))
             + f". Store {s} was {c['store_pct']:+.1f}%." if peers else f"There is no other store in {region}."),
        "Which departments should I walk first?":
            ("These fell only here, biggest first: " + "; ".join(
                f"{d['name']} ({usd(d['short'])} short, {d['pct']:+.0f}% while Walmart was {d['chain_pct']:+.0f}%)"
                for d in own[:4]) + "." if own else
             "None of the flagged departments fell only here: they fell at most other stores or across the region too."),
        "What did Walmart and the Fed say at the time?":
            " ".join(f"{q['source']} ({day(q['published'])}): “{q['quote']}”" for q in c["store_quotes"][:3])
            or "No report line for this period and district.",
    }
    pick = st.pills("Ask the agent", list(qa), key=f"ask_{c['case_id']}", label_visibility="collapsed")
    if pick:
        html_(f"<div class='answer'><b style='color:{NAVY}'>{h(pick)}</b><br>{h(qa[pick])}</div>")


def analyst(c: dict):
    with st.expander("How the agent got this answer (analyst view)"):
        n_q = len({q["id"] for d in c["departments"] for q in d["quotes"]} | {q["id"] for q in c["store_quotes"]})
        dist = f" ({c['district']} district)" if c["district"] else " (national; the district is not resolved)"
        steps = [
            ("Read the ML flag", f"Store {c['store']}, week ending {day(c['date'])}: {c['n_flagged']} departments flagged, "
                                 f"priority {c['rank']} of 127, status Needs analyst review (from the ML files, unchanged)."),
            ("Compared with every store", f"Each flagged department at the {c['chain_stores']} other stores and the "
                                          f"{c['region_stores']} other {c['region']} stores, using the ML model's expected "
                                          f"sales for all of them."),
            ("Looked inside the store", f"All {c['depts_total']} departments of the store that week."),
            ("Searched the reports", f"Walmart's {c['quarter']} reports and the Fed Beige Book covering the week{dist}: "
                                     f"{n_q} matching passages."),
            ("Wrote the answer", "Where the drop comes from, who should act, why, and what to check."),
            ("Checked it", "Every number comes from the ML files; every quote is verbatim from an approved source; the ML "
                           "flag is never questioned."),
        ]
        html_("<ul class='why'>" + "".join(f"<li><span class='k'>Step {i + 1} · {h(a)}</span>{h(b)}</li>"
                                           for i, (a, b) in enumerate(steps)) + "</ul>")
        x = llm_runs().get(c["case_id"])
        if x:
            html_(f"<div class='k' style='margin-top:14px'>Earlier LLM run · {h(x['llm']['model'])}</div>"
                  f"<div class='answer'>{h(x['report']['summary'])}</div>")


def week_page(u: dict, case_id: str):
    c = C[case_id]
    if st.button("← Back to all weeks", key="back"):
        nav()
    _, fg, bg, _ = TONE[c["tone"]]
    html_(f"<div class='crumb'>Store {c['store']} · {h(c['region'])} · flagged by the ML model · priority {c['rank']} of 127"
          f" · Needs analyst review</div><div class='h1'>Week ending {day(c['date'])}</div>"
          f"<div class='sub'>Sold <b style='color:{NAVY}'>{usd(c['store_actual'])}</b> vs {usd(c['store_expected'])} expected "
          f"· <b style='color:{RED}'>{usd(c['net'])} short ({c['store_pct']:+.1f}%)</b> · {c['n_flagged']} departments "
          f"flagged{' · ' + h(c['holiday']) + ' week' if c['holiday'] else ''}</div>")
    extra = "".join(f"<p style='margin-top:8px'>{h(e)}</p>" for e in c["extra"])
    html_(f"<div class='verdict' style='background:{bg};border-left:6px solid {fg}'><div class='k' style='color:{fg}'>"
          f"The AI agent's answer</div><h2>{h(c['headline'])}</h2><p>{h(c['lead'])}</p>{extra}"
          f"<span class='act' style='color:{fg}'>{h(c['act'])}</span></div>")
    html_("<div style='height:18px'></div>")
    a, b = st.columns([1.15, 1], gap="medium")
    html_(ladder(c), a)
    with b:
        todo_list(c)
    html_("<div style='height:16px'></div>")
    html_(why_list(c))

    html_(f"<div class='h2'>The {c['n_flagged']} departments the ML model flagged</div><div class='muted' "
          f"style='margin-bottom:4px'>Grouped by where the drop shows up. Select one to see every store and what the "
          f"reports say.</div>")
    l, r = st.columns([1, 1.15], gap="large")
    with l:
        dept = dept_rows(c)
    with r:
        html_("<div style='height:18px'></div>")
        dept_detail(c, dept)

    typ = round(c["typical_share"] * c["depts_total"])
    html_(f"<div class='h2'>Every department in Store {c['store']} that week</div><div class='muted'>"
          f"{c['depts_below']} of {c['depts_total']} below expected (a typical store that week: {typ}). "
          f"<b style='color:{RED}'>Dark red</b> = flagged by the ML model, light red = below expected, blue = above. "
          f"Hover for names.</div>")
    breadth_chart(c)
    html_("<div class='h2'>Ask the agent</div><div class='muted' style='margin-bottom:8px'>Pick a question.</div>")
    ask(c)
    if u["scope"] == "all":
        html_("<div style='height:16px'></div>")
        analyst(c)


# ------------------------------------------------------------------------------------------------ route
app_bar(user)
if not user:
    sign_in()
    footer(team=True)
elif cid and cid in C and cid in set(visible(user).CaseID):
    week_page(user, cid)
    footer(team=False)
else:
    {"store": home_store, "region": home_region, "all": home_national}[user["scope"]](user)
    footer(team=True)
