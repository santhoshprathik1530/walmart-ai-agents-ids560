"""Retrieval fix (2026-11-29): the passages the agent was given in the saved v4 answers vs what the new retrieval gives
for the same 20 store-weeks. No LLM calls: the saved planner questions are reused, plus the new fixed category questions.

    python3 -m eval.compare_retrieval_fix          (run from app/; writes eval/results/retrieval_fix_compare.csv + .json)

Measures per store-week (6 passages each):
  boilerplate      header / contact / legal text
  covers week      the report's period includes the flagged week
  walmart / fed    passages from Walmart's reports vs Federal Reserve Beige Books
  on category      the passage mentions the category of one of the 3 largest-gap departments, using a word list
                   (CHECK_WORDS) kept separate from the words the new questions search with
"""
from __future__ import annotations

import copy
import json
import os
import re

os.environ.setdefault("AGENT_CASE_SET", "v4")

import pandas as pd  # noqa: E402

from agents import pipeline_v3 as P  # noqa: E402
from agents import retrievers as R  # noqa: E402

OUT = P.DATA.parent / "eval" / "results"
CHECK_WORDS = {   # unit -> words that show a passage is about that category (independent of the query wording)
    "Grocery": ["grocery", "food", "consumable", "snack", "beverage", "dairy", "produce", "meat", "frozen"],
    "Entertainment": ["electronic", "entertainment", "television", "tv", "video game", "toy", "wireless", "phone"],
    "Apparel": ["apparel", "clothing", "fashion", "shoe", "footwear"],
    "Health & Wellness": ["pharmacy", "prescription", "generic", "health and wellness", "drug"],
    "Hardlines": ["back-to-school", "back to school", "school", "sporting", "hardware", "automotive", "general merchandise",
                  "office"],
    "Home": ["home", "furniture", "housewares", "bedding", "furnishing", "lawn", "garden"],
}


def measure(passages: list[dict], meta: dict, week: int, units: list[str]) -> dict:
    words = [w for u in units for w in CHECK_WORDS.get(u, [])]
    m = [meta[p["chunk_id"]] for p in passages]
    return dict(passages=len(passages),
                boilerplate=sum(bool(P.BOILERPLATE.search(p["text"])) for p in passages),
                covers_week=sum(x["period_start"] <= week <= x["period_end"] for x in m),
                walmart=sum(x["evidence_type"].startswith("Walmart") for x in m),
                fed=sum(x["doc_type"] == "beige_book" for x in m),
                on_category=sum(any(re.search(rf"\b{re.escape(w)}", p["text"].lower()) for w in words) for p in passages))


def main():
    meta = {r["id"]: r["meta"] for r in R.corpus("section").rows}
    depts, _, _ = P.tables()
    runs = {k: v for k, v in P.outputs().items() if "findings" in v.get("report", {})}
    rows, examples = [], {}
    for cid, x in runs.items():
        week = int(pd.Timestamp(x["case"]["week_ending"]).strftime("%Y%m%d"))
        units = list(dict.fromkeys(depts[depts.CaseID == cid].sort_values("Shortfall", ascending=False).Unit.head(3)))
        f = P.case_facts(cid)
        qs = P.merge_queries(copy.deepcopy(x["plan"]["queries"]), P.category_queries(dict(f, case_id=cid)))
        new = P.retrieve(f, qs)["passages"]
        old = x["rag"]["passages"]
        for which, ps in (("before", old), ("after", new)):
            rows.append(dict(case=cid, version=which, **measure(ps, meta, week, units)))
        examples[cid] = dict(questions=[q["text"] for q in qs],
                             before=[f"{p['source']} | {p['text'][:140]}" for p in old],
                             after=[f"{p['source']} | {p['text'][:140]}" for p in new])
    t = pd.DataFrame(rows)
    OUT.mkdir(parents=True, exist_ok=True)
    t.to_csv(OUT / "retrieval_fix_compare.csv", index=False)
    (OUT / "retrieval_fix_examples.json").write_text(json.dumps(examples, indent=1))
    summary = t.groupby("version")[["passages", "boilerplate", "covers_week", "walmart", "fed", "on_category"]].sum()
    print(summary.loc[["before", "after"]].to_string())
    both = t.pivot(index="case", columns="version", values="on_category")
    print(f"\non-category passages: better in {(both.after > both.before).sum()}, same in "
          f"{(both.after == both.before).sum()}, worse in {(both.after < both.before).sum()} of {len(both)} store-weeks")
    return t


if __name__ == "__main__":
    main()
