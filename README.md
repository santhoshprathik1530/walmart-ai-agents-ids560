# Forecasting Exception Detection with AI Agents Investigation

IDS 560 Capstone, Team 2, University of Illinois Chicago (Fall 2026)

- **Team:** Veronica Dinh, Michaela Dennis, Santhosh Kasam, Labeeb Ahmed
- **Professor:** Fatemeh Sarayloo
- **Sponsor:** Anjali Garg, Walmart
- **Try the app:** https://walmart-ai-agents-ids560-uw6wvbfarujhxz5ktc8zwn.streamlit.app/

## The problem

Our ML team built a model that predicts weekly sales for every Walmart store and department, and flags the weeks
where a store sold a lot less than expected. We used the public Kaggle Walmart dataset (45 stores, 2010–2012), and the
model flagged 127 store-weeks between July and October 2012.

A flag tells you *that* sales dropped. It doesn't tell you *why*, or *who should do something about it*. A store
manager isn't going to read earnings call transcripts and Federal Reserve reports to find out.

## What we built

An AI agent that looks at each flagged week and answers three questions for every department that dropped:

1. **Where did it drop?** Only at this store, across the region (for example, all New York stores), or across
   most of Walmart? We answer this by comparing the store with the other 44 stores, using the ML model's own
   expected sales.
2. **Why did it drop?** The agent searches Walmart's earnings releases and call transcripts and the Federal Reserve's
   Beige Book for that time. It only gives a reason if a report actually explains the drop. If nothing fits, it says
   **"No reason found"** instead of making something up.
3. **What should happen next?** A drop only at one store means checking things in the store. A regional drop goes
   to the regional manager. A Walmart-wide drop needs no action from the store.

Two rules we kept throughout: the ML model decides what counts as a flag (the agent never second-guesses it), and the
agent only uses Walmart's own reports and the public sources our sponsor approved.

Everything is shown in a Streamlit app. You pick who you are when you sign in: the Store 27 manager, the New York or
Texas regional manager, or a national analyst. Each person sees only their own stores. The demo covers five stores:
19, 24 and 27 in New York, and 6 and 11 in Texas.

## What's in this folder

**The app**
- `app/`: the working system. Everything you need to run the dashboard is here (more detail below).
- `.streamlit/`: the app's colour theme.

**The agent's knowledge**
- `sources/`: the 81 public reports the agent searches (Walmart earnings releases, call transcripts, 10-K and 10-Q
  filings, Fed Beige Books, NRF and EIA fuel prices). `MANIFEST.csv` lists where each one came from.

**Write-ups and presentations**
- `docs/`: our step-by-step notes (`Step1` to `Step6`), design notes, the project plan, the JTA documents, speaker
  notes, poster drafts, and the papers we referenced (`research_paper/`).
- `deck/`: our slide decks: the final presentation, the Walmart stakeholder deck, and the architecture and midterm
  slides. The scripts in `deck/builders/` build them.
- `demo/`: the script for our demo video and a QR code that opens the live app.

**Putting it online**
- `deploy/`: how we host the app on Streamlit Community Cloud (`STREAMLIT_CLOUD.md`), plus a Docker setup for a
  cloud server (`DEPLOY.md`).

**Older versions, kept for reference**
- `ui_demo/` and `Store_Sales_Assistant_UI_Demo.zip`: an early screens-only version of the dashboard.
- `_old_app_archive/` and `_backup_rules_version/`: our first two versions of the app.

**Notes**
- `CLAUDE.md`: our running notes on the project rules and the decisions we made along the way.

### A closer look at `app/`

**The dashboard**
- `dashboard.py`: the Streamlit app.
- `agents/insights.py`: prepares everything the dashboard shows and saves it to `data/insights_v4.json`. It works
  out where each department dropped, matches it with a report quote, and writes the things to check.

**The AI agent and search (RAG)**
- `agents/ingest.py` and `agents/retrievers.py`: turn the reports into a searchable index. We tried 7 different
  search setups and kept the best one.
- `agents/cases_v3.py` and `agents/support.py`: read the ML team's flagged weeks and compare each department with
  the other stores.
- `agents/pipeline_v3.py` and `agents/llm.py`: the agent itself. It decides what to search for, reads what comes
  back, and writes its findings.
- `agents/evaluate.py`: 7 automatic checks on every answer, for example that every number matches the data and
  every quote is word for word.
- `agents/chat_v3.py` and `agents/preload_answers.py`: follow-up questions, and saving answers ahead of time for
  the demo.

**Data**
- `data/cases_v4/`: the ML team's final 127 flagged weeks.
- `data/ml_v34/`, `data/ml_v33_complete/`, `data/cases_v34/`: earlier ML results, and the file with expected sales
  for every store that we use for the comparisons.
- `data/agent_outputs_*.json` and `data/preload/`: saved answers from the AI agent.
- `data/dept_mapping.csv`, `data/store_mapping.csv`, `data/fiscal_calendar.csv`: department names, store regions,
  and Walmart's fiscal quarters. The Kaggle data only has numbers, so we worked these out from public information;
  Walmart hasn't confirmed them.

**Testing**
- `eval/`: how we tested the agent: a set of questions with known answers (`golden_qa.json`), the comparison of
  the 7 search setups, and the scores. All results are in `eval/results/`; `rag_metrics_table.csv` is the summary.

**Other**
- `assets/`: the Walmart Spark logo and our team cards.
- `vectorstore/variants/`: the search index used by the best setup.

## How to run it

```bash
cd app
pip install -r requirements.txt
python3 -m streamlit run dashboard.py
```

That's all you need for the dashboard. It runs from saved results, so there's no API key or data download.

If you want to re-run the AI agent from scratch, you'll also need:
- the Kaggle data (`train.csv`, `features.csv`, `stores.csv` from the
  [Walmart Recruiting Store Sales Forecasting](https://www.kaggle.com/c/walmart-recruiting-store-sales-forecasting/data)
  competition) in `app/data/`. We can't include it, because Kaggle's rules don't allow sharing it;
- an `app/.env` file with `OPENROUTER_API_KEY=...` and `LLM_MODEL=anthropic/claude-haiku-5.5,free`.

The full commands are in `app/README.md`.

## How well it works

- **Finding the right report:** for 88% of our 37 test questions, the right passage was in the top 5 search results.
  Our first version managed 35%.
- **Answer quality:** all 20 of the saved AI agent answers passed every one of the 7 automatic checks.
- **In the demo:** every drop that happened across Walmart is backed by a line from a Walmart or Fed report. Every
  drop that happened at only one store is marked "No reason found", with a list of things to check in the store.

---

This is a student project. It isn't affiliated with or endorsed by Walmart.
