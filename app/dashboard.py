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
st.set_page_config(page_title="Sales Exceptions · Forecasting Exception Detection", page_icon="🛒", layout="wide",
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
DOT = {"chain": BLUE, "region": SPARK, "store": RED}
WHO = {"store": (RED, RED_BG), "region": (GOLD, GOLD_BG), "chain": (BLUE, SKY)}

USERS = {
    "store27": dict(name="Store 27 manager", badge="27", scope="store", store=27, blurb="Store 27 · New York State"),
    "nyregion": dict(name="New York regional manager", badge="NY", scope="region", region="New York State",
                     blurb="Stores 19, 24 and 27"),
    "txregion": dict(name="Texas regional manager", badge="TX", scope="region", region="Texas",
                     blurb="Stores 6 and 11"),
    "national": dict(name="National sales analyst", badge="US", scope="all", blurb="All demo stores"),
}
DEMO_STORES = {19, 24, 27, 6, 11}   # the demo shows only these stores (Santhosh, 2026-11-29); other flags are hidden
TEAM = ["Veronica Dinh", "Michaela Dennis", "Santhosh Kasam", "Labeeb Ahmed"]
PROFESSOR, SPONSOR = "Fatemeh Sarayloo", "Anjali Garg"
REPO = "https://github.com/santhoshprathik1530/walmart-ai-agents-ids560"
STEPS = [("Pick who you are", "Each person sees only their own stores."),
         ("Open a flagged week", "The ML model flagged these weeks for a drop in sales."),
         ("See what the AI agent found", "For each department: where it dropped, the reason, and what to check.")]

st.markdown(f"""<style>
  .stApp {{background:#fff;}}
  header[data-testid="stHeader"], [data-testid="stToolbar"], [data-testid="stDecoration"], footer {{display:none !important;}}
  .block-container {{padding:0 2.5rem 3rem; max-width:1320px;}}
  .stApp {{overflow-x:hidden;}}
  html, body, .stApp, button, input {{font-family:"Helvetica Neue", Helvetica, Arial, sans-serif;}}
  div.stButton > button {{border-radius:999px; font-weight:700;}}

  .st-key-appbar {{background:{BLUE}; width:100vw !important; max-width:none !important;
                   margin:-1rem 0 30px calc(50% - 50vw) !important; min-height:64px; justify-content:center;
                   padding:10px max(2.5rem, calc(50vw - 660px + 2.5rem));}}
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
  .eyebrow {{color:{BLUE}; font-size:.85rem; font-weight:800; letter-spacing:.03em; margin-bottom:10px;}}
  .hero h1 {{color:{NAVY}; font-size:2.2rem; font-weight:800; margin:0 0 10px;}}
  .hero p {{color:{GREY}; font-size:1.05rem; line-height:1.55; margin:0;}}
  .user {{text-align:center; padding:8px 4px; min-height:118px;}}
  .user .av {{width:56px; height:56px; border-radius:50%; background:{BLUE}; color:#fff; font-weight:900; font-size:1.1rem;
             display:flex; align-items:center; justify-content:center; margin:0 auto 12px;}}
  .user b {{display:block; color:{NAVY}; font-size:1rem;}}
  .user span {{display:block; color:{GREY}; font-size:.85rem; margin-top:2px;}}

  /* week dashboard */
  .kpis {{display:grid; grid-template-columns:repeat(4,1fr); gap:12px;}}
  .kpi {{border:1px solid {LINE}; border-radius:12px; padding:14px 16px;}}
  .kpi b {{display:block; font-size:1.5rem; font-weight:800; line-height:1.15;}}
  .kpi span {{display:block; color:{GREY}; font-size:.8rem; font-weight:700; text-transform:uppercase;
              letter-spacing:.05em; margin-bottom:4px;}}
  .kpi small {{display:block; color:{GREY}; font-size:.8rem; margin-top:2px;}}
  .dr em {{font-style:normal; color:{GREY};}} .dr em.ok {{color:#0B6B3A; font-weight:700;}}
  .summary {{border:1px solid {LINE}; border-radius:14px; padding:18px 22px; margin-top:14px;}}
  .summary p {{margin:0; font-size:1.02rem; line-height:1.55; color:{INK};}}
  .k {{color:{GREY}; font-size:.72rem; font-weight:800; text-transform:uppercase; letter-spacing:.07em;}}
  .sbar {{display:flex; height:12px; border-radius:6px; overflow:hidden; gap:2px; margin:8px 0 10px;}}
  .legend {{display:flex; gap:18px; flex-wrap:wrap; font-size:.88rem; color:{INK};}}
  .legend span {{display:inline-flex; align-items:center; gap:6px;}}
  .legend i {{width:10px; height:10px; border-radius:3px; display:inline-block;}}
  .alert {{margin-top:14px; background:{RED_BG}; color:{RED}; border-radius:10px; padding:10px 14px; font-size:.92rem;
          font-weight:600;}}
  [class*="st-key-rowd"] {{padding:10px 14px;}}
  .dr {{display:grid; grid-template-columns:10px 1fr auto; gap:12px; align-items:center;}}
  .dr i {{width:10px; height:10px; border-radius:50%;}}
  .dr b {{display:block; color:{NAVY}; font-size:.95rem;}}
  .dr span {{display:block; color:{GREY}; font-size:.78rem;}}
  .dr-n {{text-align:right;}}
  .dr-n b {{color:{RED}; display:block;}}
  .d-top {{display:flex; justify-content:space-between; gap:12px; align-items:flex-start;}}
  .d-name {{color:{NAVY}; font-size:1.4rem; font-weight:800; line-height:1.2; margin-bottom:8px;}}
  .chip {{display:inline-block; font-size:.75rem; font-weight:800; border-radius:999px; padding:3px 10px;}}
  .d-gap {{text-align:right;}}
  .d-gap b {{display:block; color:{RED}; font-size:1.4rem; font-weight:800;}}
  .d-gap span {{color:{GREY}; font-size:.8rem;}}
  .cmp2 {{display:grid; grid-template-columns:150px 1fr 56px; gap:8px 10px; align-items:center; font-size:.85rem;}}
  .ct {{position:relative; height:16px; background:{LIGHT}; border-radius:4px;}}
  .cz {{position:absolute; left:50%; top:-3px; bottom:-3px; width:1px; background:#9AA1A9;}}
  .cb {{position:absolute; top:2px; bottom:2px; border-radius:3px;}}
  .cv {{text-align:right; font-weight:800; color:{NAVY};}}
  .todo {{display:flex; flex-wrap:wrap; gap:10px; align-items:center; border:1px solid {LINE}; border-radius:12px;
          padding:12px 16px; margin-top:12px; font-size:.95rem;}}
  .todo i {{font-style:normal; color:{LINE};}}
  .bdg {{display:inline-block; font-style:normal; font-size:.7rem; font-weight:800; border-radius:999px;
         padding:1px 8px; margin-top:3px;}}
  .st-key-ask {{border-radius:14px !important; padding:16px 20px !important;}}
  .ph {{color:{NAVY}; font-size:1.05rem; font-weight:800; margin:0 0 10px;}}
  .answer {{background:{LIGHT}; border-radius:12px; padding:14px 18px; font-size:.96rem; line-height:1.55; color:{INK};
           margin-top:8px;}}
  .gh {{font-size:.75rem; font-weight:800; text-transform:uppercase; letter-spacing:.06em; margin:14px 0 6px;}}
  .finding {{border-left:4px solid {BLUE}; padding:4px 0 4px 14px; font-size:1.05rem; line-height:1.6; color:{INK};}}
  .reason {{font-size:1.02rem; line-height:1.55; color:{INK};}}
  .st-key-next {{border-radius:14px !important; padding:6px 20px 12px !important;}}
  @media (max-width:760px) {{ .kpis {{grid-template-columns:1fr 1fr;}} .cmp2 {{grid-template-columns:100px 1fr 50px;}} }}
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

  .steps {{display:grid; grid-template-columns:repeat(3,1fr); gap:14px; margin:34px auto 0; max-width:900px;}}
  .step {{display:flex; gap:12px; align-items:flex-start; background:{LIGHT}; border-radius:12px; padding:14px 16px;}}
  .step i {{font-style:normal; flex:none; width:28px; height:28px; border-radius:50%; background:{SPARK}; color:{NAVY};
           font-weight:900; font-size:.85rem; display:flex; align-items:center; justify-content:center;}}
  .step b {{display:block; color:{NAVY}; font-size:.95rem;}}
  .step span {{display:block; color:{GREY}; font-size:.84rem; line-height:1.4; margin-top:2px;}}
  .credits {{text-align:center; color:{INK}; font-size:.9rem; margin:18px 0 8px; line-height:1.7;}}
  .credits b {{color:{NAVY};}}
  .credits a {{display:inline-block; margin-top:6px; border:1px solid {NAVY}; color:{NAVY}; border-radius:999px;
              padding:4px 14px; font-weight:700; text-decoration:none; font-size:.85rem;}}
  .credits a:hover {{background:{NAVY}; color:#fff;}}
  .credits img {{height:42px; display:block; margin:0 auto 8px;}}
  .rv {{display:inline-block; font-size:.72rem; font-weight:800; border-radius:999px; padding:2px 9px; margin-left:8px;
       background:#E6F4EC; color:#0B6B3A; vertical-align:2px;}}
  .rvd {{color:#0B6B3A; font-weight:700; font-size:.9rem; text-align:right;}}
  .how {{font-size:.92rem; line-height:1.55; color:{INK};}}
  .how p {{margin:0 0 8px;}}
  .how b {{color:{NAVY};}}
  /* department grid */
  .mi {{font-family:"Material Symbols Rounded"; font-weight:normal; font-style:normal; font-size:22px; line-height:1;
       letter-spacing:normal; text-transform:none; white-space:nowrap; direction:ltr; -webkit-font-smoothing:antialiased;
       font-feature-settings:"liga";}}
  [class*="st-key-rowg_"] {{padding:0 !important; overflow:hidden; height:100%;}}
  .dc {{padding:16px 16px 14px; position:relative; min-height:128px;}}
  .dc-bar {{position:absolute; top:0; left:0; right:0; height:4px;}}
  .dc-top {{display:flex; justify-content:space-between; align-items:center;}}
  .dc-ic {{width:38px; height:38px; border-radius:50%; background:{LIGHT}; color:{NAVY}; display:flex;
          align-items:center; justify-content:center;}}
  .dc-gap {{color:{RED}; font-weight:800; font-size:1.05rem;}}
  .dc-name {{color:{NAVY}; font-weight:800; font-size:.95rem; line-height:1.25; margin:10px 0 6px; min-height:2.5em;}}
  .dlg-ic {{display:flex; align-items:center; gap:10px; color:{GREY}; font-size:.85rem; margin-bottom:12px;}}
  .foot {{margin-top:56px; padding-top:14px; border-top:1px solid {LINE}; color:{GREY}; font-size:.78rem;}}
  .team {{display:flex; gap:24px; flex-wrap:wrap; justify-content:center; margin:14px 0 6px;}}
  .team img {{height:150px;}}
  @media (max-width:760px) {{ .wk {{grid-template-columns:52px 1fr;}} .wk-n {{display:none;}} .tiles, .steps {{grid-template-columns:1fr;}}
     .block-container {{padding:0 1rem 2rem;}} .st-key-appbar {{padding:10px 1rem;}} .who .nm {{display:none;}} }}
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
cases = cases[cases.Store.isin(DEMO_STORES)].reset_index(drop=True)
C, REGIONS = D["cases"], {int(k): v for k, v in D["regions"].items()}
uid = st.query_params.get("u")
user = USERS.get(uid)
cid = st.query_params.get("case")


REVIEWED = st.session_state.setdefault("reviewed", {})   # case id -> (who, when); kept for this browser session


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
        logo = APP / "assets" / "uic_logo.png"     # drop the official UIC logo here and it shows; never redrawn
        logo = f"<img src='{img64(logo)}' alt='University of Illinois Chicago'>" if logo.exists() else ""
        t = (f"<div style='text-align:center;color:{NAVY};font-weight:800;font-size:.95rem;margin-top:8px'>Meet the team"
             f"</div><div class='team'>{''.join(imgs)}</div><div class='credits'>{logo}"
             f"<b>Professor:</b> {h(PROFESSOR)} · <b>Sponsor:</b> {h(SPONSOR)}, Walmart<br>"
             f"IDS 560 · University of Illinois Chicago<br>"
             f"<a href='{REPO}' target='_blank'>View the code on GitHub</a></div>")
    html_(f"<div class='foot'>{t}<div style='text-align:center'>Flags and expected sales come from the ML team's model; "
          f"the AI agent explains them. IDS 560 Team 2 · Fall 2026 · public Kaggle Walmart data (2012) and public Walmart "
          f"and Federal Reserve reports. Student project, not an official Walmart tool.</div></div>")


# ------------------------------------------------------------------------------------------------ sign in
def sign_in():
    html_("<div class='hero'><div class='eyebrow'>IDS 560 · Team 2 — Forecasting Exception Detection with AI Agents "
          "Investigation</div><h1>Why did sales drop?</h1><p>The ML model flags weeks when a store sold far less than "
          "expected. The AI agent checks whether other stores dropped too, looks for reasons in Walmart's and the Federal "
          "Reserve's reports, and tells you what to check.</p></div>")
    _, mid, _ = st.columns([0.3, 5, 0.3])
    for col, (k, u) in zip(mid.columns(len(USERS), gap="medium"), USERS.items()):
        with col.container(key=f"row_user_{k}"):
            html_(f"<div class='user'><div class='av'>{h(u['badge'])}</div><b>{h(u['name'])}</b></div>")
            if st.button("Sign in", key=f"go_user_{k}"):
                nav(u=k)
    html_("<div class='steps'>" + "".join(f"<div class='step'><i>{i}</i><div><b>{h(t)}</b><span>{h(d)}</span></div></div>"
                                          for i, (t, d) in enumerate(STEPS, 1)) + "</div>")


# ------------------------------------------------------------------------------------------------ home pages
def tiles(v: pd.DataFrame):
    html_(f"<div class='tiles'><div class='tile'><b>{len(v)}</b><span>weeks flagged by the ML model</span></div>"
          f"<div class='tile'><b>{usd(v.Net.sum())}</b><span>less than expected, all flagged weeks</span></div>"
          f"<div class='tile'><b>{int(v.NStore.sum())}</b><span>departments to check in the store</span></div></div>")


def week_list(v: pd.DataFrame, key: str, show_store: bool, per: int = 12):
    if v.empty:
        html_("<div class='muted' style='padding:18px 0'>No flagged weeks match.</div>")
        return
    pk = f"page_{key}"
    pages = max(1, -(-len(v) // per))
    page = min(st.session_state.get(pk, 0), pages - 1)
    rows = list(v.iloc[page * per:(page + 1) * per].itertuples())
    for i, r in enumerate(rows):
        if i % 2 == 0:
            cols = st.columns(2, gap="small")
        with cols[i % 2].container(key=f"row_{r.CaseID}"):
            who = f"Store {r.Store} · " if show_store else ""
            wide = "<span class='rv'>✓ Reviewed</span>" if r.CaseID in REVIEWED else ""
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
    stores = sorted(k for k, r in REGIONS.items() if r == u["region"] and k in DEMO_STORES)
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
    stores = sorted(k for k, r in REGIONS.items() if r == u["region"] and k in DEMO_STORES)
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
    html_(f"<div class='h1'>All stores</div><div class='sub'>{len(DEMO_STORES)} stores in New York and Texas · Jul 20 – Oct 26, 2012</div>")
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
    week_list(v, "n", show_store=True, per=16)


# ------------------------------------------------------------------------------------------------ week page
ORDER = {"store": 0, "region": 1, "chain": 2}
GROUP_NOTE = {"store": "check these in the store", "region": "raise with the regional manager",
              "chain": "no action needed"}


def kpis(c: dict):
    cards = [(usd(c["store_actual"]), "Actual sales", NAVY, ""), (usd(c["store_expected"]), "Expected sales", NAVY, ""),
             (f"−{usd(c['net'])}", "Drop", RED, f"{abs(c['store_pct']):.0f}% below expected"),
             (str(c["n_flagged"]), "Departments flagged", NAVY, "")]
    html_("<div class='kpis'>" + "".join(f"<div class='kpi'><span>{h(l)}</span><b style='color:{col}'>{h(v)}</b>"
                                         f"{'<small>' + h(sub) + '</small>' if sub else ''}</div>"
                                         for v, l, col, sub in cards) + "</div>")


def todo(c: dict):
    n = {k: sum(d["where"] == k for d in c["departments"]) for k in ORDER}
    items = []
    if n["store"]:
        items.append(f"<span style='color:{RED}'><b>{n['store']}</b> to check in the store</span>")
    if n["region"]:
        items.append(f"<span style='color:{GOLD}'><b>{n['region']}</b> to raise with the {h(c['region'])} regional "
                     f"manager</span>")
    if n["chain"]:
        items.append(f"<span style='color:{BLUE}'><b>{n['chain']}</b> no action (down across Walmart)</span>")
    html_(f"<div class='todo'><b style='color:{NAVY}'>To do</b>{'<i>·</i>'.join(items)}</div>")


def dept_detail(c: dict, d: dict):
    where = {"store": "Dropped only at your store", "region": f"Dropped across {c['region']}",
             "chain": "Dropped across Walmart"}[d["where"]]
    lab, fg, bg = BADGE[badge_of(d)]
    html_(f"<div class='dlg-ic'><div class='dc-ic'>{icon(d)}</div><span style='color:{DOT[d['where']]};font-weight:800'>"
          f"{h(where)}</span><em class='bdg' style='background:{bg};color:{fg};margin:0'>{lab}</em>"
          f"<b style='margin-left:auto;color:{RED};font-size:1.1rem'>−{usd(d['short'])}</b></div>"
          f"<div class='finding' style='border-left-color:{DOT[d['where']]}'>{h(d['finding'])}</div>")
    q = d.get("quote")
    if q:
        html_(f"<div class='k' style='margin:16px 0 4px'>Source</div><div class='q'><i>“{h(q['quote'])}”</i><br>"
              f"{h(q['source'])}, {day(q['published'])} · <a href='{h(q['url'])}' target='_blank'>open</a></div>")
    if d.get("note"):
        nq = d["note_quote"]
        html_(f"<div class='k' style='margin:16px 0 4px'>What the reports do say</div><div class='reason'>"
              f"{h(d['note'])} So the drop is not the market.</div><div class='q'><i>“{h(nq['quote'])}”</i><br>"
              f"{h(nq['source'])}, {day(nq['published'])} · <a href='{h(nq['url'])}' target='_blank'>open</a></div>")
    if d["checks"]:
        html_("<div class='k' style='margin:18px 0 6px'>What to check</div>")
        for i, s_ in enumerate(d["checks"]):
            st.checkbox(s_.replace("$", "\\$"), key=f"chk_{c['case_id']}_{d['dept']}_{i}")


def open_dept(c: dict, d: dict):
    st.dialog(d["name"], width="large")(dept_detail)(c, d)


ICON = {1: "cookie", 2: "spa", 3: "edit", 4: "inventory_2", 5: "sports_esports", 6: "photo_camera", 7: "toys",
        8: "pets", 9: "sports_basketball", 10: "directions_car", 11: "hardware", 13: "cleaning_services", 14: "kitchen",
        16: "yard", 17: "chair", 18: "celebration", 20: "bathtub", 22: "bed", 23: "man", 24: "boy", 25: "footprint",
        26: "child_care", 31: "shopping_bag", 32: "diamond", 33: "girl", 34: "woman", 36: "beach_access",
        38: "medication", 40: "pill", 46: "brush", 49: "eyeglasses", 55: "movie", 58: "smartphone", 71: "weekend",
        72: "tv", 74: "shelves", 79: "baby_changing_station", 80: "lunch_dining", 81: "bakery_dining",
        82: "shopping_basket", 87: "cell_tower", 90: "egg", 91: "ac_unit", 92: "local_grocery_store",
        93: "kebab_dining", 94: "nutrition", 95: "local_drink", 96: "liquor", 97: "tapas"}


def icon(d: dict) -> str:
    return f"<span class='mi'>{ICON.get(d['dept'], 'storefront')}</span>"


BADGE = {"found": ("Reason found", "#0B6B3A", "#E6F4EC"), "general": ("General reason", "#7A5200", "#FFF4D1"),
         "none": ("No reason found", GREY, LIGHT)}


def badge_of(d: dict) -> str:
    return "none" if d["agent"] == "none" else "general" if d.get("general") else "found"


def dept_card(c: dict, d: dict):
    lab, fg, bg = BADGE[badge_of(d)]
    with st.container(key=f"rowg_{c['case_id']}_{d['dept']}"):
        html_(f"<div class='dc'><div class='dc-bar' style='background:{DOT[d['where']]}'></div><div class='dc-top'>"
              f"<div class='dc-ic'>{icon(d)}</div><span class='dc-gap'>−{usd(d['short'])}</span></div>"
              f"<div class='dc-name'>{h(d['name'])}</div><em class='bdg' style='background:{bg};color:{fg}'>{lab}</em>"
              f"</div>")
        if st.button("Open", key=f"go_d_{c['case_id']}_{d['dept']}"):
            open_dept(c, d)


def agent_answer(c: dict, q: str) -> str:
    """Pre-filled answers for the demo, built only from this week's findings and report quotes (no live LLM)."""
    ds = sorted(c["departments"], key=lambda d: -d["short"])
    t = q.lower()
    own = [d for d in ds if d["where"] == "store"]
    reg = [d for d in ds if d["where"] == "region"]
    chain = [d for d in ds if d["where"] == "chain"]
    names = lambda xs: ", ".join(d["name"] for d in xs[:5]) + (f" and {len(xs) - 5} more" if len(xs) > 5 else "")
    for d in ds:                                       # a question about one department
        key = d["name"].split(" (")[0].split(" /")[0].lower()
        if key in t or key.split(" ")[0] in t.split():
            out = f"{d['name']}: {d['finding']}"
            if d.get("quote"):
                out += f" Source: “{d['quote']['quote']}” ({d['quote']['source']}, {day(d['quote']['published'])})."
            if d["checks"]:
                out += " What to check: " + " ".join(d["checks"])
            return out
    if any(w in t for w in ("first", "check", "look", "fix", "do ")):
        return (f"Start with the departments that dropped only at your store, biggest first: {names(own)}. No report "
                f"explains them, so the cause is likely inside the store. Each one lists what to check."
                if own else "No department dropped only at your store this week, so there is nothing to fix inside "
                            "the store.") + (f" Raise {names(reg)} with the {c['region']} regional manager." if reg else "")
    if any(w in t for w in ("no reason", "unexplained", "not explain", "without")):
        nr = [d for d in ds if d["agent"] == "none"]
        return (f"{len(nr)} of {len(ds)} departments have no reason in the reports: {names(nr)}." if nr else
                "Every flagged department has a report line behind it this week.")
    if any(w in t for w in ("report", "walmart say", "fed", "said", "source")):
        qs, seen = [], set()
        for d in ds:
            q_ = d.get("quote")
            if q_ and q_["id"] not in seen:
                seen.add(q_["id"])
                qs.append(f"{q_['source']} ({day(q_['published'])}): “{q_['quote']}” (used for {d['name']}"
                          f"{' and others' if sum(1 for x in ds if (x.get('quote') or {}).get('id') == q_['id']) > 1 else ''})")
        return ("The reports the agent used this week: " + " · ".join(qs[:4]) + ".") if qs else \
            "No Walmart or Fed report line fits this week's drops."
    if any(w in t for w in ("region", "new york", "texas", "other stores")):
        return (f"{len(reg)} departments dropped across {c['region']} but not across Walmart: {names(reg)}. "
                f"{len(chain)} dropped at most Walmart stores." if reg else
                f"No department dropped only across {c['region']}. {len(chain)} dropped at most Walmart stores and "
                f"{len(own)} only at your store.")
    if any(w in t for w in ("my store", "just", "only", "whole", "is it", "problem")):
        return (f"Only part of it. Of {len(ds)} flagged departments, {len(own)} dropped only at your store, "
                f"{len(reg)} across {c['region']} and {len(chain)} at most Walmart stores. The ones to look into are "
                f"the {len(own)} that dropped only here" + (f": {names(own)}." if own else "."))
    return ("I can answer from this week's findings. Try asking about a department (e.g. "
            f"“Why did {ds[0]['name']} drop?”), what to check first, which departments have no reason, or what Walmart "
            "and the Fed said.")


def ask_agent(c: dict):
    with st.container(key="ask", border=True):
        html_("<div class='ph'>Ask the AI agent</div>")
        top = next((d for d in sorted(c["departments"], key=lambda d: -d["short"]) if d["where"] == "store"),
                   c["departments"][0])
        ideas = ["Is this just my store?", "What should I check first?", f"Why did {top['name']} drop?",
                 "Which departments have no reason?", "What did Walmart and the Fed say?"]
        pick = st.pills("Suggested", ideas, key=f"ask_p_{c['case_id']}", label_visibility="collapsed")
        with st.form(key=f"ask_f_{c['case_id']}", clear_on_submit=False, border=False):
            a, b = st.columns([5, 1], vertical_alignment="bottom")
            typed = a.text_input("Your question", placeholder="Ask about this week, e.g. why did Dairy drop?",
                                 label_visibility="collapsed")
            sent = b.form_submit_button("Ask", width="stretch")
        q = typed if sent and typed.strip() else pick
        if q:
            html_(f"<div class='answer'><b style='color:{NAVY}'>{h(q)}</b><br>{h(agent_answer(c, q))}</div>")


def departments(c: dict):
    ds = sorted(c["departments"], key=lambda d: (ORDER[d["where"]], -d["short"]))
    opts = {"All": None, "Only your store": "store", f"Across {c['region']}": "region", "Across Walmart": "chain"}
    opts = {k: v for k, v in opts.items() if v is None or any(d["where"] == v for d in ds)}
    w = st.segmented_control("Show", list(opts), default="All", key=f"fw_{c['case_id']}",
                             label_visibility="collapsed") or "All"
    shown = [d for d in ds if opts[w] is None or d["where"] == opts[w]]
    per_row = 4
    for k, title in (("store", "Only your store"), ("region", f"Across {c['region']}"), ("chain", "Across Walmart")):
        g = [d for d in shown if d["where"] == k]
        if not g:
            continue
        html_(f"<div class='gh' style='color:{GROUP[k][1]};margin-top:22px'>{h(title)} · {len(g)}"
              f"<span style='color:{GREY};font-weight:600;text-transform:none;letter-spacing:0'> — "
              f"{h(GROUP_NOTE[k])}</span></div>")
        for i in range(0, len(g), per_row):
            cols = st.columns(per_row, gap="small")
            for col, d in zip(cols, g[i:i + per_row]):
                with col:
                    dept_card(c, d)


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


def how_it_works(c: dict):
    dist = f"the {c['district']} Fed" if c["district"] else "the Fed"
    with st.expander("How the AI agent works"):
        html_(f"<div class='how'><p><b>Where it dropped.</b> For each flagged department the agent looks at the same "
              f"department at the other {c['chain_stores']} Walmart stores and the other {c['region']} stores that week, "
              f"using the ML model's expected sales. If more than half of all stores were also down, it is "
              f"<b>across Walmart</b>. If more than half of the {c['region']} stores were down but not most stores overall, "
              f"it is <b>across {h(c['region'])}</b>. Otherwise it dropped <b>only at your store</b>.</p>"
              f"<p><b>Why it dropped.</b> The agent searches Walmart's {c['quarter']} earnings release and call, and "
              f"{dist}'s Beige Book from that time. A reason counts only if a report line fits the drop: a Walmart or "
              f"national line for a Walmart-wide drop, {dist}'s line for a regional drop. A drop only at your store "
              f"has no market reason, so it says <b>No reason found</b> and lists what to check.</p>"
              f"<p><b>For this demo</b> the answers were written ahead of time from these reports. Every quote is word "
              f"for word and links to its source. The flags and expected sales come from the ML team.</p></div>")


def review_button(u: dict, c: dict):
    k = c["case_id"]
    if k in REVIEWED:
        who, when = REVIEWED[k]
        html_(f"<div class='rvd'>✓ Reviewed by {h(who)}<br><span class='muted'>{h(when)}</span></div>")
        if st.button("Undo", key="unreview", width="stretch"):
            REVIEWED.pop(k)
            st.rerun()
    elif st.button("Mark week as reviewed", key="review", type="primary", width="stretch"):
        REVIEWED[k] = (u["name"], pd.Timestamp.now().strftime("%b %-d, %-I:%M %p"))
        st.rerun()


def week_page(u: dict, case_id: str):
    c = C[case_id]
    if st.button("← All weeks", key="back"):
        nav()
    a, b = st.columns([3, 1.1], vertical_alignment="bottom")
    html_(f"<div class='muted' style='margin-top:6px'>Store {c['store']} · {h(c['region'])} · flagged by the ML model"
          f"</div><div class='h1'>Week ending {day(c['date'])}</div>", a)
    with b:
        review_button(u, c)
    html_("<div style='height:18px'></div>")
    kpis(c)
    todo(c)
    html_("<div class='h2'>What the AI agent found</div><div class='muted' style='margin:-6px 0 12px'>For each "
          "department: did other stores drop too, and do Walmart's or the Fed's reports explain it? Click a department for the details.</div>")
    how_it_works(c)
    departments(c)
    html_("<div style='height:22px'></div>")
    ask_agent(c)
    if u["scope"] == "all":
        html_("<div style='height:20px'></div>")
        analyst(c)


# ------------------------------------------------------------------------------------------------ route
app_bar(user)
if not user:
    sign_in()
    footer(team=True)
elif cid and cid in C and cid in set(visible(user).CaseID):
    week_page(user, cid)
else:
    {"store": home_store, "region": home_region, "all": home_national}[user["scope"]](user)
