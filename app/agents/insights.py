"""Evidence engine for the store app (rebuilt 2026-11-29): one ready answer for every flagged store-week (all 127).

The ML model decides WHAT is an exception (the flag, the departments, the priority). This file answers the store
user's questions about each flag, using only the ML model's own expected sales for every store and the approved reports:

  1. Where is the drop?   the same department at every Walmart store, at the stores in the same region, at this store
                          -> each flagged department is "Walmart-wide", "Region-wide" or "Only this store"
                             (most other stores below expected = shared; same rule the app used before)
  2. Is the whole store down?   how many of the store's departments came in below expected, vs a typical store that week
  3. Why?                 possible factors from Walmart's own reports and the Fed Beige Book for that period / district
                          (QUOTES below: short verbatim lines from the files in ../sources), plus calendar and fuel facts
  4. What next?           who should act (no one / the region / the store) and what to check, by department

    python3 -m agents.insights          -> data/insights_v4.json  (the dashboard reads this file; no LLM, no API key)

The saved LLM answers (data/agent_outputs_v3_v4.json, 20 weeks) are kept for the analyst view; this file is the demo's
pre-loaded answer set, written from the same numbers so every one of the 127 weeks has a full, consistent answer.
"""
from __future__ import annotations

import json
import os
from functools import lru_cache

os.environ.setdefault("AGENT_CASE_SET", "v4")

import pandas as pd  # noqa: E402

from . import support  # noqa: E402
from .cases_v3 import DATA, lookups  # noqa: E402
from . import pipeline_v3 as P  # noqa: E402

OUT = DATA / "insights_v4.json"

# ------------------------------------------------------------------------------------------------ report library
# Short verbatim lines from the approved sources (sources/MANIFEST.csv). stance: "explains" = the report describes a
# softer market for this category / period; "contrast" = the report says the category did well, so a drop that shows up
# only at this store is less likely to be the market.
SRC = {
    "q2call": ("Walmart Q2 FY13 earnings call", "2012-08-16",
               "https://stock.walmart.com/_assets/_8c8425b76a1d46bbbbc16466da2a6b9c/walmart/db/938/9438/"
               "transcript_management_call/Q2+2013+Earnings+Call.pdf"),
    "q2rel": ("Walmart Q2 FY13 earnings release", "2012-08-16",
              "https://www.sec.gov/Archives/edgar/data/104169/000119312512358182/d397942dex991.htm"),
    "q3call": ("Walmart Q3 FY13 earnings call", "2012-11-15",
               "https://stock.walmart.com/_assets/_8c8425b76a1d46bbbbc16466da2a6b9c/walmart/db/938/9439/"
               "transcript_management_call/Q3+2013+Earnings+Call.pdf"),
    "q3rel": ("Walmart Q3 FY13 earnings release", "2012-11-15",
              "https://www.sec.gov/Archives/edgar/data/104169/000119312512471604/d440140dex991.htm"),
    "bb0718": ("Fed Beige Book", "2012-07-18", "https://www.federalreserve.gov/monetarypolicy/beigebook/beigebook201207.htm"),
    "bb0829": ("Fed Beige Book", "2012-08-29", "https://www.federalreserve.gov/monetarypolicy/beigebook/beigebook201208.htm"),
    "bb1010": ("Fed Beige Book", "2012-10-10", "https://www.federalreserve.gov/monetarypolicy/beigebook/beigebook201210.htm"),
    "bb1128": ("Fed Beige Book", "2012-11-28", "https://www.federalreserve.gov/monetarypolicy/beigebook/beigebook201211.htm"),
}
# quarter: Q2 = weeks up to Jul 27, 2012 (Walmart's Q2 ended Jul 31); Q3 = Aug 3 - Oct 26.  bb = the Beige Book whose
# reporting period covers the week.  district: None = national.
QUOTES = [
    # back-to-school
    dict(id="bts_early", src="q3call", q="Q3", after="2012-08-31", topics={"bts"}, stance="explains",
         text="Back to school activities drove sales early in the quarter",
         why="Walmart said back-to-school buying came early in the quarter, so by this week the seasonal lift was fading."),
    dict(id="bts_kc", src="bb0829", bb="bb0829", district="Kansas City", topics={"bts", "home"}, stance="contrast",
         text="Home furnishings, clothing and back-to-school items sold well",
         why="Kansas City Fed retailers said these items sold well in July and early August."),
    dict(id="hardlines_good", src="q3call", q="Q3", topics={"stationery", "sporting"}, stance="contrast",
         text="We continue to see steady good performance in stationery, crafts, and sporting goods.",
         why="Walmart said this category did well across the U.S. in the quarter."),
    # electronics / entertainment
    dict(id="ent_deflation", src="q3call", q="Q3", topics={"entertainment"}, stance="explains",
         text="The continued strong industry deflation led to a low single-digit negative comp for entertainment.",
         why="Walmart said falling prices kept entertainment sales down across the U.S."),
    dict(id="tv_prices", src="q3call", q="Q3", topics={"electronics"}, stance="explains",
         text="Average selling prices continue to decrease for TVs",
         why="Lower TV prices mean fewer dollars per unit sold, even when units hold up."),
    dict(id="media_pressure", src="q3call", q="Q3", topics={"media"}, stance="explains",
         text="Video games, music and movies continue to experience pressure in the current environment.",
         why="Walmart said games, music and movies were under pressure across the U.S."),
    dict(id="wireless_up", src="q3call", q="Q3", topics={"wireless"}, stance="contrast",
         text="Wireless, up double-digit comps, performed well",
         why="Walmart said wireless grew strongly in the quarter (new Galaxy and iPhone launches)."),
    dict(id="boston_durables", src="bb0829", bb="bb0829", district="Boston",
         topics={"electronics", "home", "entertainment"}, stance="explains",
         text="spending on durable items such as furniture and electronics continues to be lower than earlier in the year",
         why="Boston Fed retailers in New England reported weaker furniture and electronics spending."),
    dict(id="boston_oct", src="bb1010", bb="bb1010", district="Boston", topics={"apparel", "home"}, stance="contrast",
         text="Furniture sales have picked up after declining during the summer, while spending on apparel and household "
              "items remains strong.",
         why="Boston Fed retailers said apparel and household spending stayed strong in September."),
    # toys / layaway
    dict(id="layaway_toys", src="q3call", q="Q3", after="2012-09-14", topics={"toys"}, stance="contrast",
         text="Layaway drove a great deal of interest in toys",
         why="Walmart's mid-September layaway launch lifted toys across the U.S."),
    # grocery and consumables
    dict(id="grocery_inflation", src="q3call", q="Q3", topics={"grocery", "consumables"}, stance="explains",
         text="Overall grocery inflation continued to moderate and was approximately 50 basis points, versus "
              "approximately 400 basis points last year.",
         why="Prices on food and consumables rose much less than a year before, so dollar sales grew more slowly than "
             "expected."),
    dict(id="july4_food", src="q2call", q="Q2", topics={"grocery"}, stance="explains",
         text="we saw very strong food sales around the Fourth of July holiday",
         why="Food sales peaked around July 4, so the weeks after it can look soft against expected sales."),
    dict(id="meat_good", src="q2call", q="Q2", topics={"meat"}, stance="contrast",
         text="the entire meat department, which outperformed the overall food business",
         why="Walmart said its meat department did better than food overall."),
    dict(id="meat_good3", src="q3call", q="Q3", topics={"meat"}, stance="contrast",
         text="strategic initiatives like our USDA steak program continue to produce encouraging results",
         why="Walmart said its meat program kept doing well in the quarter."),
    dict(id="sf_grocery", src="bb1010", bb="bb1010", district="San Francisco", topics={"grocery", "consumables"},
         stance="explains",
         text="At grocery stores, consumer spending was soft as shoppers continued to shift their purchasing decisions in "
              "favor of cheaper products.",
         why="San Francisco Fed grocers said shoppers were trading down to cheaper products."),
    # health and wellness
    dict(id="generics_q2", src="q2call", q="Q2", topics={"pharmacy"}, stance="explains",
         text="our prescription business experienced an increase in brand-to-generic conversion, as drugs such as Plavix "
              "and Lipitor were affected by new generic offerings",
         why="Big drugs switched to cheaper generics, so pharmacy dollars fall even when prescriptions don't."),
    dict(id="generics_q3", src="q3call", q="Q3", topics={"pharmacy"}, stance="explains",
         text="brand to generic conversions continued to pressure top-line sales",
         why="Generic switches kept lowering pharmacy dollar sales across the U.S."),
    dict(id="otc_strong", src="q3call", q="Q3", topics={"otc"}, stance="contrast",
         text="Over the counter remained very strong",
         why="Walmart said over-the-counter health sales were strong across the U.S."),
    dict(id="otc_strong2", src="q2call", q="Q2", topics={"otc"}, stance="contrast",
         text="In OTC, our broadened assortment, particularly our focus on opening price point, resonated well with "
              "customers and drove growth through the quarter.",
         why="Walmart said over-the-counter health sales grew in the quarter."),
    # apparel
    dict(id="dallas_apparel", src="bb0829", bb="bb0829", district="Dallas", topics={"apparel", "cosmetics"},
         stance="contrast",
         text="Particular strength was seen in sales of accessories, cosmetics and women's and children's apparel.",
         why="Dallas Fed retailers in Texas reported strong sales in these categories."),
    dict(id="boston_apparel", src="bb0829", bb="bb0829", district="Boston", topics={"apparel"}, stance="contrast",
         text="Demand remains strong for adult clothing",
         why="Boston Fed retailers in New England said adult clothing was selling well."),
    # home
    dict(id="ny_home", src="bb0718", bb="bb0718", district="New York", topics={"home"}, stance="explains",
         text="One major retail chain indicates that sales were down noticeably from a year earlier, with home goods sales "
              "especially weak.",
         why="New York Fed retailers said home goods were especially weak in early summer."),
    # seasonal / weather
    dict(id="ny_mild", src="bb1010", bb="bb1010", district="New York", topics={"seasonal", "all"}, stance="explains",
         text="Some of the weakness is attributed to unseasonably mild weather, which dampened sales of seasonal "
              "merchandise.",
         why="New York Fed retailers said mild weather hurt sales of seasonal items."),
    # whole market, by district and period
    dict(id="ny_sluggish", src="bb1010", bb="bb1010", district="New York", topics={"all"}, stance="explains",
         text="A major retail chain reports that sales in the region were sluggish in August and especially in September",
         why="New York Fed: retail sales in the region slowed in August and especially September."),
    dict(id="ny_firm", src="bb0829", bb="bb0829", district="New York", topics={"all"}, stance="contrast",
         text="Two major retail chains report that sales in the region were on plan in July and ahead of plan in early "
              "August.",
         why="New York Fed: retail sales in the region were on or ahead of plan in July and early August."),
    dict(id="ny_oct", src="bb1128", bb="bb1128", district="New York", topics={"all"}, stance="contrast",
         text="Retail sales are reported to have been ahead of plan in October",
         why="New York Fed: retail sales in the region were ahead of plan in October."),
    dict(id="kc_slow", src="bb1010", bb="bb1010", district="Kansas City", topics={"all", "automotive"}, stance="explains",
         text="Several contacts cited political uncertainty and rising gasoline prices as key reasons for the slowdown.",
         why="Kansas City Fed: retailers saw a slowdown, blamed on uncertainty and rising gas prices."),
    dict(id="kc_july", src="bb0829", bb="bb0829", district="Kansas City", topics={"all"}, stance="contrast",
         text="Consumer spending continued to increase in July and early August",
         why="Kansas City Fed: consumer spending was still rising in July and early August."),
    dict(id="dallas_aug", src="bb0829", bb="bb0829", district="Dallas", topics={"all"}, stance="contrast",
         text="Retail sales grew slightly over the reporting period and were up from a year ago.",
         why="Dallas Fed: Texas retail sales grew slightly in July and early August."),
    dict(id="boston_mixed", src="bb0829", bb="bb0829", district="Boston", topics={"all"}, stance="explains",
         text="Some companies cite disappointing sales during the last six weeks",
         why="Boston Fed: some New England retailers had disappointing sales in July and August."),
    dict(id="sf_aug", src="bb0829", bb="bb0829", district="San Francisco", topics={"all"}, stance="contrast",
         text="Sales of retail items rose a bit further on net",
         why="San Francisco Fed: West Coast retail sales kept rising a little in July and August."),
    dict(id="sf_oct", src="bb1010", bb="bb1010", district="San Francisco", topics={"all"}, stance="contrast",
         text="Retail sales rose further overall.",
         why="San Francisco Fed: West Coast retail sales kept rising in September."),
    dict(id="nat_oct", src="bb1010", bb="bb1010", topics={"all", "automotive"}, stance="explains",
         text="A number of reports noted various factors affecting sales, such as rising gasoline prices, political "
              "uncertainty, concerns about the \"fiscal cliff\" and weather.",
         why="Across the U.S., the Fed heard that gas prices, uncertainty and weather were holding back sales."),
    dict(id="nat_aug", src="bb0829", bb="bb0829", topics={"all"}, stance="contrast",
         text="Most Districts reported that retail spending in July and early August was up compared with the previous "
              "Beige Book.",
         why="Across the U.S., retail spending was rising in July and early August."),
    # added 2026-11-29 from the full reports already in ../sources (call transcripts, Beige Book district sections)
    dict(id="fuel_trips", src="q3call", q="Q3", topics={"general"}, stance="explains",
         text="With average fuel prices up approximately 6 percent versus this time last year, some customers are "
              "consolidating their shopping trips.",
         why="Walmart said higher gas prices made some customers combine shopping trips, so stores saw fewer visits."),
    dict(id="paycheck", src="q2call", topics={"general"}, stance="explains",
         text="the paycheck cycle remains pronounced",
         why="Walmart said customers' spending still rose and fell with their paydays, so weeks between paychecks run "
             "softer."),
    dict(id="food_elec_defl", src="q3call", q="Q3", topics={"grocery", "electronics"}, stance="explains",
         text="the continued downward inflationary trends in some food and electronics categories",
         why="Walmart said prices kept falling in some food and electronics categories, so the same sales bring in "
             "fewer dollars."),
    dict(id="q2_elec", src="q2call", q="Q2", topics={"electronics", "entertainment"}, stance="explains",
         text="Within entertainment, deflation continues to impact sales growth in electronics.",
         why="Walmart said falling electronics prices held back entertainment sales."),
    dict(id="warm_oct", src="q3call", q="Q3", after="2012-10-05", topics={"apparel", "seasonal"}, stance="explains",
         text="despite the impact of a warm October across much of the country",
         why="Walmart said a warm October across much of the country hurt clothing and seasonal sales."),
    dict(id="halloween", src="q3call", q="Q3", after="2012-10-05", topics={"candy", "seasonal"}, stance="explains",
         text="a slightly larger portion of Halloween sales versus last year will fall into the fourth quarter comp "
              "period, given how the 4-5-4 calendar falls this year.",
         why="Walmart said more Halloween buying fell later this year (after Oct 26), so October weeks ran lighter."),
    dict(id="q2_bts_app", src="q2call", q="Q2", topics={"bts"}, stance="contrast",
         text="Season to date, key back-to-school apparel categories are up 7.0 percent.",
         why="Walmart said back-to-school clothing was up 7% across the U.S. so far."),
    dict(id="q2_hardlines", src="q2call", q="Q2", topics={"stationery", "sporting", "automotive", "hardware"},
         stance="contrast",
         text="Stationery and crafts improved significantly this quarter, while sporting goods, automotive, and hardware "
              "also performed well.",
         why="Walmart said this category did well across the U.S. in the quarter."),
    dict(id="q2_consum", src="q2call", q="Q2", topics={"consumables"}, stance="contrast",
         text="In consumables, sales remained strong as our continued focus on price and assortment drove positive "
              "traffic.",
         why="Walmart said household essentials sold well across the U.S."),
    dict(id="q3_consum", src="q3call", q="Q3", topics={"consumables"}, stance="contrast",
         text="driving all departments to positive comps for the quarter",
         why="Walmart said every household-essentials department grew across the U.S. in the quarter."),
    dict(id="dallas_soft", src="bb1010", bb="bb1010", district="Dallas", topics={"all"}, stance="explains",
         text="Retail sales growth softened over the reporting period, and sales are up slightly year-over-year.",
         why="Dallas Fed said retail sales growth in Texas softened in late August and September."),
    dict(id="dallas_mixed", src="bb1128", bb="bb1128", district="Dallas", topics={"all"}, stance="explains",
         text="Retailers said demand was mixed over the past six weeks.",
         why="Dallas Fed said Texas retailers saw mixed demand in October."),
    dict(id="ny_promo", src="bb1010", bb="bb1010", district="New York", topics={"all"}, stance="explains",
         text="The pricing environment is described as quite promotional",
         why="New York Fed said retailers in the region were cutting prices a lot, which lowers dollar sales."),
    # Walmart overall
    dict(id="wmt_q3comp", src="q3rel", q="Q3", topics={"store"}, stance="contrast",
         text="Walmart U.S. comparable (\"comp\") store sales increased 1.5 percent in the 13-week period ended Oct. 26, 2012.",
         why="Walmart U.S. as a whole grew in the quarter, so a store that falls on its own stands out."),
    dict(id="wmt_q2july", src="q2rel", q="Q2", topics={"store"}, stance="contrast",
         text="Our comp sales momentum continued through the second quarter, with July being one of our strongest months.",
         why="Walmart U.S. as a whole had a strong July, so a store that falls on its own stands out."),
    dict(id="wmt_q3traffic", src="q3rel", q="Q3", topics={"store"}, stance="contrast",
         text="Traffic was positive by 0.1 percent.",
         why="Customer counts across Walmart U.S. held steady in the quarter."),
]

TOPICS = {  # department -> report topics
    3: {"bts", "stationery"}, 24: {"bts", "apparel"}, 33: {"bts", "apparel"}, 25: {"bts", "apparel"},
    16: {"seasonal"}, 18: {"seasonal"}, 36: {"seasonal", "apparel"},
    72: {"electronics", "entertainment"}, 5: {"media", "entertainment"}, 55: {"media", "entertainment"},
    6: {"electronics", "entertainment"}, 87: {"wireless"}, 58: {"wireless"}, 7: {"toys"},
    38: {"pharmacy"}, 40: {"otc"}, 49: set(),
    90: {"grocery"}, 91: {"grocery"}, 92: {"grocery"}, 93: {"grocery", "meat"}, 94: {"grocery"}, 95: {"grocery"},
    96: {"grocery"}, 97: {"grocery"}, 98: {"grocery"}, 80: {"grocery"}, 81: {"grocery"}, 82: {"grocery"},
    83: {"grocery"}, 1: {"grocery", "candy"}, 2: {"consumables"}, 4: {"consumables"}, 13: {"consumables"}, 79: {"consumables"},
    8: {"consumables"}, 46: {"consumables", "cosmetics"},
    23: {"apparel"}, 34: {"apparel"}, 26: {"apparel"}, 29: {"apparel"}, 31: {"apparel"}, 32: {"apparel"},
    41: {"apparel"},
    14: {"home"}, 74: {"home"}, 22: {"home"}, 17: {"home"}, 71: {"home"}, 20: {"home"},
    9: {"sporting"}, 48: {"sporting"}, 11: {"hardware"}, 10: {"automotive"}, 42: {"automotive"}, 65: {"automotive"},
}

# Fed district for the store's region (publicly inferred; unresolved regions use the national Beige Book only)
DISTRICT = {"New York State": "New York", "New England (PADD 1A)": "Boston", "Texas": "Dallas", "Houston, TX": "Dallas",
            "Colorado": "Kansas City", "West Coast (PADD 5)": "San Francisco"}
REGION_NAME = {"New York State": "New York State", "New England (PADD 1A)": "New England",
               "Central Atlantic (PADD 1B)": "Central Atlantic", "West Coast (PADD 5)": "West Coast",
               "Rocky Mountain (PADD 4)": "Rocky Mountain", "Gulf Coast (PADD 3)": "Gulf Coast", "Texas": "Texas",
               "Colorado": "Colorado", "Houston, TX": "Houston"}


def beige_for(date: str) -> str:
    """The Beige Book whose reporting period covers the week (each one covers roughly the six weeks before it)."""
    return "bb0829" if date <= "2012-08-17" else "bb1010" if date <= "2012-09-28" else "bb1128"


def quarter_for(date: str) -> str:
    return "Q2" if date <= "2012-07-27" else "Q3"


def quotes_for(topics: set, date: str, district: str | None) -> list[dict]:
    bb, q = beige_for(date), quarter_for(date)
    out = []
    for x in QUOTES:
        if not (x["topics"] & topics):
            continue
        if "q" in x and x["q"] != q:
            continue
        if "bb" in x and x["bb"] != bb:
            continue
        if x.get("district") and x["district"] != district:
            continue
        if x.get("after") and date < x["after"]:
            continue
        name, pub, url = SRC[x["src"]]
        where = f"{x['district']} Fed district" if x.get("district") else (
            "Federal Reserve, all districts" if x["src"].startswith("bb") else "Walmart U.S.")
        out.append(dict(id=x["id"], source=name, published=pub, url=url, quote=x["text"], why=x["why"],
                        stance=x["stance"], scope=where, after_week=pub > date))
    return out


# ------------------------------------------------------------------------------------------------ checks
CHECKS = {
    "bts": ["Check the back-to-school area: was it reset to the next season on time, and are the top items still in stock?"],
    "seasonal": ["Check the seasonal space: clearance prices set, end-of-season items marked down and the next season set up."],
    "electronics": ["Check that the top TVs, video games and accessories were in stock and on display, with working demo units.",
                    "Check shelf prices against the weekly ad and nearby competitors."],
    "media": ["Check new-release games and movies were in stock on release day and displayed up front."],
    "wireless": ["Check phone and plan stock, and that the connection center was staffed during busy hours."],
    "toys": ["Check toy aisles and layaway signage; are the popular toys in stock?"],
    "pharmacy": ["Compare prescription counts with last month: generic switches lower dollars even when scripts hold.",
                 "Check pharmacist hours and wait times this week."],
    "otc": ["Check the top over-the-counter items (cold, allergy, pain) for empty shelves."],
    "grocery": ["Check the deliveries for this department: were any trucks short or late this week?",
                "Walk the aisle for empty shelves and missing price labels."],
    "consumables": ["Check the top household and paper items for empty shelves and missing price labels.",
                    "Check that rollback / feature items were set and signed."],
    "apparel": ["Check the floor set: is the new season out, are sizes in stock and the fitting room open?"],
    "home": ["Check the home aisles: features set, prices labelled, top items in stock."],
    "sporting": ["Check sporting goods stock (hunting, fitness, team sports) and the counter's staffing."],
    "automotive": ["Check the auto care center hours and staffing, and the top motor oil and battery items."],
    "meat": ["Check meat freshness, case conditions and the delivery schedule this week."],
}
DSD = 95


def dept_checks(dept: int, where: str, region: str) -> list[str]:
    if where == "chain":
        return []
    if where == "region":
        return [f"Ask the {region} regional manager whether the other stores saw the same drop and whether a regional "
                f"cause (weather, a regional promotion, a delivery problem) is known."]
    t = TOPICS.get(dept, set())
    out = []
    if dept == DSD:
        out.append("Check direct-to-store vendor visits: these shelves are stocked by the vendors themselves.")
    for k in ("meat", "bts", "seasonal", "electronics", "media", "wireless", "toys", "pharmacy", "otc", "grocery",
              "consumables", "apparel", "home", "sporting", "automotive"):
        if k in t:
            out += CHECKS[k]
            break
    if not out:
        out.append("Walk the department: empty shelves, missing price labels, features not set.")
    out.append("Check for a nearby competitor's promotion or new store this week.")
    return out[:3]


# ------------------------------------------------------------------------------------------------ numbers
@lru_cache(maxsize=1)
def region_of() -> dict:
    return lookups()[1].Region.to_dict()


@lru_cache(maxsize=1)
def store_week_table() -> pd.DataFrame:
    """Every store x week: actual vs expected (all departments), and how many departments came in below expected."""
    m = support.ml()
    g = m.groupby(["Store", "Date"]).agg(Actual=("Actual", "sum"), Expected=("Expected", "sum"), Depts=("Dept", "size"),
                                         Below=("Pct", lambda p: int((p < 0).sum())))
    g["Pct"] = (g.Actual / g.Expected - 1) * 100
    g["BelowShare"] = g.Below / g.Depts
    g = g.reset_index()
    g["Region"] = g.Store.map(region_of())
    return g


def where_of(s: dict) -> str:
    """Most other stores below expected (and most same-region stores, if any) -> Walmart-wide; else most same-region
    stores -> region-wide; else only this store. Same rule as the 2026-11-29 app; it describes the flag, never judges it."""
    chain = s["stores"] > 0 and s["below"] > s["stores"] / 2
    region = s["region_stores"] > 0 and s["region_below"] > s["region_stores"] / 2
    return "chain" if chain and (region or s["region_stores"] == 0) else "region" if region and not chain else "store"


def region_dept_pct(dept: int, date: str, store: int) -> float | None:
    g = support.dept_everywhere(dept, date, store)
    r = g[(~g.This) & (g.Region == region_of().get(store))]
    return float((r.Actual.sum() / r.Expected.sum() - 1) * 100) if len(r) and r.Expected.sum() else None


def usd(x: float) -> str:
    x = float(x)
    return f"${x / 1e6:,.2f}M" if abs(x) >= 1e6 else f"${x / 1000:,.1f}K" if abs(x) >= 1000 else f"${x:,.0f}"


def pct(x: float) -> str:
    return f"{x:+.1f}%"


# ------------------------------------------------------------------------------------------------ one case
def build_case(r, depts: pd.DataFrame) -> dict:
    store, date = int(r.Store), str(r.Date)
    region_full = region_of().get(store)
    region = REGION_NAME.get(region_full, region_full)
    district = DISTRICT.get(region_full)
    sw = store_week_table()
    wk = sw[sw.Date == date]
    me = wk[wk.Store == store].iloc[0]
    others = wk[wk.Store != store]
    reg = others[others.Region == region_full]
    chain_pct = float((wk.Actual.sum() / wk.Expected.sum() - 1) * 100)
    region_pct = float((reg.Actual.sum() / reg.Expected.sum() - 1) * 100) if len(reg) else None
    typical_share = float(wk.BelowShare.median())
    high_share = float(wk.BelowShare.quantile(0.75))       # more departments down than 3 in 4 stores that week
    week_rank = int((sw.groupby("Date").apply(lambda g: g.Actual.sum() / g.Expected.sum() - 1) * 100 < chain_pct).sum()) + 1

    rows = []
    for d in depts.itertuples():
        dept = int(d.Dept)
        s = support.dept_summary(dept, date, store)
        w = where_of(s)
        t = TOPICS.get(dept, set())
        qs = quotes_for(t, date, district) if t else []
        if w != "store":                        # a report saying the category did well only matters for a local drop
            qs = [q for q in qs if q["stance"] == "explains"]
        rp = region_dept_pct(dept, date, store)
        rows.append(dict(
            dept=dept, name=P_name(d.DeptName), unit=d.Unit, actual=float(d.Actual), expected=float(d.Expected),
            short=float(d.Shortfall), pct=-float(d.ShortfallPct), where=w,
            chain_pct=float(s["all_pct"]), chain_below=int(s["below"]), chain_stores=int(s["stores"]),
            region_pct=rp, region_below=int(s["region_below"]), region_stores=int(s["region_stores"]),
            region_list=s["region_list"], rank_low=int(s["rank_low"]), of=int(s["stores"]) + 1,
            quotes=qs, checks=dept_checks(dept, w, region)))
        rows[-1]["why"] = dept_why(rows[-1], store, region, date, r)

    total = sum(x["short"] for x in rows)
    share = {k: sum(x["short"] for x in rows if x["where"] == k) / total for k in ("chain", "region", "store")}
    count = {k: sum(1 for x in rows if x["where"] == k) for k in ("chain", "region", "store")}
    # the store's gap vs expected, split into the part all of Walmart had, the extra part the region had, and the extra
    # part only this store had (Store 27: -13.7% = Walmart -5.3% + New York -1.7% + this store -6.7%)
    base = region_pct if region_pct is not None else chain_pct
    parts = {"chain": max(0.0, -chain_pct),
             "region": max(0.0, chain_pct - region_pct) if region_pct is not None else 0.0,
             "store": max(0.0, base - me.Pct)}
    if me.Pct < 0 and sum(parts.values()) > 0:
        tot = sum(parts.values())
        level = {k: v / tot for k, v in parts.items()}
    else:                                       # the store as a whole was not below expected: use the departments
        level = dict(share)
    top = max(level, key=level.get)
    whole_store = bool(top == "store" and me.BelowShare > high_share)
    store_wide = bool(me.BelowShare > high_share and me.Pct < chain_pct)   # most of the store down, more than most stores

    o = support.outside(store, date)
    outside = []
    if isinstance(r.HolidayWeek, str):
        outside.append(dict(k="Calendar", t=f"{r.HolidayWeek} week: the holiday Monday falls in this week, which can "
                                             f"move shopping into the week before."))
    fp = o.get("Fuel_Price")
    if fp and fp["current"] - fp["prior_4_week_median"] >= 0.05:
        outside.append(dict(k="Fuel", t=f"Local gas price ${fp['current']:.2f}/gal, up from ${fp['prior_4_week_median']:.2f} "
                                         f"over the four weeks before (EIA regional price): less money left for other "
                                         f"shopping."))
    tp = o.get("Temperature")
    if tp and abs(tp["current"] - tp["prior_4_week_median"]) >= 6:
        direction = "cooler" if tp["current"] < tp["prior_4_week_median"] else "warmer"
        outside.append(dict(k="Weather", t=f"{tp['current']:.0f}°F, {direction} than the {tp['prior_4_week_median']:.0f}°F "
                                            f"of the four weeks before."))

    store_quotes = quotes_for({"all"}, date, district) + quotes_for({"store"}, date, district)
    # the store's own departments (all of them, for the breadth chart)
    allm = support.ml()
    mine = allm[(allm.Store == store) & (allm.Date == date)][["Dept", "Actual", "Expected", "Pct", "Flag"]]
    names = dept_names()
    store_depts = [dict(dept=int(x.Dept), name=names.get(int(x.Dept), f"Department {int(x.Dept)}"),
                        pct=float(max(-100, min(100, x.Pct))), short=float(x.Expected - x.Actual), flagged=bool(x.Flag))
                   for x in mine.itertuples() if x.Expected > 500]

    case = dict(
        case_id=r.CaseID, rank=int(r.Rank), store=store, date=date, region=region, region_full=region_full,
        district=district, quarter=r.FiscalPeriod, holiday=r.HolidayWeek if isinstance(r.HolidayWeek, str) else None,
        store_actual=float(r.StoreActual), store_expected=float(r.StoreExpected),
        net=float(r.StoreExpected - r.StoreActual), store_pct=float(me.Pct),
        flagged_short=total, n_flagged=len(rows),
        chain_pct=chain_pct, chain_below=int((others.Actual < others.Expected).sum()), chain_stores=len(others),
        week_rank=week_rank,
        region_pct=region_pct, region_below=int((reg.Actual < reg.Expected).sum()), region_stores=len(reg),
        region_peers=sorted(int(s) for s in reg.Store),
        depts_below=int(me.Below), depts_total=int(me.Depts), typical_share=typical_share,
        store_wide=store_wide, share=share, count=count, parts=parts, level=level, top=top, whole_store=whole_store,
        departments=sorted(rows, key=lambda x: -x["short"]), outside=outside, store_quotes=store_quotes,
        store_depts=store_depts,
    )
    case.update(verdict(case))
    case.update(story(case))
    return case


@lru_cache(maxsize=1)
def dept_names() -> dict:
    m = pd.read_csv(DATA / "dept_mapping.csv")
    return {int(d): P_name(n) for d, n in zip(m.Dept, m["Inferred Name"])}


def P_name(n: str) -> str:
    return {"DSD Grocery, Snacks & Beverages": "Snacks & Beverages (vendor-stocked)"}.get(str(n), str(n))


def dept_why(x: dict, store: int, region: str, date: str, r) -> str:
    """One plain sentence on where the drop shows up, from the numbers."""
    me = f"{abs(x['pct']):.0f}%"
    if x["where"] == "chain":
        s = (f"Down {me} here, and {x['chain_below']} of {x['chain_stores']} other Walmart stores were also below "
             f"expected in {x['name']} (all stores together {p1(x['chain_pct'])}).")
        if x["rank_low"] <= 3 and x["of"] >= 20:
            s += f" Store {store} was still among the weakest ({rank_text(x['rank_low'], x['of'])})."
        return s
    if x["where"] == "region":
        rp = f" ({p1(x['region_pct'])} together)" if x["region_pct"] is not None else ""
        return (f"Down {me} here; {x['region_below']} of {x['region_stores']} other {region} stores fell too{rp}, "
                f"but most Walmart stores did not (all stores {p1(x['chain_pct'])}).")
    rp = (f", and the other {region} stores {p1(x['region_pct'])}" if x["region_pct"] is not None else "")
    return (f"Down {me} here, while Walmart overall was {p1(x['chain_pct'])} in {x['name']}{rp}. "
            f"Store {store} was the {rank_text(x['rank_low'], x['of'])}.")


def p1(x: float) -> str:
    return f"{x:+.1f}%" if abs(x) < 10 else f"{x:+.0f}%"


def rank_text(n: int, of: int) -> str:
    return f"lowest of {of} stores" if n == 1 else f"{ordinal(n)}lowest of {of} stores"


def ordinal(n: int) -> str:
    if n == 1:
        return ""
    suf = "th" if 10 <= n % 100 <= 20 else {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")
    return f"{n}{suf} "


def verdict(c: dict) -> dict:
    """The headline answer: where most of the gap sits, who should act, and the short story."""
    n, region, store = c["count"], c["region"], c["store"]
    chain_d = [d["name"] for d in c["departments"] if d["where"] == "chain"]
    reg_d = [d["name"] for d in c["departments"] if d["where"] == "region"]
    own_d = [d["name"] for d in c["departments"] if d["where"] == "store"]
    reg_txt = (f"the other {region} stores {c['region_pct']:+.1f}%" if c["region_pct"] is not None
               else f"no other {region} store to compare")
    nums = f"Store {store} {c['store_pct']:+.1f}% vs expected; Walmart overall {c['chain_pct']:+.1f}%; {reg_txt}."
    cmp_ = f"Store {store} {c['store_pct']:+.1f}% vs Walmart {c['chain_pct']:+.1f}%" + (
        f" and the other {region} stores {c['region_pct']:+.1f}%" if c["region_pct"] is not None else "")
    typ = round(c["typical_share"] * c["depts_total"])
    if c["top"] == "chain":
        head, act, tone = "Walmart-wide drop", "No store action needed for most of it", "chain"
        lead = (f"{cmp_}: most of the gap was shared by Walmart as a whole"
                f"{', the weakest week of the summer for the chain' if c['week_rank'] == 1 else ''}. "
                f"{n['chain']} of the {c['n_flagged']} flagged departments fell at most other stores too.")
    elif c["top"] == "region":
        head, act, tone = f"{region}-wide drop", f"For the {region} regional team", "region"
        lead = (f"{cmp_}: the {region} stores fell together, more than Walmart overall. The cause is likely regional"
                f"{' (' + join(reg_d[:2]) + ' fell across the region)' if reg_d else ''}, so the {region} stores "
                f"should look at it together.")
    elif c["whole_store"]:
        head, act, tone = "Store-wide drop: most departments down", f"Store {store} should act", "store"
        lead = (f"{cmp_}. {c['depts_below']} of the store's {c['depts_total']} departments came in below expected "
                f"(a typical store that week: {typ}). When most departments drop together, look for a store-wide "
                f"cause first.")
    else:
        top_own = own_d[:2]
        head = (f"Store issue in {join(top_own)}" + (f" and {len(own_d) - 2} more" if len(own_d) > 2 else "")
                if top_own else f"Mostly specific to Store {store}")
        act, tone = f"Store {store} should act", "store"
        lead = (f"{cmp_}. The extra drop sits in departments that fell here but not at most other stores"
                f"{': ' + join(own_d[:3]) if own_d else ''}.")
    extra = []
    if c["top"] != "store" and own_d:
        extra.append(f"Fell only at this store: {join(own_d[:3])}{' and more' if len(own_d) > 3 else ''}.")
    plan = []
    if c["whole_store"]:
        plan.append(dict(who=f"Store {store}", level="store",
                         what="Check store-wide causes first: customer count vs last month, short staffing, closed "
                              "registers or shortened hours, road work or a local event."))
    if own_d:
        plan.append(dict(who=f"Store {store}", level="store",
                         what=f"Look into {join(own_d[:3])}{' and the other Only-here departments' if len(own_d) > 3 else ''}: "
                              f"{'these' if len(own_d) > 1 else 'this'} fell only at this store."))
    if c["top"] == "store" and not own_d and not c["whole_store"]:
        plan.append(dict(who=f"Store {store}", level="store",
                         what="The store fell more than its neighbours: walk the biggest departments below first."))
    if reg_d or c["top"] == "region":
        plan.append(dict(who=f"{region} team", level="region",
                         what=(f"Compare {join(reg_d[:3])} across the {region} stores: "
                               f"{'these' if len(reg_d) > 1 else 'this'} fell across the region." if reg_d else
                               f"Look at the {region} stores together: the whole region fell this week.")))
    if chain_d:
        plan.append(dict(who="No action", level="chain",
                         what=f"{join(chain_d[:3])}{' and others' if len(chain_d) > 3 else ''} fell at most Walmart "
                              f"stores too: keep normal ordering and watch next week."))
    return dict(headline=head, act=act, tone=tone, lead=lead, nums=nums, extra=extra, plan=plan)


def less(p: float) -> str:
    """-28.4 -> '28% less than expected'; +3.1 -> '3% more than expected'."""
    n = abs(p)
    v = f"{n:.0f}%" if n >= 1.5 else f"{n:.1f}%"
    return f"{v} less than expected" if p < 0 else f"{v} more than expected"


def lower1(t: str) -> str:
    """'Walmart said back-to-school ...' -> 'back-to-school ...' (the sentence already names the report)."""
    import re as _re
    t = _re.sub(r"^(Walmart said (that )?|[A-Z][a-z]+( [A-Z][a-z]+)? Fed( retailers)?:? (said |reported )?|"
                r"Across the U\.S\., the Fed heard that )", "", t)
    keep = ("Walmart", "U.S.", "Texas", "New", "Dallas", "Kansas", "San", "Boston", "Halloween", "Labor", "July")
    return t if t.split(" ")[0] in keep or t[:1].isdigit() else t[:1].lower() + t[1:]


def story(c: dict) -> dict:
    """Plain-English text for the store user (2026-11-29 redesign): what happened, why per department, what next.
    Every department gets an honest status: a shared trend (with or without a report saying why), part of a store-wide
    drop, or no reason found."""
    s, region = c["store"], c["region"]
    for d in c["departments"]:
        # The agent's answer comes only from the documents: a report line counts when it fits where the drop happened
        # (Walmart or national report -> a drop at most Walmart stores; the store's own Fed district -> a regional drop).
        ex = [q for q in d["quotes"] if q["stance"] == "explains"]
        co = [q for q in d["quotes"] if q["stance"] == "contrast"]
        general = False
        if d["where"] == "chain":
            fit = [q for q in ex if "Fed district" not in q["scope"]]
            if not fit:                         # no line about this category: a Walmart-wide reason for the week
                fit = [q for q in quotes_for({"general"}, c["date"], c["district"]) if q["stance"] == "explains"]
                general = bool(fit)
        elif d["where"] == "region":
            fit = [q for q in ex if "Fed district" in q["scope"]]
            if not fit:                         # the store's own Fed district on retail overall that period
                fit = [q for q in quotes_for({"all"}, c["date"], c["district"])
                       if q["stance"] == "explains" and "Fed district" in q["scope"]]
                general = bool(fit)
        else:
            fit = []
        d["general"] = general
        if fit:
            q = fit[0]
            d["agent"] = "walmart" if q["source"].startswith("Walmart") else "fed"
            d["status"] = "found"
            d["reason"] = q["why"]
            d["quote"] = q
        else:
            d["agent"] = "none"
            d["status"] = "none"
            d["reason"] = "The reports we have (Walmart's earnings reports and the Fed Beige Book) don't explain this drop."
            d["quote"] = None
        # the agent's finding for this department, short: where the drop is + what the reports say
        who = ("Walmart" if d["agent"] == "walmart" else f"{c['district']} Fed" if d["quote"] and
               "Fed district" in d["quote"]["scope"] else "The Fed")
        says = (f"{who} {'gives a general reason' if d['general'] else 'says'}: {lower1(d['reason'])}" if d["quote"]
                else "No report explains why.")
        if d["where"] == "chain":
            d["label"] = "Across Walmart"
            d["finding"] = f"Down at {d['chain_below']} of {d['chain_stores']} other stores too. {says}"
        elif d["where"] == "region":
            d["label"] = f"Across {region}"
            d["finding"] = (f"Down at {d['region_below']} of {d['region_stores']} other {region} stores, but not across "
                            f"Walmart. {says}")
        else:
            d["label"] = "Only your store"
            d["finding"] = ("Other stores did fine in this department. No report explains it, so the cause is likely "
                            "inside the store.")
        d["note"] = co[0]["why"] if d["where"] == "store" and co else None
        d["note_quote"] = co[0] if d["where"] == "store" and co else None
        d["less"] = less(d["pct"])

    ds = c["departments"]
    n_chain = sum(d["where"] == "chain" for d in ds)
    n_reg = sum(d["where"] == "region" for d in ds)
    n_own = sum(d["where"] == "store" for d in ds)
    n_none = sum(d["status"] == "none" for d in ds)
    happened = (f"Store {s} sold {usd(c['store_actual'])} in the week ending {pd.Timestamp(c['date']):%b %-d}: "
                f"{usd(c['net'])} ({abs(c['store_pct']):.0f}%) less than expected. The ML model flagged "
                f"{c['n_flagged']} departments.")
    bits = []
    if n_chain:
        bits.append(f"{n_chain} fell at most Walmart stores too")
    if n_reg:
        bits.append(f"{n_reg} fell across {region}")
    if n_own:
        bits.append(f"{n_own} fell only at this store")
    split = "Of these, " + join(bits) + "." if bits else ""
    wide = (f"Most of the store was down: {c['depts_below']} of its {c['depts_total']} departments sold less than "
            f"expected, more than at most other stores that week." if c["store_wide"] else "")
    short = (f"{c['n_flagged']} departments flagged: " + ", ".join(
        x for x in [f"{n_chain} Walmart-wide" if n_chain else "", f"{n_reg} {region}" if n_reg else "",
                    f"{n_own} only here" if n_own else ""] if x) + ".")

    nexts = []
    own = [d["name"] for d in ds if d["where"] == "store"]
    if own:
        nexts.append(dict(who=f"Store {s}", level="store",
                          what=f"Look into {join(own[:4])}{' and ' + str(len(own) - 4) + ' more' if len(own) > 4 else ''} in "
                               f"the store: {'it' if len(own) == 1 else 'these'} dropped only here and no report explains "
                               f"{'it' if len(own) == 1 else 'them'}. Each department above lists what to check."))
    reg = [d["name"] for d in ds if d["where"] == "region"]
    if reg:
        nexts.append(dict(who=f"{region} regional team", level="region",
                          what=f"Ask the other {region} stores about {join(reg[:3])}: "
                               f"{'it' if len(reg) == 1 else 'these'} fell across the region."))
    ch = [d["name"] for d in ds if d["where"] == "chain"]
    if ch:
        nexts.append(dict(who="No action", level="chain",
                          what=f"{(', '.join(ch[:2]) + ' and ' + str(len(ch) - 2) + ' more') if len(ch) > 2 else join(ch)} fell at most "
                               f"Walmart stores too. Nothing to fix at the store; watch next week."))
    return dict(happened=happened, split=split, wide=wide, short=short, n_none=n_none, nexts=nexts)


def join(xs: list[str]) -> str:
    xs = list(xs)
    return xs[0] if len(xs) == 1 else ", ".join(xs[:-1]) + " and " + xs[-1] if xs else ""


# ------------------------------------------------------------------------------------------------ all cases
def store_trend() -> dict:
    """Every store's weekly actual vs expected (all departments), for the home-page trend chart."""
    sw = store_week_table()
    return {int(s): [dict(date=d, pct=round(float(p), 2), actual=float(a), expected=float(e))
                     for d, p, a, e in zip(g.Date, g.Pct, g.Actual, g.Expected)] for s, g in sw.groupby("Store")}


def build() -> dict:
    depts, cases, _ = P.tables()
    cases = cases.reset_index()
    out = {}
    for r in cases.itertuples():
        out[r.CaseID] = build_case(r, depts[depts.CaseID == r.CaseID])
    chain = store_week_table().groupby("Date").apply(lambda g: (g.Actual.sum() / g.Expected.sum() - 1) * 100)
    return dict(cases=out, trend=store_trend(), chain_trend={d: round(float(p), 2) for d, p in chain.items()},
                regions={int(k): REGION_NAME.get(v, v) for k, v in region_of().items()})


if __name__ == "__main__":
    data = build()
    OUT.write_text(json.dumps(data, indent=0, default=float))
    tops = pd.Series([c["top"] for c in data["cases"].values()]).value_counts().to_dict()
    whole = sum(c["whole_store"] for c in data["cases"].values())
    print(f"{len(data['cases'])} cases -> {OUT.name} ({OUT.stat().st_size / 1e6:.1f} MB); verdicts {tops}; whole store {whole}")
