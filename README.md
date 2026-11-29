# Walmart AI Agents & Exception Detection (IDS 560, Team 2)

The ML model (Extra Trees forecast + Global MAD threshold, with Isolation Forest A/B as supporting signals; the v4 package)
flags 127 store-weeks (Jul 20 - Oct 26, 2012) where departments sold below its forecast, ranked by the net modeled gap.
This repository is the **AI agent and RAG** part: for each flag, the agent looks for evidence that supports it, in the
sales data and in public Walmart and Federal Reserve reports, and shows it to a store manager or analyst in a Streamlit
dashboard. The ML model defines the exception; the agent never re-judges it. The agent's saved answers cover the Top 20
(20 of 20 pass all 7 checks); ranks 21-127 show "Not run yet" and can be run live from the dashboard.

For each flagged store-week the agent checks:
- **Walmart overall that week**: all 45 stores against the ML forecast
- **The same department at every store**, and at the stores in the same region
- **The store's other departments** that week
- **Outside factors**: holiday, fuel price, temperature, unemployment, markdowns (store-level)
- **Reports**: Walmart earnings releases, call transcripts, 10-K / 10-Q, news releases, Fed Beige Books, NRF, EIA,
  searched for the same weeks and the store's Fed district (RAG setup E)

Then an LLM (Claude Haiku 5.5) writes the findings, each tagged with where it comes from, and 7 code checks test every
answer (numbers, quotes, citations, completeness, guardrails, tags, coverage) before it is shown.

## Folders
| Folder | What is in it |
|---|---|
| `app/` | the live system: `dashboard.py`, `agents/` (pipeline, RAG, evidence, checks, chat), `eval/` (golden Q&A, RAG comparison, RAGAS, graders), `data/` (ML case files v4 in `cases_v4/`, older v3.4 in `cases_v34/`, mapping tables, agent outputs). `app/README.md` has the details |
| `deploy/` | Docker deploy kit for the Oracle Cloud free VM: `make_bundle.sh` (Mac), `setup_vm.sh` (VM), `DEPLOY.md` |
| `sources/` | the AI agent knowledge sources (68 public reports) and `MANIFEST.csv` with every URL |
| `docs/` | step-by-step write-ups (findings, golden Q&A, RAG comparison, agent run, dashboard, v3.4 switch) and the JTA |
| `deck/` | presentation decks and the scripts that build them |
| `_old_app_archive/`, `_backup_rules_version/`, `ui_demo/` | earlier versions, kept for reference |

## Run it
```bash
cd app
pip install -r requirements.txt
# 1. Kaggle data (not included: Kaggle's rules don't allow re-sharing). From
#    https://www.kaggle.com/c/walmart-recruiting-store-sales-forecasting/data put train.csv, features.csv, stores.csv in app/data/
# 2. LLM key: create app/.env with
#    OPENROUTER_API_KEY=...
#    LLM_MODEL=anthropic/claude-haiku-5.5,free
python3 -m agents.ingest            # builds the report index (a few minutes)
python3 -m agents.retrievers        # builds the section-aware index the agent searches (setup E)
export AGENT_CASE_SET=v4            # the ML model's final package (127 store-weeks); the default is the older v3.4 set
python3 -m agents.cases_v3          # reads the 127 v4 cases -> data/triage_v3_*_v4.csv
python3 -m agents.pipeline_v3 --ranks $(seq 1 20)   # Top 20 (saved answers are already in data/agent_outputs_v3_v4.json)
python3 -m streamlit run dashboard.py   # the dashboard sets AGENT_CASE_SET=v4 itself
```

To put it online on the Oracle Cloud free VM, see `deploy/DEPLOY.md`.

## Evaluation (app/eval)
- **RAG setups**: 7 setups (fixed vs section-aware chunks; vector, BM25, hybrid search; time + district filter; reranker)
  on 37 golden report questions: Hit@1, Hit@5, MRR, nDCG, RAGAS (faithfulness, answer relevancy, context precision,
  context recall, answer correctness), and answers graded by Haiku and by Sonnet. Winner: setup E (section chunks + hybrid
  search + time/district filter), right passage in the top 5 for 88% of questions vs 35% for the first version.
- **Agent**: 7 code checks on every answer. v4 Top 20 (Claude Haiku 5.5, Nov 2, 2026): 20 of 20 passed, evidence
  14 Strong / 6 Some, about 24 s per case. Earlier v3.4 run: 39 of 40 passed. Chat tested on 20 golden case questions.
- **People**: two teammates blind-label 10 cases (`app/eval/labels_sheet.csv`).

Department and region names are publicly inferred, not confirmed by Walmart. Reports describe Walmart or a Fed district as
a whole, never one store. This is a class project, not affiliated with Walmart.
