# Speaker notes: Methodology, Model Building (RAG), Results 2, UI demo

## Slide 6 · Methodology Framework (about 2 min): what each box does

Walk the chart left to right, top to bottom. One or two sentences per box.

### Top row: find the exceptions (machine learning)

1. **Walmart sales.** The input: weekly sales for every store and department, with markdowns, holidays and economic
   indicators.
2. **Feature engineering (code).** Turns raw weekly sales into signals a model can learn from: past sales (lags), moving
   averages, the calendar and holidays, and store attributes.
3. **Extra Trees forecast (ML model).** Predicts what each department *should* have sold that week. The gap between
   actual and expected sales is what we look at next.
4. **Global MAD flag (ML model).** Decides which gaps are unusual. It uses the median absolute deviation, which isn't
   pulled around by a few extreme weeks, and flags departments that fell well below forecast. Department flags are then
   rolled up to the store-week.
5. **127 flagged store-weeks.** The output of the ML side: a ranked work queue, biggest shortfall first. From here on,
   the flag is fixed. The agent never re-judges it; it only looks for evidence that explains it.

### Middle: investigate each exception (AI agent)

6. **Orchestrator (LLM).** The planner. It reads one flagged case, picks the departments with the largest gaps to focus
   on, and decides two things: which data checks to run, and what to search for in the reports.
7. **Evidence (code).** Runs the checks with plain code, no AI, so the numbers are exact. For the focus departments it
   asks: did the same department fall at other stores? In the same region? Did this store's other departments fall?
   How did Walmart do overall that week? Its answers become the *facts*.
8. **Sales + forecasts.** The data the evidence step reads: the ML model's own forecasts for all stores and departments,
   so every comparison uses the same yardstick as the flag.
9. **RAG search.** Finds the report passages that are relevant to the case.
   - It splits reports by their own sections.
   - It searches by meaning and by keywords together (hybrid search).
   - It keeps only reports from around that week and from the store's Fed district.

   Its results are the *quotes*.
10. **Vector DB.** The knowledge base the search runs on: Walmart earnings releases, call transcripts and filings, Fed
    Beige Books, and NRF and EIA reports, stored as embeddings (ChromaDB) plus a keyword index (BM25).
11. **Reasoning (LLM).** Writes the answer from only the facts and the quotes it was handed, with no outside knowledge.
    Its output:
    - the possible factors, each tagged with where it came from;
    - what each department's evidence shows;
    - what it could not find;
    - next steps for the store;
    - how strong the evidence is overall.

### Bottom: trust and decision

12. **7 automatic checks (code).** Before anyone sees the answer, code verifies it:
    - the numbers match the evidence;
    - quotes are word for word;
    - every finding cites evidence and is tagged;
    - the answer is complete;
    - it covers the largest flagged department;
    - the guardrails hold, for example no claim that a markdown caused the drop and no doubt cast on the ML flag.

    Any failure marks the answer "needs a check".
13. **Streamlit dashboard.** Where the analyst works: the ranked list, then for each week the possible factors, the
    sources behind them, what to check, and a follow-up chat.
14. **Store analyst decides (people).** The human makes the call: confirm or dismiss. The system supports the decision;
    it doesn't make it.
15. **Follow-up loop (purple line).** When the analyst asks a question in the chat, it goes back through the same steps:
    look up the data, search the reports, answer, check.

**One-line summary:** "The ML model finds *what* is unusual, the agent gathers evidence for *why*, and a person decides."

## Slide 7 · Model Building, RAG part only (about 45 s)

- "We compared 7 ways to set up retrieval, changing two things: how reports are cut into chunks, and how we search them.
  We scored each on 37 test questions where we knew the right passage."
- "**Chunking.** Fixed-size chunks cut sentences and topics in half. Section-aware chunks follow the report's own
  sections, so each passage is about one thing. This was the biggest gain."
- "**Search.** Vector search matches meaning, and BM25 matches exact words like store names or 'Beige Book'. Hybrid search
  uses both."
- "**Filter.** Limiting results to the right weeks and Fed district stops the agent from quoting a report about another
  time or region."
- "**Result.** The selected setup puts the right passage in the top 5 88% of the time, up from 21% for our first version.
  A reranker added no accuracy and was about 6 times slower, so we left it out."

## Slide 9 · Results, page 2 (about 1 min)

- **Top left: agent answers on the Top 20.** "This box measures whether the agent's answers are trustworthy. Every answer
  passed all 7 checks, and answers took about 24 seconds each. Almost all of them, 19 of 20, are backed by a Walmart or Fed
  report. The bar shows how strong the evidence was."
- **Top right: RAGAS.** "This box measures the retrieval layer against our first version. Context recall asks whether
  we found the information needed; it went from 0.46 to 0.90. Answer correctness also doubled."
- **Bottom: where the findings come from.** "This shows what the agent relies on. Most support comes from sales
  comparisons across stores, regions and departments. The reports add context to about 1 in 5 findings. So the agent is
  grounded in data first, with reports as support."

## Slide 10 · UI demo (2 min): explain what each part is for

Open the live link before you start, so the app is awake. Use a full-width browser window.

| Time | Show | Say |
|---|---|---|
| 0:00–0:15 | Home page, top tiles | "This is the analyst's starting point. The tiles give the size of the problem: how much sales fell below forecast, how many store-weeks the ML model flagged, and how many the agent has already investigated." |
| 0:15–0:35 | Filters, then the list | "The filters narrow the queue by store, region, week or category. The list is the ML model's priority order. Each row tells you where to look first: the biggest department gap, the dollar gap, how strong the evidence is, and how many other stores were flagged the same week." |
| 0:35–0:50 | Open the #1 case; point at the header strip | "Opening a week, the top strip is the summary: where and when, how far below forecast, how many departments, and the markdowns that week." |
| 0:50–1:00 | The answer line | "Below it is the agent's answer in one sentence, with the full summary one click away." |
| 1:00–1:20 | The two columns | "The findings are split the way our problem is framed. **Wider market** holds what other stores and the reports show: things the store didn't cause. **This store** holds what looks specific to this store, which is where an operational check makes sense." |
| 1:20–1:35 | **What to check first**; tick one box | "On the right is the action list. The most specific checks come first, and the analyst ticks them off as they go." |
| 1:35–1:50 | Evidence tabs | "At the bottom, every claim is traceable: the department gaps, the same department at every store, the exact report passages used, and how the agent worked, including its 7 checks." |
| 1:50–2:00 | Click **Next ›** | "Next moves the analyst to the next exception, so the whole queue can be worked through without going back." |

**Do not type in "Ask a question".** The chat needs the OpenRouter credit, which is used up, so it won't answer live.
