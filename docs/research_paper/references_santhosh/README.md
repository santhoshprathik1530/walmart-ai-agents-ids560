# Santhosh's reference picks (due Wed Nov 18, 9 PM)

Paper framing: retail exception detection + AI-assisted investigation (not Walmart-only).
The team's starter set already covers anomaly detection (Blázquez-García 2021), retail forecasting (Gur Ali & Pinar 2016)
and LLM-assisted systems (sponsor's 2 ICAI'26 papers + the UIC LLM-agent paper). These picks fill the gaps.

| # | Reference | Fills the gap | Where it goes in the paper |
|---|-----------|---------------|----------------------------|
| 1 | Makridakis, S., Spiliotis, E., & Assimakopoulos, V. (2022). M5 accuracy competition: Results, findings, and conclusions. *International Journal of Forecasting*, 38(4), 1346–1364. https://doi.org/10.1016/j.ijforecast.2021.11.013 | Large-scale retail forecasting + how forecasts are evaluated; Walmart hierarchical store/dept sales, so it shows the problem is general retail | Literature (forecasting & evaluation); Methods (why forecast residuals define an exception); Discussion |
| 2 | Wang, L., Ma, C., Feng, X., et al. (2024). A survey on large language model based autonomous agents. *Frontiers of Computer Science*, 18(6), 186345. https://doi.org/10.1007/s11704-024-40231-1 | Broad Agentic AI literature: what agents can do (profile, memory, planning, action), how they are evaluated, and their limits | Literature (Agentic AI capabilities/benefits/limitations); Discussion (limitations) |
| 3 | Ahmed, T., Ghosh, S., Bansal, C., Zimmermann, T., Zhang, X., & Rajmohan, S. (2023). Recommending root-cause and mitigation steps for cloud incidents using large language models. *ICSE 2023*. arXiv:2301.03797 | Closest prior work to our idea: LLM investigates an already-detected incident and suggests causes + next steps, judged by human owners | Literature (AI-assisted investigation); Discussion (human-in-the-loop, our "possible factors" + next steps) |
| 4 (bonus) | Lewis, P., Perez, E., Piktus, A., et al. (2020). Retrieval-augmented generation for knowledge-intensive NLP tasks. *NeurIPS 2020*. arXiv:2005.11401 | Foundational paper for grounding the agent in outside documents (our approved knowledge sources) | Methods (knowledge sources / retrieval); Results (retrieval Hit@k, faithfulness) |

Note: the M5 PDF here is the authors' 2020 preprint; cite the 2022 IJF version above.
