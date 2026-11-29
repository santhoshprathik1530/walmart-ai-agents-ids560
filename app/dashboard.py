"""Sales Exceptions: the store app for the ML model's flagged store-weeks (v4, 127 store-weeks).

    python3 -m streamlit run dashboard.py          (from app/; reads data/insights_v4.json, built by agents/insights.py)

Simplified 2026-11-29 (Santhosh): one clear flow on every flagged week.
  1 What happened    sold vs expected, how many departments were flagged, and how they split: fell at most Walmart
                     stores / across the region / only at this store; whether most of the store was down.
  2 Why              department by department in those three groups; each department says honestly whether a reason
                     was found (a shared trend, a report line) or not ("We could not find a reason").
  3 What to do next  split by who acts: the store, the regional team, or no action.
No single "who should act" verdict, no gap chart. Team cards only on the sign-in page.
Users (demo sign-in, ?u=...): store27, nyregion, txregion, national (national also sees how the agent worked).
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

BLUE, NAVY, SPARK, INK, GREY, LINE, LIGHT, SKY = ("#0053E2", "#001E60", "#FFC220", "#1A1A1A", "#5A5F66", "#E3E6EA",
                                                  "#F5F7FA", "#EAF1FF")
RED, RED_BG, GOLD, GOLD_BG = "#C8102E", "#FDECEE", "#7A5200", "#FFF4D1"
GROUP = {  # where a department fell -> (title, colour, background, one-line meaning)
    "chain": ("Down at most Walmart stores", BLUE, SKY,
              "These dropped at most stores this week, so the cause is outside your store."),
    "region": ("Down across {region}", GOLD, GOLD_BG,
               "These dropped at most {region} stores, but not across Walmart. The cause is likely in the region."),
    "store": ("Only at this store", RED, RED_BG,
              "Other stores did fine in these. Only this store dropped."),
}
WHO = {"store": (RED, RED_BG), "region": (GOLD, GOLD_BG), "chain": (BLUE, SKY)}

USERS = {
    "store27": dict(name="Store 27 manager", badge="27", scope="store", store=27, blurb="Store 27 · New York State"),
    "nyregion": dict(name="New York regional manager", badge="NY", scope="region", region="New York State",
                     blurb="Stores 15, 19, 24 and 27"),
    "txregion": dict(name="Texas regional manager", badge="TX", scope="region", region="Texas",
                     blurb="14 Texas stores"),
    "national": dict(name="National sales analyst", badge="US", scope="all", blurb="All 45 stores"),
}
TEAM = ["Veronica Dinh", "Michaela Dennis", "Santhosh Kasam", "Labeeb Ahmed"]

st.markdown(f"""<style>
  .stApp {{background:#fff;}}
  header[data-testid="stHeader"], [data-testid="stToolbar"], [data-testid="stDecoration"], footer {{display:none !important;}}
  .block-container {{padding:0 2.5rem 3rem; max-width:1040px;}}
  html, body, .stApp, button, input {{font-family:"Helvetica Neue", Helvetica, Arial, sans-serif;}}
  div.stButton > button {{border-radius:999px; font-weight:700;}}

  .st-key-appbar {{background:{BLUE}; width:calc(100% + 5rem) !important; max-width:none !important;
                   margin:-1rem -2.5rem 30px !important; padding:10px 2.5rem; min-height:64px; justify-content:center;}}
  .st-key-appbar [data-testid="stHorizontalBlock"] {{align-items:center;}}
  .brand {{display:flex; align-items:center; gap:12px; color:#fff;}}
  .brand img {{height:34px;}}
  .brand b {{font-size:1.3rem; font-weight:800;}}
  .who {{display:flex; align-items:center; gap:10px; justify-content:flex-end; color:#fff;}}
  .who .av {{width:34px; height:34px; border-radius:50%; background:{SPARK}; color:{NAVY}; font-weight:900; font-size:.8rem;
            display:flex; align-items:center; justify-content:center;}}
  .who .nm {{font-weight:700; font-size:.9rem; line-height:1.15; text-align:right;}}
  .who .nm small {{display:block; font-weight:500; opacity:.85; font-size:.75rem;}}
  .st-key-appbar button {{background:transparent !important; color:#fff !important; border:1px solid rgba(255,255,255,.6) !important;}}
  .st-key-appbar button:hover {{background:#fff !important; color:{BLUE} !important;}}

  .h1 {{color:{NAVY}; font-size:1.9rem; font-weight:800; line-height:1.15; margin:0;}}
  .sub {{color:{GREY}; font-size:.98rem; margin-top:6px;}}
  .muted {{color:{GREY}; font-size:.88rem;}}
  .h2 {{color:{NAVY}; font-size:1.15rem; font-weight:800; margin:34px 0 10px;}}
  .sec {{display:flex; align-items:center; gap:12px; color:{NAVY}; font-size:1.25rem; font-weight:800; margin:36px 0 12px;}}
  .sec i {{font-style:normal; width:30px; height:30px; border-radius:50%; background:{NAVY}; color:#fff; font-size:.9rem;
          display:flex; align-items:center; justify-content:center; flex:none;}}

  /* clickable cards: the whole card is one invisible button */
  [class*="st-key-row"] {{position:relative; border:1px solid {LINE}; border-radius:12px; padding:14px 18px; background:#fff;
                         transition:border-color .12s, box-shadow .12s; gap:0 !important;}}
  [class*="st-key-row"]:hover {{border-color:{BLUE}; box-shadow:0 2px 10px rgba(0,83,226,.10);}}
  [class*="st-key-row"] [data-testid="stMarkdownContainer"] {{margin-bottom:0 !important;}}
  [class*="st-key-go_"] {{position:absolute !important; inset:0; width:auto !important; z-index:4; margin:0 !important;}}
  [class*="st-key-go_"] > div, [class*="st-key-go_"] .stButton {{width:100% !important; height:100% !important;}}
  [class*="st-key-go_"] button {{width:100% !important; height:100% !important; opacity:0; cursor:pointer;}}

  .wk {{display:grid; grid-template-columns:60px 1fr 140px; gap:18px; align-items:center;}}
  .date {{text-align:center; border-right:1px solid {LINE}; padding-right:14px;}}
  .date b {{display:block; color:{NAVY}; font-size:1.45rem; font-weight:800; line-height:1;}}
  .date span {{color:{GREY}; font-size:.7rem; font-weight:800; letter-spacing:.06em;}}
  .wk-t {{color:{NAVY}; font-weight:800; font-size:1.02rem;}}
  .wk-l {{color:{INK}; font-size:.9rem; margin-top:3px;}}
  .wk-n {{text-align:right;}}
  .wk-n b {{display:block; color:{RED}; font-size:1.1rem; font-weight:800;}}
  .wk-n span {{color:{GREY}; font-size:.8rem;}}
  .pill {{display:inline-block; font-size:.72rem; font-weight:800; border-radius:999px; padding:2px 9px; margin-left:8px;
         background:{RED_BG}; color:{RED}; vertical-align:2px;}}

  .tiles {{display:grid; grid-template-columns:repeat(3, 1fr); gap:14px; margin:22px 0 6px;}}
  .tile {{border:1px solid {LINE}; border-radius:12px; padding:14px 16px;}}
  .tile b {{display:block; font-size:1.6rem; font-weight:800; color:{NAVY}; line-height:1.1;}}
  .tile span {{color:{GREY}; font-size:.85rem;}}

  .hero {{text-align:center; margin:26px auto 30px; max-width:680px;}}
  .hero h1 {{color:{NAVY}; font-size:2.2rem; font-weight:800; margin:0 0 10px;}}
  .hero p {{color:{GREY}; font-size:1.05rem; line-height:1.55; margin:0;}}
  .user {{text-align:center; padding:8px 4px;}}
  .user .av {{width:56px; height:56px; border-radius:50%; background:{BLUE}; color:#fff; font-weight:900; font-size:1.1rem;
             display:flex; align-items:center; justify-content:center; margin:0 auto 12px;}}
  .user b {{display:block; color:{NAVY}; font-size:1rem;}}
  .user span {{display:block; color:{GREY}; font-size:.85rem; margin-top:2px;}}

  /* week page */
  .happened {{border-left:5px solid {BLUE}; background:{LIGHT}; border-radius:0 12px 12px 0; padding:16px 22px;}}
  .happened p {{margin:0 0 8px; font-size:1.05rem; line-height:1.55; color:{INK};}}
  .happened p:last-child {{margin:0;}}
  .happened b {{color:{NAVY};}}
  .grp {{border-radius:12px; padding:12px 16px; margin:18px 0 8px;}}
  .grp b {{font-size:1rem;}}
  .grp span {{display:block; font-size:.88rem; color:{INK}; margin-top:2px;}}
  .dept {{border-bottom:1px solid {LINE}; padding:12px 4px;}}
  .dept:last-child {{border-bottom:none;}}
  .dept-h {{display:flex; justify-content:space-between; gap:12px; align-items:baseline;}}
  .dept-h b {{color:{NAVY}; font-size:1rem;}}
  .dept-h span {{color:{GREY}; font-size:.88rem; white-space:nowrap;}}
  .dept p {{margin:4px 0 0; font-size:.93rem; line-height:1.5; color:{INK};}}
  .nf {{display:inline-block; font-size:.72rem; font-weight:800; border-radius:999px; padding:1px 8px; background:{LIGHT};
       color:{GREY}; border:1px solid {LINE}; margin-left:8px; vertical-align:1px;}}
  .q {{border-left:3px solid {LINE}; padding:1px 0 1px 10px; margin:6px 0 0; font-size:.86rem; color:{GREY};}}
  .q i {{color:{INK};}}
  .q a {{color:{BLUE}; text-decoration:none; font-weight:700;}}
  .todo-who {{display:inline-block; font-size:.75rem; font-weight:800; border-radius:999px; padding:3px 10px; margin:12px 0 2px;}}
  .st-key-next [data-testid="stCheckbox"] p {{font-size:.95rem; line-height:1.45;}}

  .grid {{border-collapse:separate !important; border-spacing:4px; width:100%; border:none !important;}}
  .grid tr {{border:none !important; background:none !important;}}
  .grid th, .grid td {{border:none !important;}}
  .grid th {{color:{GREY}; font-size:.68rem; font-weight:800; text-align:center; padding:2px; line-height:1.2;}}
  .grid td.s {{color:{NAVY}; font-weight:800; font-size:.86rem; white-space:nowrap; padding-right:8px;}}
  .grid td.c {{height:30px; min-width:30px; border-radius:6px; background:{LIGHT}; text-align:center; font-size:.72rem;
              font-weight:800; padding:0;}}
  .grid td.c a {{display:block; line-height:30px; color:#fff; text-decoration:none;}}
  .regtab {{width:100%; border-collapse:collapse; border:none !important;}}
  .regtab tr {{border:none !important; background:none !important;}}
  .regtab td {{padding:10px 8px; border:none !important; border-bottom:1px solid {LINE} !important; font-size:.92rem;}}
  .panel {{border:1px solid {LINE}; border-radius:14px; padding:16px 20px;}}

  .foot {{margin-top:56px; padding-top:14px; border-top:1px solid {LINE}; color:{GREY}; font-size:.78rem;}}
  .team {{display:flex; gap:24px; flex-wrap:wrap; justify-content:center; margin:14px 0 6px;}}
  .team img {{height:150px;}}
  @media (max-width:760px) {{ .wk {{grid-template-columns:52px 1fr;}} .wk-n {{display:none;}} .tiles {{grid-template-columns:1fr;}}
     .block-container {{padding:0 1rem 2rem;}} .st-key-appbar {{width:calc(100% + 2rem) !important; margin:-1rem -1rem 18px !important;
     padding:10px 1rem;}} .who .nm {{display:none;}} }}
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


def day(d: str, fmt: str = "%b %-d, %Y") -> str:
    return pd.Timestamp(d).strftime(fmt)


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
    rows = []
    for k, c in d["cases"].items():
        n = {w: sum(x["where"] == w for x in c["departments"]) for w in ("chain", "region", "store")}
        rows.append(dict(CaseID=k, Store=c["store"], Date=c["date"], Region=c["region"], Rank=c["rank"], Net=c["net"],
                         Pct=c["store_pct"], Wide=c["store_wide"], Short=c["short"], Flagged=c["n_flagged"],
                         NChain=n["chain"], NRegion=n["region"], NStore=n["store"]))
    return d, pd.DataFrame(rows)


@st.cache_data(show_spinner=False)
def llm_runs() -> dict:
    f = DATA / "agent_outputs_v3_v4.json"
    if not f.exists():
        return {}
    return {k: v for k, v in json.loads(f.read_text()).items() if "findings" in v.get("report", {})}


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


# ------------------------------------------------------------------------------------------------ shell
def app_bar(u: dict | None):
    with st.container(key="appbar"):
        a, b, c = st.columns([3, 2.4, 0.9] if u else [3, 0.1, 0.1], vertical_alignment="center")
        html_(f"<div class='brand'>{spark()}<b>Sales Exceptions</b></div>", a)
        if u:
            html_(f"<div class='who'><div class='nm'>{h(u['name'])}<small>{h(u['blurb'])}</small></div>"
                  f"<div class='av'>{h(u['badge'])}</div></div>", b)
            if c.button("Switch user", key="signout", width="stretch"):
                nav(u=None)


def footer(team: bool = False):
    t = ""
    if team:
        imgs = [f"<img src='{img64(f)}' alt='{h(n)}, photo and LinkedIn QR code'>" for n in TEAM
                if (f := APP / "assets" / "team" / f"{n.lower().replace(' ', '_')}.png").exists()]
        t = (f"<div style='text-align:center;color:{NAVY};font-weight:800;font-size:.95rem;margin-top:8px'>Meet the team"
             f"</div><div class='team'>{''.join(imgs)}</div>")
    html_(f"<div class='foot'>{t}<div style='text-align:center'>Flags and expected sales come from the ML team's model; "
          f"the AI agent explains them. IDS 560 Team 2 · Fall 2026 · public Kaggle Walmart data (2012) and public Walmart "
          f"and Federal Reserve reports. Student project, not an official Walmart tool.</div></div>")


# ------------------------------------------------------------------------------------------------ sign in
def sign_in():
    html_("<div class='hero'><h1>Why did sales drop?</h1><p>The ML model flags weeks when a store sold far less than "
          "expected. The AI agent checks whether other stores dropped too, looks for reasons in Walmart's and the Federal "
          "Reserve's reports, and tells you what to check.</p></div>")
    _, mid, _ = st.columns([0.3, 5, 0.3])
    for col, (k, u) in zip(mid.columns(len(USERS), gap="medium"), USERS.items()):
        with col.container(key=f"row_user_{k}"):
            html_(f"<div class='user'><div class='av'>{h(u['badge'])}</div><b>{h(u['name'])}</b>"
                  f"<span>{h(u['blurb'])}</span><span>{len(visible(u))} flagged weeks</span></div>")
            if st.button("Sign in", key=f"go_user_{k}"):
                nav(u=k)


# ------------------------------------------------------------------------------------------------ home pages
def tiles(v: pd.DataFrame):
    html_(f"<div class='tiles'><div class='tile'><b>{len(v)}</b><span>weeks flagged by the ML model</span></div>"
          f"<div class='tile'><b>{usd(v.Net.sum())}</b><span>less than expected, all flagged weeks</span></div>"
          f"<div class='tile'><b>{int(v.NStore.sum())}</b><span>departments that dropped only at the store "
          f"(the ones to look into)</span></div></div>")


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
            wide = "<span class='pill'>Most of the store down</span>" if r.Wide else ""
            html_(f"<div class='wk'><div class='date'><span>{day(r.Date, '%b').upper()}</span><b>{day(r.Date, '%-d')}</b>"
                  f"<span>2012</span></div><div><div class='wk-t'>{h(who)}Week ending {day(r.Date)}{wide}</div>"
                  f"<div class='wk-l'>{h(r.Short)}</div></div><div class='wk-n'><b>−{usd(r.Net)}</b>"
                  f"<span>{abs(r.Pct):.0f}% less than expected</span></div></div>")
            if st.button("Open", key=f"go_{r.CaseID}"):
                nav(case=r.CaseID)
    if pages > 1:
        a, b, c = st.columns([1, 2, 1])
        if a.button("← Previous", disabled=page == 0, key=f"prev_{key}"):
            st.session_state[pk] = page - 1
            st.rerun()
        html_(f"<div class='muted' style='text-align:center;padding-top:8px'>Page {page + 1} of {pages}</div>", b)
        if c.button("Next →", disabled=page >= pages - 1, key=f"next_{key}", width="stretch"):
            st.session_state[pk] = page + 1
            st.rerun()


def trend_chart(store: int, flagged: pd.DataFrame):
    t = pd.DataFrame(D["trend"][str(store)])
    t["chain"] = t.date.map(pd.Series(D["chain_trend"]))
    x = pd.to_datetime(t.date)
    f = flagged.merge(t, left_on="Date", right_on="date")
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=x, y=t.chain, name="All Walmart stores", mode="lines",
                             line=dict(color="#9AA1A9", width=2, dash="dot"), hovertemplate="Walmart %{y:+.1f}%<extra></extra>"))
    fig.add_trace(go.Scatter(x=x, y=t.pct, name=f"Store {store}", mode="lines", line=dict(color=NAVY, width=2.5),
                             hovertemplate=f"Store {store} %{{y:+.1f}}%<extra></extra>"))
    fig.add_trace(go.Scatter(x=pd.to_datetime(f.Date), y=f.pct, mode="markers", name="Flagged week",
                             marker=dict(size=12, color=RED, line=dict(color="#fff", width=2)),
                             hovertemplate="Flagged %{y:+.1f}%<extra></extra>"))
    fig.add_hline(y=0, line=dict(color=LINE, width=1))
    fig.update_layout(height=220, margin=dict(l=0, r=0, t=30, b=0), plot_bgcolor="#fff", paper_bgcolor="#fff",
                      yaxis=dict(ticksuffix="%", gridcolor=LIGHT, zeroline=False), xaxis=dict(showgrid=False),
                      legend=dict(orientation="h", y=1.18, x=0), font=dict(color=INK, size=12), hovermode="x unified")
    st.plotly_chart(fig, width="stretch", config=dict(displayModeBar=False))


def home_store(u: dict):
    v = visible(u).sort_values("Date", ascending=False)
    s = u["store"]
    html_(f"<div class='h1'>Store {s}</div><div class='sub'>{h(REGIONS[s])} · Jul 20 – Oct 26, 2012</div>")
    tiles(v)
    html_("<div class='h2'>Sales vs expected, week by week</div>")
    trend_chart(s, v)
    html_("<div class='h2'>Flagged weeks</div>")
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
            else:
                shade = RED if r.Pct <= -6 else "#E0566B" if r.Pct <= -3 else "#EE97A4"
                cells.append(f"<td class='c' style='background:{shade}'><a href='?u={uid}&amp;case={r.CaseID}' "
                             f"target='_self' title='Store {s}, week ending {day(w)}'>{r.Pct:+.0f}</a></td>")
        body.append(f"<tr><td class='s'>Store {s}</td>{''.join(cells)}</tr>")
    html_(f"<div class='panel' style='overflow-x:auto'><table class='grid'><tr><th></th>{head}</tr>{''.join(body)}</table>"
          f"<div class='muted' style='margin-top:8px'>Red squares are flagged weeks; the number is the store's sales vs "
          f"expected, in %. A column with several red squares is a week where your stores dropped together. Click a "
          f"square to open it.</div></div>")


def home_region(u: dict):
    v = visible(u).sort_values("Date", ascending=False)
    stores = sorted(k for k, r in REGIONS.items() if r == u["region"])
    html_(f"<div class='h1'>{h(u['region'])}</div><div class='sub'>{len(stores)} stores · Jul 20 – Oct 26, 2012</div>")
    tiles(v)
    html_("<div class='h2'>Your stores, week by week</div>")
    region_grid(u, v)
    html_("<div class='h2'>Flagged weeks</div>")
    f = st.selectbox("Store", ["All stores"] + [f"Store {x}" for x in sorted(v.Store.unique())], key="st_r",
                     label_visibility="collapsed")
    if f != "All stores":
        v = v[v.Store == int(f.split()[1])]
    week_list(v, "r", show_store=True)


def home_national(u: dict):
    v = cases.sort_values("Rank")
    html_(f"<div class='h1'>All stores</div><div class='sub'>45 stores · Jul 20 – Oct 26, 2012</div>")
    tiles(v)
    html_("<div class='h2'>By region</div>")
    rows = []
    for reg, x in sorted(v.groupby("Region"), key=lambda kv: -len(kv[1])):
        rows.append(f"<tr><td style='color:{NAVY};font-weight:800'>{h(reg)}</td><td>{len(x)} weeks · "
                    f"{x.Store.nunique()} stores</td><td style='color:{GREY}'>{int(x.NStore.sum())} departments dropped "
                    f"only at the store</td><td style='text-align:right;color:{RED};font-weight:800'>−{usd(x.Net.sum())}"
                    f"</td></tr>")
    html_(f"<div class='panel'><table class='regtab'>{''.join(rows)}</table></div>")
    html_("<div class='h2'>Flagged weeks</div><div class='muted' style='margin:-4px 0 10px'>In the ML model's priority "
          "order.</div>")
    a, b, _ = st.columns([1, 1, 2])
    r = a.selectbox("Region", ["All regions"] + sorted(cases.Region.unique()), key="reg_n", label_visibility="collapsed")
    if r != "All regions":
        v = v[v.Region == r]
    s = b.selectbox("Store", ["All stores"] + [f"Store {x}" for x in sorted(v.Store.unique())], key="st_n",
                    label_visibility="collapsed")
    if s != "All stores":
        v = v[v.Store == int(s.split()[1])]
    week_list(v, "n", show_store=True, per=15)


# ------------------------------------------------------------------------------------------------ week page
def section(n: int, title: str):
    html_(f"<div class='sec'><i>{n}</i>{h(title)}</div>")


def dept_html(d: dict) -> str:
    tag = "<span class='nf'>No reason found</span>" if d["status"] in ("none", "store_wide") else ""
    out = (f"<div class='dept'><div class='dept-h'><div><b>{h(d['name'])}</b>{tag}</div><span>−{usd(d['short'])} · "
           f"{h(d['less'])}</span></div><p>{h(d['reason'])}</p>")
    q = d.get("quote")
    if q:
        out += (f"<div class='q'><i>“{h(q['quote'])}”</i><br>{h(q['source'])}, {day(q['published'])} · "
                f"<a href='{h(q['url'])}' target='_blank'>source</a></div>")
    if d.get("note"):
        nq = d["note_quote"]
        out += (f"<div class='q'>{h(d['note'])} So the drop is not the market. <i>“{h(nq['quote'])}”</i> "
                f"· <a href='{h(nq['url'])}' target='_blank'>source</a></div>")
    return out + "</div>"


def why(c: dict):
    for k in ("chain", "region", "store"):
        g = [d for d in c["departments"] if d["where"] == k]
        if not g:
            continue
        title, fg, bg, line = GROUP[k]
        title, line = title.format(region=c["region"]), line.format(region=c["region"])
        html_(f"<div class='grp' style='background:{bg}'><b style='color:{fg}'>{h(title)} · {len(g)} "
              f"department{'s' if len(g) > 1 else ''}</b><span>{h(line)}</span></div>")
        html_("".join(dept_html(d) for d in g[:5]))
        if len(g) > 5:
            with st.expander(f"Show {len(g) - 5} more"):
                html_("".join(dept_html(d) for d in g[5:]))


def next_steps(c: dict):
    with st.container(key="next"):
        last = None
        for i, n in enumerate(c["nexts"]):
            fg, bg = WHO[n["level"]]
            if n["who"] != last:
                html_(f"<span class='todo-who' style='background:{bg};color:{fg}'>{h(n['who'])}</span>")
            last = n["who"]
            if n["level"] == "chain":
                html_(f"<div style='font-size:.95rem;line-height:1.45;margin:4px 0 6px'>{h(n['what'])}</div>")
            else:
                st.checkbox(n["what"].replace("$", "\\$"), key=f"todo_{c['case_id']}_{i}")


def analyst(c: dict):
    with st.expander("How the agent got this answer"):
        dist = f"the {c['district']} Fed district" if c["district"] else "all Fed districts (the store's is not known)"
        steps = [
            f"Took the ML model's flag as given: {c['n_flagged']} departments, priority {c['rank']} of 127.",
            f"Compared each flagged department with the same department at the other {c['chain_stores']} stores and "
            f"the {c['region_stores']} other {c['region']} stores, using the ML model's expected sales for all of them.",
            f"Looked at all {c['depts_total']} departments of the store that week.",
            f"Searched Walmart's {c['quarter']} reports and the Fed Beige Book for {dist}.",
            "Wrote the answer and checked it: numbers from the ML files, quotes word for word from the reports.",
        ]
        html_("<ol style='font-size:.92rem;line-height:1.6;margin:0'>" + "".join(f"<li>{h(s)}</li>" for s in steps)
              + "</ol>")
        x = llm_runs().get(c["case_id"])
        if x:
            html_(f"<div class='muted' style='margin-top:10px'><b>Earlier LLM answer ({h(x['llm']['model'])}):</b> "
                  f"{h(x['report']['summary'])}</div>")


def week_page(u: dict, case_id: str):
    c = C[case_id]
    if st.button("← All weeks", key="back"):
        nav()
    html_(f"<div class='muted' style='margin-top:6px'>Store {c['store']} · {h(c['region'])}</div>"
          f"<div class='h1'>Week ending {day(c['date'])}</div>")

    section(1, "What happened")
    paras = [c["happened"], c["split"], c["wide"]]
    html_("<div class='happened'>" + "".join(f"<p>{h(p)}</p>" for p in paras if p) + "</div>")

    section(2, "Why it happened")
    why(c)

    section(3, "What to do next")
    next_steps(c)

    if u["scope"] == "all":
        html_("<div style='height:24px'></div>")
        analyst(c)


# ------------------------------------------------------------------------------------------------ route
app_bar(user)
if not user:
    sign_in()
    footer(team=True)
elif cid and cid in C and cid in set(visible(user).CaseID):
    week_page(user, cid)
    footer()
else:
    {"store": home_store, "region": home_region, "all": home_national}[user["scope"]](user)
    footer()
