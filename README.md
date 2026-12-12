# Forecasting Exception Detection with AI Agents Investigation

**IDS 560 Capstone · Team 2 · University of Illinois Chicago · Fall 2026**
Team: Veronica Dinh, Michaela Dennis, Santhosh Kasam, Labeeb Ahmed · Professor: Fatemeh Sarayloo · Sponsor: Anjali Garg (Walmart)

**Live app:** https://walmart-ai-agents-ids560-uw6wvbfarujhxz5ktc8zwn.streamlit.app/
**Code:** https://github.com/santhoshprathik1530/walmart-ai-agents-ids560

## What this project does

The ML team's model (Extra Trees forecast + per-store MAD thresholds) flags **store-weeks where a Walmart store sold far less
than expected** (127 store-weeks, Jul 20 – Oct 26, 2012, public Kaggle Walmart data). A flag says *something dropped*, but
not *why* or *who should act*.

This repository is the **AI agent and RAG** part. For every flagged department the agent:

1. **Checks where the drop happened**: only this store, across the store's region, or across most Walmart stores,
   using the ML model's own expected sales for all 45 stores.
2. **Looks for a reason in public reports**: Walmart earnings releases and call transcripts, 10-K/10-Q, and the Federal
   Reserve Beige Book for the store's district. A reason counts only if a report line fits the drop. If none does, the
   agent says **"No reason found"** instead of guessing.
3. **Says what to do**: what to check in the store, what to raise with the regional manager, or no action.

The ML model defines the exception; the agent never re-judges a flag. Only Walmart-original and agreed public sources
are used (no third-party sources).

The results are shown in a Streamlit dashboard with four demo sign-ins: a store manager (Store 27), two regional
managers (New York, Texas) and a national analyst. The demo shows 5 stores (19, 24, 27 in New York; 6, 11 in Texas).

## Folder guide

| Folder / file | What is in it |
|---|---|
| `README.md` | This file |
| `CLAUDE.md` | Working notes: project rules from the sponsor and team decisions, kept up to date during the build |
| **`app/`** | **The working system** (details below) |
| `sources/` | The AI agent's knowledge sources: 81 public reports (Walmart releases, call transcripts, 10-K/10-Q, news; Fed Beige Books; NRF; EIA fuel prices) and `MANIFEST.csv` with every source URL |
| `docs/` | Project write-ups: step-by-step findings (`Step1`–`Step6`), design notes, `Phase2_Plan.md`, the JTA documents (`IDS 560 - JTA - ...docx`), speaker notes, poster images and drafts, and `research_paper/` (reference papers) |
| `deck/` | Presentation decks (`.pptx`): final presentation, Walmart stakeholder deck, architecture slides, midterm; `builders/` has the Python scripts that generate them |
| `demo/` | Demo video material: voice-over script (`voiceover/script_read_aloud.txt`) and the QR code to the live app |
| `deploy/` | How to put the app online: Streamlit Community Cloud (`STREAMLIT_CLOUD.md`) or Docker on a free cloud VM (`DEPLOY.md`, `Dockerfile`, setup scripts) |
| `.streamlit/` | Streamlit theme settings |
| `ui_demo/`, `Store_Sales_Assistant_UI_Demo.zip` | An earlier screens-only demo of the dashboard (recorded answers, no backend) |
| `_old_app_archive/`, `_backup_rules_version/` | Earlier versions of the app (first 3-case LangGraph app, rule-based version), kept for reference |

### Inside `app/`

| Path | What is in it |
|---|---|
| `dashboard.py` | **The Streamlit app** (sign-in, store / regional / national home pages, week page with department cards, report quotes, what to check, "Ask the AI agent") |
| `agents/insights.py` | Builds everything the dashboard shows (`data/insights_v4.json`): where each department dropped, the matching report quote (verbatim quote library), and the checks. No LLM needed |
| `agents/ingest.py`, `agents/retrievers.py` | RAG: turn the reports into a search index; 7 retrieval setups (fixed vs section chunks, vector / BM25 / hybrid search, time and Fed-district filters, reranking) |
| `agents/cases_v3.py`, `agents/support.py` | Read the ML team's flagged cases; compare each department with other stores and the region using the ML forecasts |
| `agents/pipeline_v3.py`, `agents/llm.py` | The LLM agent: orchestrator (writes report search questions) → RAG → reasoning (findings, evidence strength, next steps) |
| `agents/evaluate.py` | 7 automatic checks on every agent answer (numbers, quotes, citations, completeness, guardrails, tags, coverage) |
| `agents/chat_v3.py`, `agents/preload_answers.py` | Follow-up questions; saving pre-written answers for the demo |
| `data/cases_v4/` | The ML team's final flagged cases (127 store-weeks) |
| `data/ml_v34/`, `data/ml_v33_complete/`, `data/cases_v34/` | Earlier ML case packages and the per-store forecast file used for store comparisons |
| `data/insights_v4.json` | What the dashboard displays (built by `agents/insights.py`) |
| `data/agent_outputs_*.json`, `data/preload/` | Saved LLM agent answers (Top 20 cases) and their inputs |
| `data/dept_mapping.csv`, `store_mapping.csv`, `fiscal_calendar.csv` | Department names, store regions / Fed districts, Walmart fiscal quarters (publicly inferred, not confirmed by Walmart) |
| `eval/` | Evaluation: golden Q&A set (`golden_qa.json`), RAG comparison (`compare_rag.py`), RAGAS, second grader (Sonnet), agent and chat scoring; all results in `eval/results/` (summary: `rag_metrics_table.csv`) |
| `assets/` | Walmart Spark logo and team cards |
| `vectorstore/variants/` | The section-chunk search index used by the best RAG setup |

## Run the app locally

```bash
cd app
pip install -r requirements.txt
python3 -m streamlit run dashboard.py
```

The dashboard reads only `data/insights_v4.json`, so it needs **no API key and no Kaggle download**.
To rebuild that file: `python3 -m agents.insights`.

To re-run the full LLM agent and RAG evaluation you also need:
- the Kaggle data (`train.csv`, `features.csv`, `stores.csv` from the
  [Walmart Recruiting Store Sales Forecasting](https://www.kaggle.com/c/walmart-recruiting-store-sales-forecasting/data)
  competition) in `app/data/`. Not included, because Kaggle's rules don't allow re-sharing;
- `app/.env` with `OPENROUTER_API_KEY=...` and `LLM_MODEL=anthropic/claude-haiku-5.5,free`.

The commands for that are in `app/README.md`.

## Key results

- **Retrieval:** the best RAG setup finds the right report passage in the top 5 for **88%** of 37 golden questions
  (first version: 35%). Also scored with MRR, nDCG and RAGAS.
- **Agent answers:** the Top 20 cases pass all **7 automatic checks** (20 of 20).
- **Demo (5 stores, 33 flagged weeks):** every Walmart-wide department drop has a report line behind it; every drop
  found only at one store is honestly marked "No reason found" with checks for the store.

*Student project. Not affiliated with or endorsed by Walmart. Department and region names are publicly inferred.*
