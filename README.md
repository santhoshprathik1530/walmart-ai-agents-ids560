# Forecasting Exception Detection with AI Agents Investigation

IDS 560 Capstone, Team 2, University of Illinois Chicago (Fall 2026)

- **Team:** Veronica Dinh, Michaela Dennis, Santhosh Kasam, Labeeb Ahmed
- **Professor:** Fatemeh Sarayloo
- **Sponsor:** Anjali Garg, Walmart
- **Live app:** https://walmart-ai-agents-ids560-uw6wvbfarujhxz5ktc8zwn.streamlit.app/

This repository contains the **AI agent** and the **Streamlit app** of our project.

---

## 1. The problem

Our ML team built a model that predicts weekly sales for every Walmart store and department, and flags weeks where a
store sold much less than expected. We used the public Kaggle Walmart dataset (45 stores, 81 departments, 2010–2012).
The model flagged 127 store-weeks between July and October 2012.

A flag says *that* sales dropped. It doesn't say *why*, or *who should act*. Finding out means comparing the store with
other stores and reading earnings calls and economic reports, which a store manager doesn't have time to do.

## 2. What the AI agent does

For every department in a flagged week, the agent answers three questions:

| Question | How the agent answers it |
|---|---|
| **Where did the drop happen?** | It compares the department with the same department at the other 44 stores and at the stores in the same region, using the ML model's expected sales. The result is one of: *only at this store*, *across the region*, or *across Walmart*. |
| **Why did it happen?** | It searches public Walmart and Federal Reserve reports from the same time and the store's Fed district. It gives a reason only when a report line explains the drop, and quotes that line word for word with its source. Otherwise it says **"No reason found"**. |
| **What should happen next?** | A drop at only one store → things to check in the store. A regional drop → raise with the regional manager. A Walmart-wide drop → no action for the store. |

Two rules hold throughout:
- **The ML model decides what is flagged.** The agent never questions or changes a flag; it only looks for evidence.
- **Only approved sources are used:** Walmart's own reports (earnings releases, call transcripts, 10-K, 10-Q) and the
  public sources our sponsor agreed to (Fed Beige Book, NRF, EIA fuel prices). No third-party sources.

## 3. How the agent works

```
 ML team's flagged weeks
          │
          ▼
 ┌─────────────────┐   ┌──────────────────┐   ┌──────────────────┐   ┌─────────────────┐   ┌──────────────┐
 │ 1. Read flags   │──▶│ 2. Compare       │──▶│ 3. Plan search   │──▶│ 4. Search       │──▶│ 5. Reason    │
 │ cases_v3.py     │   │ stores           │   │ (LLM)            │   │ reports (RAG)   │   │ (LLM)        │
 │                 │   │ support.py       │   │ pipeline_v3.py   │   │ retrievers.py   │   │ pipeline_v3  │
 └─────────────────┘   └──────────────────┘   └──────────────────┘   └─────────────────┘   └──────┬───────┘
                                                                                                  │
                                                                                                  ▼
 ┌──────────────────────┐   ┌────────────────────────┐   ┌───────────────────────────────────────────────┐
 │ 8. Streamlit app     │◀──│ 7. Build app data      │◀──│ 6. Check the answer (7 checks)  evaluate.py   │
 │ dashboard.py         │   │ insights.py            │   └───────────────────────────────────────────────┘
 └──────────────────────┘   └────────────────────────┘
```

1. **Read the flags** (`agents/cases_v3.py`). Loads the ML team's flagged weeks with their numbers, and adds the
   department name, region, Fed district and Walmart fiscal quarter for each.
2. **Compare stores** (`agents/support.py`). For each flagged department, checks how the same department did at every
   store and in the same region that week, how the store's other departments did, and how all of Walmart did, always
   against the ML model's expected sales.
3. **Plan the search** (`agents/pipeline_v3.py`). An LLM looks at the biggest drops and writes 2–4 questions to search
   the reports with, alongside fixed questions for each department category.
4. **Search the reports** (`agents/ingest.py`, `agents/retrievers.py`). This is the RAG part. The 81 reports in
   `sources/` are split into sections, embedded (all-MiniLM-L6-v2) and stored in ChromaDB. Each search combines keyword
   (BM25) and meaning-based search, keeps only reports from the right time period and Fed district, and reranks the
   results with a cross-encoder. The agent gets the 6 best passages: 3 from Walmart, 3 from the Fed.
5. **Reason** (`agents/pipeline_v3.py`, `agents/llm.py`). An LLM (Claude Haiku 5.5 through OpenRouter) writes the
   findings. Each finding is tagged with where it comes from (Walmart, department, region, store, outside factors,
   report), and the answer rates the evidence as Strong, Some or Little, lists what wasn't found, and suggests next steps.
6. **Check the answer** (`agents/evaluate.py`). Seven automatic checks run before an answer is accepted: numbers match
   the data, quotes are word for word, every finding cites evidence, the answer is complete, it follows the guardrails
   (for example, it never calls a cause "confirmed" or questions the ML flag), every finding is tagged, and it covers
   the department with the biggest drop.
7. **Build the app data** (`agents/insights.py`). Turns the results for all 127 weeks into one file the app reads,
   `data/insights_v4.json`: where each department dropped, the matching report quote or "No reason found", and the
   things to check.
8. **Show it** (`dashboard.py`). The Streamlit app below.

Follow-up questions use `agents/chat_v3.py`, which runs the same store lookup, report search and checks.

## 4. The Streamlit app

Run it with `python3 -m streamlit run dashboard.py` from `app/`, or use the live link above.

**Sign in by role.** Each person sees only their own stores:
- **Store 27 manager**: their store's flagged weeks.
- **New York or Texas regional manager**: every store in their region.
- **National sales analyst**: all stores, plus how the agent reached each answer.

**Home page.** Totals for the flagged weeks, and a list of the weeks with how far each fell below expected.
- The store manager also sees a chart of their store's sales against Walmart overall, with flagged weeks marked.
- The regional manager also sees a grid of stores by week, so it's easy to spot weeks when several stores dropped together.

**Week page.** Click a flagged week to open it.
- **Four numbers:** actual sales, expected sales, the drop, and how many departments were flagged.
- **A to-do line:** how many departments to check in the store, how many to raise with the regional manager, and how
  many need no action.
- **"What the AI agent found":** one card per department, grouped by where it dropped. Each card shows the drop and
  whether the agent found a reason. Click a card to see the agent's finding, the report quote with a link to the
  source, and a checklist of what to check.
- **"How the AI agent works":** a short note explaining the comparison and the report search.
- **"Ask the AI agent":** ask a question in plain English, or tap a suggested one ("Is this just my store?", "What
  should I check first?").
- **"Mark week as reviewed":** records that the manager has gone through the week.

## 5. How we tested it

All of this is in `app/eval/`, with results in `app/eval/results/`. `rag_metrics_table.csv` puts every number in one
table.

- **Search quality.** We wrote 37 questions with known answers from the reports (`golden_qa.json`) and compared
  7 search setups (`compare_rag.py`) on Hit@1, Hit@5, MRR, nDCG and RAGAS. The best setup finds the right passage in
  the top 5 for **88%** of the questions; our first version managed 35%.
- **Answer quality.** Answers were graded by Claude Haiku and, as a second opinion, by Claude Sonnet
  (`regrade_sonnet.py`).
- **Agent answers.** The answers for the 20 highest-priority weeks pass all **7 checks**.
- **Honesty.** In the app, every Walmart-wide drop is backed by a report line, and every drop found at only one store
  is marked "No reason found" rather than given an invented reason.

## 6. How to run it

**The app** (no API key or data download needed; it reads saved results):

```bash
cd app
pip install -r requirements.txt
python3 -m streamlit run dashboard.py
```

**The full agent pipeline** also needs:
- the Kaggle data (`train.csv`, `features.csv`, `stores.csv` from the
  [Walmart Recruiting Store Sales Forecasting](https://www.kaggle.com/c/walmart-recruiting-store-sales-forecasting/data)
  competition) in `app/data/`. It isn't included because Kaggle's rules don't allow sharing it;
- an `app/.env` file with `OPENROUTER_API_KEY=...` and `LLM_MODEL=anthropic/claude-haiku-5.5,free`.

```bash
cd app
python3 -m agents.ingest                    # build the report index from ../sources
python3 -m agents.retrievers                # build the section-based search index
export AGENT_CASE_SET=v4                    # the ML team's final 127 flagged weeks
python3 -m agents.cases_v3                  # read the flagged weeks
python3 -m agents.pipeline_v3 --ranks 1 2 3 # run the agent on these weeks (by ML priority)
python3 -m agents.insights                  # rebuild the app data
```

## 7. Where everything is

**Code (`app/`)**

| File | What it does |
|---|---|
| `dashboard.py` | The Streamlit app |
| `agents/cases_v3.py` | Reads the ML team's flagged weeks |
| `agents/support.py` | Compares each department with other stores and the region |
| `agents/ingest.py` | Turns the reports into a search index (ChromaDB) |
| `agents/retrievers.py` | Searches the reports (7 setups; the best one is the default) |
| `agents/pipeline_v3.py` | The agent: plans the search, gathers evidence, writes the answer |
| `agents/llm.py` | Talks to the LLM and checks that its output is grounded |
| `agents/evaluate.py` | The 7 answer checks |
| `agents/insights.py` | Builds the data the app shows |
| `agents/chat_v3.py` | Answers follow-up questions |
| `agents/preload_answers.py` | Saves agent answers for the app |
| `eval/` | Test questions, search comparison, RAGAS and grading scripts, and all results |

**Data (`app/data/`)**
- `cases_v4/`: the ML team's 127 flagged weeks. Older ML versions are in `cases_v34/`, `ml_v34/` and `ml_v33_complete/`.
- `insights_v4.json`: what the app shows.
- `agent_outputs_*.json`, `preload/`: the agent's saved answers.
- `dept_mapping.csv`, `store_mapping.csv`, `fiscal_calendar.csv`: department names, store regions and Fed districts,
  and Walmart fiscal quarters. Kaggle gives only numbers, so these were worked out from public information and are
  not confirmed by Walmart.

**Everything else**

| Folder | What's in it |
|---|---|
| `sources/` | The 81 public reports the agent searches, and `MANIFEST.csv` with where each came from |
| `docs/` | Project write-ups, the JTA documents, speaker notes, poster material and referenced papers |
| `deck/` | Presentation slides, and the scripts in `builders/` that generate them |
| `demo/` | Demo video script and a QR code for the live app |
| `deploy/` | How to host the app (Streamlit Community Cloud, or Docker on a cloud server) |
| `ui_demo/`, `_old_app_archive/`, `_backup_rules_version/` | Earlier versions of the app, kept for reference |

---

*Student project for IDS 560. Not affiliated with or endorsed by Walmart.*
