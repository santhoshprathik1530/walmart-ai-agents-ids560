# Walmart AI Agents & Exception Detection (IDS 560, Team 2)

Owner of this section: Santhosh Kasam. Sponsor: Anjali Garg.
The ML team's Extra Trees model detects sales anomalies (store x dept x week). The AI agent's job is to give
POSSIBLE FACTORS for each anomaly using the sales data plus time-aligned public Walmart / Fed reports.

## Rules (from Santhosh / sponsor)
- Use ONLY Walmart-original sources and the originally agreed public sources (earnings releases, call transcripts,
  10-K, Fed Beige Book, NRF holiday forecast, EIA fuel). NO third-party/competitor sources, no CPI analysis for now.
- On early slides do not say "RAG"; say "AI agent knowledge sources".
- Keep it simple. Streamlit UI is for a store user: plain white background, no clutter. Current app.py (2026-10-12): Walmart
  colours, flagged weeks as cards with 'Find out why'; answer = verdict banner, 'Why it happened', 'What to do next', questions;
  report quotes / checks / trace behind two 'Show ...' expanders. Reasoning prompt asks for store-manager wording (no ids/jargon).
  Main page built for scale: blue header band with the official Walmart Spark (app/assets/walmart_spark.svg, from
  brandcenter.walmart.com spark-primary.zip; Spark Yellow on True Blue; never redraw it or put it next to the wordmark), filters
  Store / Region / Week / Category (merch unit) chosen by Santhosh (no city in data), tiles, sortable paginated list, region chart.
- Department/region mappings are publicly inferred (High/Medium/Unresolved); keep provenance clear; don't rely on
  internal Walmart knowledge to validate them.
- Content first, approval, then build when he says "just give me content".
- The ML team defines the exception (Santhosh, 2026-10-31): flags, per-store thresholds, priority order and status
  ("Analyst review required") come straight from the ML files. The agent never re-judges a flag and adds no metrics,
  cutoffs or statuses of its own; its only job is to find evidence that supports each flag (data comparisons using the ML
  team's own forecasts + the approved reports). Next steps never ask the ML team to review its forecast.

## Folders
- app/ : the live system (README.md has the run commands). Old app.py + its agents (LangGraph, 3 payloads) retired
  2026-10-31 -> ../_old_app_archive/. Live: dashboard.py (`python3 -m streamlit run dashboard.py`, launch.json
  'store-dashboard' port 8502, run with /opt/homebrew/bin/python3) on the ML team's v4 cases (127, Top 20 answered;
  AGENT_CASE_SET=v4 set inside dashboard.py). Redesigned 2026-11-02 to cut clutter, then a UX pass: home = one list with column headers once, $ gap + evidence dots (●●● Strong); case page = 'What the agent found' answer card first, Why | What to check side by side, charts in two tabs, 'Run the agent again' inside 'How the agent got this answer' (primary button only on not-run weeks). Rebuilt 2026-11-29 as 'Sales Exceptions' (Santhosh): demo sign-in (?u=store27 | nyregion | national: Store 27 manager, New York State regional manager for Stores 19/24/27, national analyst), each sees only their weeks (reviewed first, then 'Not reviewed yet'); week page = every flagged dept in a clickable table (agent depts first, ● ) + detail: where the drop shows (Most stores / Your region / This store = most stores AND most same-region stores rule), what the agent found (report.departments + findings citing dept_N), dept checks. Analyst-only: reports + agent steps + re-run. Team cards (assets/team, photo + LinkedIn QR) on sign-in and home only. 'expected sales' wording, no dept numbers. REBUILT again 2026-11-29 (Santhosh: 'redo the whole app', preloaded answers OK for the demo): dashboard.py now reads only data/insights_v4.json, built by agents/insights.py (no LLM): for all 127 weeks it splits the store's gap into Walmart-wide / region extra / store-only parts (largest = verdict: 'Walmart-wide drop' no action, '<region>-wide drop' regional team, 'Store issue in X' or 'Store-wide drop' when more depts are down than at 3 in 4 stores), tags each flagged dept by where it fell (most stores / most region stores / only here), matches short verbatim report quotes (QUOTES library, by quarter, Beige Book period, Fed district, dept topic) and writes who-acts + checks. Users: store27, nyregion, txregion, national. SIMPLIFIED same day (Santhosh): week page = 1 What happened (plain sentences + dept split) -> 2 Why (depts grouped Walmart-wide / region / only here; each says honestly 'Possible reason' or 'No reason found') -> 3 What to do next (by who: store / regional team / no action). No single verdict, no gap chart, no Ask box; team cards only on sign-in. Then (Santhosh): week page = 4 KPIs (actual, expected, drop, depts flagged) + split bar only; 'What the AI agent found' = filters (where it dropped / reason found) + dept list + panel with only reason, source, what to check. A reason counts ONLY if a report line fits the drop (Walmart/national report -> Walmart-wide drop; store's own Fed district -> regional drop); ML-data patterns alone are never a reason; store-only drops = no reason found. Demo shows ONLY Stores 19, 24, 27 (NY) + 6, 11 (Texas), 33 weeks (DEMO_STORES in dashboard.py); other flags hidden. Quote library (insights.QUOTES, 50 lines, all verified verbatim against sources/*.txt) extended 2026-11-29 from the full Q2/Q3 call transcripts + Dallas/NY Beige Book sections; web search found nothing new from approved publishers (NRF BTS 2012 only via third-party news). Fallback 'general reason' (fuel trips / paycheck cycle; district retail softness for regional drops) is labelled as such in the UI. Declutter pass: week page = 4 KPIs + one 'To do' line (N to check / N to raise / N no action) + one filter row; list = only-your-store first, region, then Walmart-wide folded in an expander; panel = short finding + source + checks (hidden when none). Action plan and the footer on inner pages removed. Old dashboard saved only in git history. 2026-11-30 pass (after comparing with Group 4's app): sign-in shows the project title, a 3-step how-to strip, professor Fatemeh Sarayloo / sponsor / GitHub link (UIC logo shows if app/assets/uic_logo.png is added); week page has 'How the AI agent works' expander, 'Mark week as reviewed' (session only), departments as a 4-per-row card grid with Material icons, click opens a pop-up (st.dialog); 1320px layout, full-width header, two-column week lists. Demo video script: demo/voiceover/script_read_aloud.txt.
  Pipeline (agents/pipeline_v3.py): intake (cases_v3.py, ML numbers only) + evidence from the ML team's own forecasts
  (support.py, data/ml_v33_complete/per_store_mad_experiment/per_store_mad_department_flags.csv: all 45 stores x depts x
  Jul 20-Oct 26 2012; Walmart overall that week, same dept at every store and in the same EIA region, the store's other
  depts, outside factors) -> orchestrator LLM (search questions) + fixed category questions in the reports' own words (CATEGORY_TERMS) -> RAG setup F since 2026-11-29 (was E; rerank, boilerplate dropped, reports covering the week first, 3 Walmart + 3 Fed slots; eval/compare_retrieval_fix.py: on-category passages 51->75 of 120, boilerplate 19->0; the 20 reviewed answers were re-written 2026-11-29 by Claude Opus 5.5 in a Claude Code session (no OpenRouter credit) from the new passages under the same REASON_SYS rules, all 7/7 checks; agents/preload_answers.py, data/preload/, llm.model + run='preloaded' say so; Haiku originals in data/agent_outputs_v3_v4_haiku_backup.json and ..._live_haiku_backup.json, which the eval/results metrics describe) (retrievers.py) -> reasoning LLM (findings
  tagged walmart/department/region/store/outside/report/ml_note, per-department support, not found, next steps,
  evidence_found Strong/Some/Little) -> evaluate.evaluate_v3, 7 code checks (incl. guardrails: no doubt cast on the ML flag)
  -> data/agent_outputs_v3.json. Failed check = "Answer needs a check". Batch runs pin one model (Haiku, no fallback).
  chat_v3.py = follow-ups. OPENROUTER_API_KEY + LLM_MODEL=anthropic/claude-haiku-5.5,free in app/.env.
  data/: Kaggle CSVs (not shared publicly), mapping tables, cases_v34/ (current), cases_v3/ + v33_archive/ (v3.3),
  v34_ourrule_archive/ (the 2026-10-30 run with our own status rule, superseded), ml_v34/, ml_v33_complete/.
- sources/ : original AI agent knowledge sources (Walmart releases/calls/10-K/10-Q/newsroom, Beige Books, NRF, EIA) + MANIFEST.csv. Input to agents.ingest.
- docs/ : Phase 2 (started 2026-10-30). Phase2_Plan.md (plan + Santhosh's decisions), Step1_Findings.md, JTA_log.md (log CAP
  domain tasks as we go; fills the IDS 560 JTA template at the end). New ML input = v3.3: 40 ranked store-week cases
  (Isolation Forest + Extra Trees Global MAD, Jul-Oct 2012); since 2026-10-30 v3.4 (per-store MAD thresholds, same 40
  store-weeks, 362 depts) in app/data/cases_v34/ (docs/Switch_to_v34.md). 2026-10-31 redesign to "supporting evidence
  only": docs/Supporting_Evidence_Design.md.
  app/eval/: golden Q&A (report_qa.json, build_golden.py -> golden_qa.json; 57 report+case items approved by Santhosh
  2026-10-31; 20 judgment items wait for the blind labels in labels_sheet.csv: main supporting evidence + strength).
  Step 4: retrievers.py has 7 RAG setups, compare_rag.py scores them; winner E (Hit@5 88%); regrade_sonnet.py re-grades
  the saved answers with Sonnet 5.5 (E 87% vs Haiku 88%; old setup A2 44% vs 64%); RAGAS (ragas 0.4.3 in ../.venv_eval, judge Haiku) via ragas_export.py + ragas_eval.py; all metrics in eval/results/rag_metrics_table.csv. OpenRouter credit ran out 2026-10-31 ($35 used): top up before more LLM runs. Step 7 (deck) dropped.
  JTA: docs/IDS 560 - JTA - AI Agents and RAG (Team 2).docx (Domains III-VI) and the all-domain answers doc.
- deck/ : 'AI Agents - Walmart Stakeholder Deck.pptx' = CURRENT deck for Walmart stakeholders (8 slides, white, Walmart colours:
  why an agent, knowledge sources, 5 architecture slides, evaluation; builders/build_walmart_deck.py). Santhosh wants it simple and
  clean: no footers, few labels, explanations in speaker notes.
  'AI Agents - Architecture v3 (LLM Orchestrator and Reasoning).pptx' = the 5 architecture slides in the old cream style
  (builders/build_architecture_v3.py reads app/data/agent_outputs.json, Store 7 case; re-export first, then rebuild).
  'AI Agents - Architecture v2 ...pptx' = same 5 slides for the old rule-based design (superseded).
  'AI Agents - Architecture, RAG, Evidence, Reasoning, Evaluation.pptx' = diagram-style slides (builders/build_agent_diagrams.py; the Evaluation
  slide still shows the removed second layer). 'Midterm Presentation (AI agent section updated).pptx' = older card-style version of the section (stale).

## Key cases (the 3 payloads of the retired old app; deck slides still quote them)
- Store 2, whole store, week ending 2012-01-06 (primary payload): $1.80M vs 4-wk baseline $2.46M (-26.7%). Agent verdict: Likely explained,
  post-Christmas baseline (+2.4% vs same week last year; all 45 stores median -25.3%). Conflicts with deck slides 29-32 wording (see notes to Santhosh).
- Store 7, Dept 72 Electronics, Colorado, week ending 2012-08-24: expected $45,010 vs actual $33,958 (-24.6%).
  Electronics Q3 FY13 -12.7% at the store vs chain -0.5%; Walmart reports cite entertainment/electronics deflation.
  Conclusion: mostly store-local (stock/product/local competition).
- Store 13, Dept 1 Candy & Tobacco, week ending 2012-04-20: expected $166,023 vs actual $30,201 (-81.8%);
  Easter timing shift (Apr 8 2012 vs Apr 24 2011), chain also -73% that week -> holiday-timing artifact.

## Evaluation
Retrieval: Hit@1/5, MRR on 37 golden report questions (code). Answers: correct/faithful graded by Haiku and by Sonnet.
Agent: 7 code checks on every answer (grounding, not whether the reason is right). Chat: reference numbers present +
Sonnet grade. People: two teammates blind-label 10 cases (main supporting evidence, strength) - not run yet.

## Dataset
Kaggle Walmart Recruiting Store Sales Forecasting: 45 stores, 81 depts, 2010-02-05 to 2012-10-26, Friday week-endings,
Walmart fiscal year ends Jan 31.
