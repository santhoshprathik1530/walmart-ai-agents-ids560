# Poster v2: Model Building, Methodology and Results (for approval before building)

Scope (Santhosh, 2026-11-11): keep the current poster's section order and every other section as it is. Only
**Model Building** (column 2), **Methodology and Framework** (column 3) and **Results** (column 4, top) change.

Status (2026-11-12): Model Building, Methodology and Results drafted in Santhosh's chosen plain style.

Files:
- `docs/Poster_v2_Mockup.png`: the current poster with the three new sections in place (to scale; the Canva poster is 72 x 36 in, 6912 x 3456 px)
- `docs/Poster_v2_ModelBuilding.png`, `docs/Poster_v2_Methodology.png`, `docs/Poster_v2_Results.png` (ML half + RAG half), `docs/Poster_v2_Results_RAG.png`: each section on its own
- `docs/Poster_v2_Tools.png`: the shortened Tools section
- `docs/poster_assets/`: section sources (HTML) and real dashboard screenshots for Results

Print size: the Canva poster is 72 x 36 in (6912 x 3456 px at 96 px/in), so the new body text prints at about 21-22 pt.

For Canva: `docs/Poster_v2_Sections_Canva.pdf` (4 pages, 72 x 36 in, one section per page at its true poster size, real text)
is uploaded to Santhosh's Canva Uploads; opening it there makes an editable design. `docs/Poster_v2_Sections.pptx`
(built by `deck/builders/build_poster_sections.py`) has the same four sections as editable shapes on 24 x 31 in slides.

## 1. How the other teams handled these three sections

Nine posters: this term Group 1 (fraud rules), Group 3 (GraphRAG), Group 4 (Walmart M5 inventory + RAG), Group 5
(Bosch CAD agent); earlier terms Groups 1, 3, 4, 7, 8.

| Poster | Methodology | Model Building | Results |
|---|---|---|---|
| **G4 now (Walmart M5)** | One "system architecture": forecast lane + evidence lane merge into dashboard → planner decides; then pipeline and retrieval details | 4 cards in one chain (forecast comparison → LightGBM → RAG assistant → decision support), each with a side badge number | WAPE chart + metric definitions + 4 tiles; assistant tested on 56 questions but results only as words ("beats baseline") |
| G5 now (Bosch) | Router flowchart, 4 lanes, one schema | Per lane: workflow, key decisions, "tested and improved" | 4 big tiles, metric chips per lane, bar charts, **before → after** fixes, **one value traced end to end**, comparison with published work |
| G1 now (fraud) | 6 numbered steps + data, optimization, design, tuning | Diagram of how a rule set evolves + algorithm table | Pareto chart, 2 tables, bar chart, key findings; Streamlit screenshot in its own section |
| G3 now (GraphRAG) | 3 retrieval pipelines side by side, knowledge graph, eval design | Shared prep → 3 architectures | Metric table, recall-by-category chart, 4 bullets |
| G8 old (readmission) | Pipeline diagram + 2 long bullet blocks | 3 decision panels (classifier, embedding, ablation) | ROC / PR curves, table, feature importance, bullets |
| G4 old (MetaRAG) | Architecture diagram + data pipeline + retrieval layers | Chevron flow + metric icons | Bar chart + 4 tiles + short text |
| G7 old (warehouse agents) | 4 phase columns of text | Large multi-agent diagram + self-critique loop | 3 tables incl. baseline vs optimized KPIs |
| G3 old (Orion agent) | Text | Agent flowchart | One chart + bullets |
| G1 old (fraud GA) | Pipeline + GA diagram + approaches table | Metric table + the rules found | Pareto charts |
| **Ours now** | Data/ML/RAG boxes side by side + 3 long text boxes (~300 words) | 3 decision panels (G8 style) incl. a "Three-Agent Architecture" | Charts under separate "MACHINE LEARNING" and "RAG" labels + 3 tiles |

What almost everyone has: one architecture diagram, one comparison of alternatives in Model Building, numbers in
Results. What only the best ones have: **a real example traced end to end (G5)**, **the app itself (G1, G5)**,
**before → after or baseline vs ours (G5, G7, G4)**, **big headline tiles (G4, G5)**.

### Group 4 (also Walmart) vs us

| | Group 4 | Us (v2) |
|---|---|---|
| Problem | How much to order (M5 daily data, 10 stores) | Which flagged store-weeks to review first and why (45 stores) |
| Architecture | Two parallel lanes merging | One flow: the ML flag feeds the agent (detect → investigate → verify) |
| Model choice shown | Forecast baselines vs LightGBM, Optuna not kept | 10 forecasters, 5 exception rules, 7 retrieval setups |
| Forecast accuracy | 71.6% WAPE (daily, intermittent items) | 7.86% WAPE (weekly department sales) |
| RAG evaluation | "56 test questions", qualitative | Hit@5 88% vs 35%, two graders 87-88%, 20 / 20 answers pass 7 checks |
| Example output | None | Store 27 traced from flag to answer, with the real dashboard |

Worth borrowing from them: one system diagram for the whole project, a short side badge per Model Building card,
and defining each metric in plain words. We are ahead on evaluation evidence and on showing the working app, so v2
puts both up front.

## 2. What matters most in these three sections

1. **One picture of the whole system** a visitor can follow in 10 seconds (left to right, colour = who does what).
2. **Every choice backed by a comparison**: what we tried, the number, what we chose. One line per decision.
3. **Big numbers first** in Results, with a plain-words label under each.
4. **A real example**: one flagged store-week, what the agent found, why it is believable.
5. **Proof it works**: the dashboard and a QR code to try it.
6. **Honesty in one line**: checks prove the answer is grounded, not that the cause is right; gaps are estimates.
7. **One team**: no "ML" vs "RAG" labels; colours show the stages, not the sub-teams.

## 3. The three sections

### Methodology and Framework (column 3, full height) · draft 1, 2026-11-12

Picture: `docs/Poster_v2_Methodology.png`. Santhosh's direction: muted style matching Model Building; the diagram
fills the column, each box explains itself in one line; a real example the reader can follow.

Title "System architecture: from a sales drop to checked evidence"; legend "who does each step" (thin coloured top
edge: data, ML model, code, language model, analyst). Ten numbered steps top to bottom in two stages, and a
"Follow one case" column on the right (Store 27, week ending Sep 14, 2012) with one plain sentence per step:

| # | Step (who) | What it does | Store 27 |
|---|---|---|---|
| 1 | Walmart sales data (data) | 421,570 weekly sales rows, 45 stores, 81 departments, Feb 2010 - Oct 2012 | A large New York store (region inferred); one of 675 test store-weeks |
| 2 | Extra Trees forecast (ML) | Predicts what every department should sell that week | Expected $1.75M; actual $1.51M |
| 3 | Global MAD flag (ML) | Flags a department $3,072+ below forecast (limit learned from 94,243 past errors) | 25 of 69 departments; biggest Stationery, $34,988 below |
| 4 | Store-week rule and ranking (ML) | ≥10% of departments flagged and below forecast overall; 127 ranked by $ gap | $240,020 below → rank 1 of 127 |
| 5 | Evidence (code) | Each flagged department vs all other stores and the region; holiday, fuel, weather | Stationery fell at 43 of 44 other stores (shared); Electronics −28.4% only here (local) |
| 6 | Orchestrator (LLM) | Picks the biggest gaps, writes 2-4 questions for the reports | Asked about Walmart Q3 stationery / back-to-school and NY Fed electronics and spending |
| 7 | RAG search (code) | 68 reports (7,829 passages), same weeks and Fed district only | 6 passages: NY and national Beige Books, Walmart Q3 release and call |
| 8 | Reasoning (LLM) | Why it may have happened and what to check, only from steps 5 and 7 | Broad drop shared with NY stores; Electronics local: check stock, pricing, displays |
| 9 | 7 automatic checks (code) | Numbers, quotes, citations must match; no rule broken; else "needs a check" | 7 of 7 passed; evidence Strong |
| 10 | Dashboard (analyst) | Answer, sources, follow-up chat; the analyst decides | Status: Needs analyst review |

Store 27 values come from the saved live run shown on the dashboard (`app/data/agent_outputs_v3_v4_live.json`) and
the v4 case file. Replaces the team's side-by-side ML / RAG boxes and the three long text boxes.

### Model Building (column 2, between Dataset and Tools) · draft 2, 2026-11-12

Picture: `docs/Poster_v2_ModelBuilding.png` (source `docs/poster_assets/model_building_source.html`).
Santhosh's direction: plain and minimal; for each choice say what we tried, what we chose and why; plain meaning
first with the metric name in brackets; no setup letters (A-F).

Each panel: a one-line question as the title, "What we tried" on the left, "Chosen" card on the right (one blue
accent for the choice, everything else grey).

| Panel | What we tried | Chosen and why |
|---|---|---|
| ① Forecasting model: predict what each department should sell | 10 models listed in one line (moving averages 4/8/12 weeks, Ridge, Random Forest, Gradient Boosting, HistGradientBoosting, LightGBM, XGBoost, Extra Trees), tested on weeks they never saw. Context: next best XGBoost 8.02%, simple 8-week average 11.72% | **Extra Trees**: misses actual sales by 7.86% (WAPE); $1,280 average miss per department-week (MAE); lowest error in all 3 validation periods |
| ② Exception rule: decide when a drop is unusual | Threshold study (percentage version, ET notebook): 5 thresholds, bars = share of department-weeks flagged: fixed 10% below forecast 26.4% · top 10% of past errors (P90) 7.9% · top 5% (P95) 4.1% · Global MAD 10.3% · MAD per store type 10.3%. One line: Isolation Forest tested; requiring it to agree cut the top-20 gap from $2.91M to $1.27M, so it is a supporting signal only | **Global MAD**. Final rule (used for the 127 cases): flag a department $3,072+ below forecast (median − 3 × MAD of 94,243 past dollar errors) → 127 store-weeks. Study: 61% fewer flags than fixed 10%. Store-type MAD: same top 20 |
| ③ Retrieval setup (RAG): find the report passage behind a drop | 7 setups, one "Setup (chunking · retrieval)" column with filter and reranker written into the name, plus a Hit@5 bar: Fixed-size · BM25 21% · Fixed-size · Dense 21% · Fixed-size · Dense + filter 35% · Fixed-size · Hybrid 35% · Section-aware · Hybrid 68% · **Section-aware · Hybrid + filter 88%** · Section-aware · Hybrid + filter + reranker 88%. Footnote defines Hit@5, dense, BM25, hybrid, filter, reranker | **Section-aware · Hybrid + filter**, all KPIs as score bars (0-1 scale; deciding ones in blue): Hit@5 88% · Hit@1 44% · MRR@10 0.60 · nDCG@10 0.68 · correct (Haiku) 88% · correct (Sonnet) 87% · faithful 100% · RAGAS correctness 0.68; then one line: 128 ms per search vs 819 ms with reranker |

Sources: forecasting and thresholds from `Walmart Exception Project - ET.ipynb` (model comparison, dynamic
thresholds, business impact) and `Walmart_Final_Model_Evaluation.ipynb`; retrieval from
`app/eval/results/rag_metrics_table.csv`.

### Results (column 4) · draft 2, 2026-11-12

Picture: `docs/Poster_v2_Results.png` (ML team's half on top, new RAG half below); the RAG half alone is
`docs/Poster_v2_Results_RAG.png` (source `docs/poster_assets/results_rag_source.html`).

**Top half: the ML team's three cards, kept as they are**: Forecasting Model Comparison (WAPE vs MAE scatter),
Store-Weeks Flagged by Detection Method (ET + MAD 251, IF-A 64, IF-B 31, ET + IF-A 22, ET + IF-B 11), Flag Rates
by Store Type (Global vs type-specific MAD). Small things to pass back: the ET + IF-B bar has no number (11), and the
store-type table's Finding line has no full stop.

**Bottom half: three RAG cards in the same card style** (navy border, centred title, subtitle, chart, "Finding:"),
without repeating Model Building (Hit@5 per setup is there):

| Card | Content | Finding |
|---|---|---|
| AI Agent Answers on the Top 20 Store-Weeks | Tiles: 20 / 20 passed all 7 checks · ~24 s per store-week (19-30 s) · 19 / 20 cite a Walmart or Fed report · 20 / 20 follow-up chat questions correct* (Sonnet grader, earlier 40-case set). Evidence bar: Strong 14 · Some 6 · Little 0 | All 20 answers trace back to the data and reports; none was marked "needs a check" |
| First Version vs Final Retrieval (RAGAS) | Grouped bars, first version (A2) vs final (E), 37 questions: faithfulness 0.52 → 0.55 · answer relevancy 0.40 → 0.73 · context precision 0.35 → 0.63 · context recall 0.46 → 0.90 · answer correctness 0.34 → 0.68 | Context recall doubled and answer correctness rose from 0.34 to 0.68 |
| Sources of the Agent's Findings on the Top 20 Test Store-Weeks (full width) | Waffle chart, 108 squares (1 square = 1 finding, 6 × 18), coloured by source; legend in three groups: sales data comparisons 74 (69%): this store's other departments 23, same department at other stores 20, all 45 stores that week 17, stores in the same region 14 · reports 22 (20%): Walmart and Fed reports (RAG) · outside factors 12 (11%): holiday, fuel and weather. Not a bar chart, to avoid repeating the same chart type | About 7 in 10 findings come from sales comparisons and 1 in 5 from Walmart and Fed reports |

Dashboard card removed (Santhosh, 2026-11-12): the QR code to the live dashboard goes in the poster header instead.

Sources: `app/data/agent_outputs_v3_v4.json`, `app/eval/results/rag_metrics_table.csv` (RAGAS),
`app/eval/results/grader_comparison.json` (chat).

### Tools and Technology (column 2, bottom) · 2026-11-12

Picture: `docs/Poster_v2_Tools.png` (source `docs/poster_assets/tools_source.html`, logos in
`docs/poster_assets/tool_logos/`). One grid, no ML / RAG split (Santhosh). Ten tools, checked against the code:

Python · pandas · scikit-learn · Google Colab · LangChain / LangGraph · ChromaDB · Claude (via OpenRouter) · RAGAS ·
Streamlit · GitHub

- LangGraph ran the first (midterm) app's agents (`_old_app_archive/agents/graph.py`); the final pipeline is plain
  Python. LangChain is used inside the RAGAS evaluation (`app/eval/ragas_eval.py`). One tile for both, with the
  LangChain logo (`deck/builders/assets/logos/langgraph.png` is in fact the LangChain logo).
- Left out: Postgres (on the midterm slide, but no code uses a database), NumPy (always alongside pandas), Hugging Face
  (not called directly), OpenRouter logo (named under Claude).

## 4. Two versions of Global MAD (confirmed 2026-11-12)

The ML notebooks hold two versions. The threshold study (ET notebook) used percentage errors: 22.36% below forecast,
4,365 department-week flags (10.3%), 251 store-weeks; the 61% and the Isolation Forest hybrid tests come from it. The
final calibration (`Walmart_Final_Model_Evaluation.ipynb`, cell 23C) uses dollar errors and median − 3 × 1.4826 × MAD:
−$3,072, 2,534 flags (6.0%), 127 store-weeks (store-type MAD: 120, same top 20, $2.93M). The v4 cases and the app use
the final version. The poster shows the study as the comparison and states the final rule in the "Chosen" card and in
Methodology step 3. The final deck mixes the two (slide 36), worth fixing if the deck is reused.

## 5. Small things in the other sections (not changing them; flagging only)

- Header: "Veroncia" should be "Veronica".
- Acknowledgements: only 2 of 4 team photos.
- The QR code in the header should point to the live app once the VM is up.
