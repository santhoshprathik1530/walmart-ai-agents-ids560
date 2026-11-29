"""Pre-loaded answers for the demo (Santhosh, 2026-11-29): the 20 reviewed store-weeks re-answered with the new retrieval
(setup F + category questions, pipeline_v3.retrieve) without OpenRouter credit. The reasoning step was written by Claude
Opus 5.5 in a Claude Code session, under the same rules as the reasoning LLM (pipeline_v3.REASON_SYS + the case's
guardrails), from the same facts JSON; everything else is the normal pipeline code.

    python3 -m agents.preload_answers prepare    backs up the saved answers once, writes data/preload/<case>.facts.json
                                                 (case, evidence, the 6 new passages, the rules) and <case>.brief.txt
    python3 -m agents.preload_answers save       reads data/preload/<case>.answer.json, cleans it (_clean), runs the 7
                                                 code checks (evaluate_v3) and writes it into data/agent_outputs_v3_v4.json

The planner's saved questions (Haiku) are reused, plus the fixed category questions. The Haiku answers stay in
data/agent_outputs_v3_v4_haiku_backup.json (the RAG/answer metrics in eval/results were measured on those).
"""
from __future__ import annotations

import copy
import json
import shutil
import sys
import time

from . import evaluate
from . import pipeline_v3 as P

DIR = P.DATA / "preload"
BACKUP = P.DATA / f"agent_outputs_v3{P.SUF}_haiku_backup.json"
MODEL = "Claude Opus 5.5 (pre-loaded for the demo, Claude Code session)"


def cases() -> list[str]:
    old = json.loads((BACKUP if BACKUP.exists() else P.OUT).read_text())
    return [k for k, v in old.items() if "findings" in v.get("report", {})]


def prepare():
    if not BACKUP.exists():
        shutil.copy(P.OUT, BACKUP)
    old = json.loads(BACKUP.read_text())
    DIR.mkdir(exist_ok=True)
    for cid in cases():
        f = P.case_facts(cid)
        plan = copy.deepcopy(old[cid]["plan"])
        plan["queries"] = P.merge_queries(plan["queries"], P.category_queries(dict(f, case_id=cid)))
        r = P.retrieve(f, plan["queries"])
        facts = P.facts_for(f["case"], f["evidence"], r["passages"])
        rules = P.REASON_SYS.replace("{}", " ".join(f["guardrails"]), 1)
        (DIR / f"{cid}.facts.json").write_text(json.dumps(dict(facts=facts, plan=plan, rag=r, rules=rules,
                                                               top_depts=f["top_depts"]), indent=1, default=str))
        lines = [f"CASE {cid}: " + json.dumps(f["case"]), "EVIDENCE:"]
        for e in f["evidence"]:
            lines.append(json.dumps(e, ensure_ascii=False))
        lines.append("PASSAGES:")
        for p in facts["passages"]:
            lines.append(f"{p['id']} | {p['source']} | {p['date']} | {p['district']} | {p['kind']}\n{p['text']}")
        (DIR / f"{cid}.brief.txt").write_text("\n".join(lines))
        print(cid, len(f["evidence"]), "evidence items,", len(r["passages"]), "passages")


def save():
    out = json.loads(P.OUT.read_text())
    for cid in cases():
        a = DIR / f"{cid}.answer.json"
        if not a.exists():
            print(cid, "no answer yet")
            continue
        x = json.loads((DIR / f"{cid}.facts.json").read_text())
        report = P._clean(json.loads(a.read_text()))
        res = evaluate.evaluate_v3(report, x["facts"], x["top_depts"])
        base = out.get(cid, {})
        out[cid] = dict(case_id=cid, case=x["facts"]["case"], code_status=P.STATUS, top_depts=x["top_depts"],
                        evidence=x["facts"]["evidence"], plan=x["plan"], rag=x["rag"], report=report,
                        llm=dict(model=MODEL, ms=0, tokens_in=0, tokens_out=0), evaluation=res,
                        shown_status=P.STATUS if res["passed"] else P.NEEDS_CHECK, needs_review=not res["passed"],
                        seconds=base.get("seconds", 0), run="preloaded", ran_at=time.strftime("%b %-d, %Y"))
        failed = [k["name"] for k in res["checks"] if not k["passed"]]
        print(cid, "checks", sum(k["passed"] for k in res["checks"]), "of", len(res["checks"]), failed or "")
    P.OUT.write_text(json.dumps(out, indent=1, default=str))


if __name__ == "__main__":
    {"prepare": prepare, "save": save}[sys.argv[1]]()
