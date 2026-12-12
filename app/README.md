# The app: dashboard, AI agent and evaluation

This folder holds everything that runs. There are two parts:

1. **The dashboard** (`dashboard.py`): what store managers, regional managers and analysts use. It runs from saved
   results, so it needs no API key and no internet.
2. **The AI agent pipeline** (`agents/`): the code that produced those results. It searches the reports, reasons over
   them with an LLM, and checks every answer. You only need it to rebuild things from scratch.

## Run the dashboard

```bash
pip install -r requirements.txt
python3 -m streamlit run dashboard.py
```

The dashboard reads one file, `data/insights_v4.json`. To rebuild it from the ML team's files and our quote library:

```bash
python3 -m agents.insights
```

This step doesn't use an LLM. For each flagged department it works out where the drop happened (this store, the
region or across Walmart), picks the report quote that explains it (or marks it "No reason found"), and writes the
things to check.

## Run the AI agent from scratch

You'll need two things that aren't in the repository:

- **The Kaggle data.** Download `train.csv`, `features.csv` and `stores.csv` from the
  [Walmart Recruiting Store Sales Forecasting](https://www.kaggle.com/c/walmart-recruiting-store-sales-forecasting/data)
  competition and put them in `data/`. Kaggle's rules don't allow us to share them.
- **An LLM key.** Create `app/.env` with:
  ```
  OPENROUTER_API_KEY=your-key
  LLM_MODEL=anthropic/claude-haiku-5.5,free
  ```

Then:

```bash
python3 -m agents.ingest                  # one time: turn the 81 reports in ../sources into a search index
python3 -m agents.retrievers              # one time: build the section-based index the agent searches
export AGENT_CASE_SET=v4                  # use the ML team's final set of 127 flagged weeks
python3 -m agents.cases_v3                # read the flagged weeks -> data/triage_v3_cases_v4.csv and ..._depts_v4.csv
python3 -m agents.pipeline_v3 --ranks 1 2 3   # run the agent on these weeks (by ML priority) -> data/agent_outputs_v3_v4.json
```

Add `--force` to re-run weeks that already have an answer, or `--reevaluate` to re-run only the checks on saved answers.

## How the agent works

| Step | What it does | File |
|---|---|---|
| Read the flags | Loads the ML team's flagged weeks: the numbers, department names, region, Fed district and Walmart quarter | `agents/cases_v3.py` |
| Compare stores | Compares each department with the same department at every other store and in the region, using the ML model's expected sales | `agents/support.py` |
| Plan the search | An LLM picks the departments with the biggest drops and writes 2–4 questions to search the reports | `agents/pipeline_v3.py` |
| Search the reports | Finds the most relevant report passages from that time and the store's Fed district (hybrid keyword + meaning search, then a reranker) | `agents/retrievers.py` |
| Write the answer | An LLM writes the findings, says how strong the evidence is, what wasn't found, and what to do next | `agents/pipeline_v3.py`, `agents/llm.py` |
| Check the answer | 7 automatic checks: numbers match the data, quotes are word for word, sources are cited, nothing is missing, and the answer never questions the ML flag | `agents/evaluate.py` |
| Follow-up questions | Answers questions about a week using the same data, search and checks | `agents/chat_v3.py` |

Two rules apply everywhere. The ML model decides what counts as a flag, and the agent never second-guesses it. And
the agent only uses Walmart's own reports and the public sources our sponsor approved.

## About the saved answers

The saved agent answers cover the 20 highest-priority weeks. They were first written by Claude Haiku 5.5. After we
improved the search, our API credit had run out, so the 20 answers were re-written by Claude Opus 5.5 in a Claude
Code session, from the new search results and under the same rules. All 20 pass the 7 checks. The details are in
`agents/preload_answers.py` and `data/preload/`. The original Haiku answers are kept in
`data/agent_outputs_v3_v4_haiku_backup.json`, and the scores in `eval/results/` were measured on those.

## What's in each folder

- `agents/`: the pipeline code described above, plus `insights.py` (builds the dashboard data) and
  `preload_answers.py` (the saved answers).
- `data/cases_v4/`: the ML team's final 127 flagged weeks. `data/cases_v34/`, `data/ml_v34/` and
  `data/ml_v33_complete/` hold earlier ML results and the expected-sales file used for store comparisons.
- `data/insights_v4.json`: what the dashboard shows.
- `data/agent_outputs_*.json` and `data/preload/`: the agent's saved answers and their inputs.
- `data/dept_mapping.csv`, `data/store_mapping.csv`, `data/fiscal_calendar.csv`: department names, store regions
  and Walmart's fiscal quarters. The Kaggle data only has numbers, so we worked these out from public information;
  Walmart hasn't confirmed them.
- `eval/`: how we tested the agent (see below).
- `vectorstore/variants/`: the search index used by the best search setup.
- `assets/`: the Walmart Spark logo and our team cards.

## Testing (`eval/`)

- **Search quality:** we built 37 questions with known answers from the reports (`golden_qa.json`) and compared 7
  search setups (`compare_rag.py`) using Hit@1, Hit@5, MRR, nDCG and RAGAS. The best setup finds the right passage in
  the top 5 for 88% of the questions; our first version managed 35%.
- **Answer quality:** answers were graded by Claude Haiku and, as a second opinion, by Claude Sonnet
  (`regrade_sonnet.py`).
- **Agent and chat:** `score_agent_v3.py` and `score_chat_v3.py` score the agent's answers and the follow-up chat.
- All results are in `eval/results/`. Start with `rag_metrics_table.csv`, which has everything in one table.
