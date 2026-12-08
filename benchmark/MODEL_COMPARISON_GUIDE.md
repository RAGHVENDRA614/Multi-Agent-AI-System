# How to compare ResearchMind models (controlled first experiment)

## What this experiment can claim
This experiment compares the effect of changing the LLM used by the ResearchMind agents. It does not prove that ResearchMind is better than every older AI system. It only supports a claim about the tested models, tasks, settings and evaluation method.

## Models for the first comparison
Use two currently listed Groq production model IDs:
- Baseline: `openai/gpt-oss-20b` (the model already used by this repository).
- Comparison: `openai/gpt-oss-120b`.

Check the provider's live model list before running; model availability can change:
https://console.groq.com/docs/models

## Keep the experiment fair
- Use exactly the same benchmark question file for both model runs.
- Use the same academic report template, temperature (0), search tool, scraper, timeouts and cache setting.
- Keep the model name recorded in every output.
- Run a 1-question smoke test, then 5 pilot questions. Only proceed to 50 if the API budget and outputs are acceptable.
- Important limitation: this current end-to-end pipeline performs live Tavily search and chooses/scrapes a URL. Search results can vary between model runs. For a strict generation-only comparison, save one fixed set of search results and scraped evidence per question, then feed that identical evidence to each model. If you compare full end-to-end runs without freezing evidence, describe it as an end-to-end system comparison and disclose that search evidence may vary.

## PowerShell procedure
Use the separate benchmark worktree/folder, not the original production folder.

Terminal A (backend):
1. Stop the server with Ctrl+C if it is already running.
2. Set model and start the server:

```powershell
$env:RESEARCHMIND_MODEL = "openai/gpt-oss-20b"
uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

Terminal B (runner):
```powershell
python benchmark/run_benchmark.py --limit 1
```

Review the JSON report. If it is valid, run a five-question pilot:
```powershell
python benchmark/run_benchmark.py --limit 5
```

Then stop the backend (Ctrl+C) in Terminal A and restart with the second model:
```powershell
$env:RESEARCHMIND_MODEL = "openai/gpt-oss-120b"
uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

Run the exact same task file and limit in Terminal B:
```powershell
python benchmark/run_benchmark.py --limit 5
```

The runner stores outputs in separate timestamp/model folders and records the model identifier. Do not run two model servers at the same time on the same port.

## How to score the reports
Do not use the Critic Agent's own /10 score as the research-quality benchmark. Two human evaluators should score anonymized reports, without knowing which model wrote each report. Use the same rubric for every output:
- Comprehensiveness: 0–100
- Depth/insight: 0–100
- Instruction following: 0–100
- Readability: 0–100
- Overall: apply the official benchmark's aggregation method; do not invent a formula.

Also measure:
- End-to-end latency in seconds.
- Failed requests / success rate.
- Citation support: manually check whether each cited source actually supports its associated claim. Count supported citations / citations checked × 100, and report sample size.

Calculate the mean score for each model across the same questions. Report the per-question results, mean and standard deviation. A higher mean on one metric does not automatically mean a model is better overall; report trade-offs.

## Embedding model comparison is a separate experiment
The current ResearchMind code uses Tavily web search and scrapes a selected URL. It does not currently have a vector database or embedding-based retriever. Therefore, no embedding model is integrated to compare yet.

To compare embeddings, first add a retrieval corpus and vector search. A reproducible public option is BEIR SciFact: scientific claims are matched to PubMed abstracts with relevance labels. Then compare the same three models on the exact same corpus/chunks and queries:
- `sentence-transformers/all-MiniLM-L6-v2`
- `BAAI/bge-small-en-v1.5`
- `intfloat/e5-base-v2`

For E5, follow its model-card query/passage prefix instructions. Keep chunking, text cleaning, vector normalization, similarity function and top-k fixed. Measure Recall@5, Precision@5, MRR and nDCG@10. Select the embedding model based on the measured retrieval results, not model size or popularity.

SciFact dataset card: https://huggingface.co/datasets/BeIR/scifact

## When can the paper say “ResearchMind is better”?
Only after running the experiments. The defensible form is:
“On [named test set], with [number] questions and [evaluation rubric], ResearchMind obtained [measured result] versus [measured baseline result] for [specific metric].”

Do not write “ResearchMind is better than all existing systems” from one pilot, one question, or the Critic Agent's self-score.
