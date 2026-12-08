# Benchmark runner for ResearchMind

This isolated evaluation harness calls the ResearchMind backend. It does not change the production research pipeline.

## 1. Install and configure
From the repository root:

```powershell
pip install -r backend/requirements.txt
$env:GROQ_API_KEY = "your_groq_key"
$env:TAVILY_API_KEY = "your_tavily_key"
uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

Keep API keys in your local PowerShell session or local ignored `backend/.env`; never commit them. The backend currently uses Groq model `openai/gpt-oss-20b` and Tavily search. Do not paste keys into chat.

## 2. Download the official 50 English tasks
In a second PowerShell terminal, from the repository root:

```powershell
python benchmark/prepare_official_tasks.py
```

The helper downloads the official benchmark task list from the benchmark authors' GitHub repository, selects records with `language: "en"`, checks that the IDs are exactly 51–100, and writes the original prompts to `benchmark/questions.json`. The first 50 tasks (IDs 1–50) are Chinese; the English set is IDs 51–100.

Official task list: https://github.com/Ayanami0730/deep_research_bench/blob/main/data/prompt_data/query.jsonl
Official dataset and generated reports: https://huggingface.co/datasets/muset-ai/DeepResearch-Bench-Dataset
Paper: https://arxiv.org/abs/2506.11763

## 3. Run a pilot before the full evaluation
With the backend still running:

```powershell
python benchmark/run_benchmark.py --limit 1
```

Then inspect the generated JSON report and CSV manifest. If the output is acceptable and the API budget is available, run all 50 tasks:

```powershell
python benchmark/run_benchmark.py
```

The runner sends `use_cache=false` so an earlier report is not silently reused. It saves each raw response as JSON and an `evaluation_manifest.csv` under `benchmark/outputs/<UTC timestamp>/`. Generated outputs are ignored by git.

## 4. Evaluate report quality and citations
The CSV contains blank annotation columns for:
- RACE: comprehensiveness, depth, instruction following, readability and overall score (0–100).
- Citation checks: citations checked, citations supporting their associated claims, citation accuracy and notes.

Use the official RACE rubric/evaluator and preserve the exact scoring configuration. Ideally use independent evaluators and record disagreements. The app's Critic Chain self-score (0–10) is a separate diagnostic only. It is not RACE and must not be substituted for the official quality score.

A URL listed in the report does not automatically count as a valid citation. Verify that the page supports the specific associated claim. Keep a claim-to-source annotation sheet if the report's source list does not map claims to individual URLs.

## 5. Reporting and IRIS comparison
Report task IDs, successful/failed runs, mean/median latency, model identifier, prompt/template, temperature, search settings, run date and evaluation method. Latency is a system-performance measure, not report quality.

IRIS's published comparison used the 50 English DeepResearch-Bench tasks. Use the same task IDs and an explicitly matched evaluator/rubric to make a fair comparison. Do not present manually assigned scores as identical to IRIS's published scores unless the evaluation protocol is matched. Never invent or fill in ResearchMind scores before evaluation.

## Implementation notes
- The research pipeline currently waits 5 seconds between stages. End-to-end measured latency includes these fixed waits.
- Search uses Tavily and the reader scrapes one selected URL, so API availability and webpage accessibility can affect results.
- The Writer asks for a Sources list, but the current architecture does not enforce structured claim-to-source attribution. Report that limitation.
