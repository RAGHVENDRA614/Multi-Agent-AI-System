# Benchmark runner for ResearchMind

This is an isolated evaluation harness for the ResearchMind backend. It does not change the production research pipeline.

## 1. Install and configure
From the repository root:

```powershell
pip install -r backend/requirements.txt
$env:GROQ_API_KEY = "your_groq_key"
$env:TAVILY_API_KEY = "your_tavily_key"
uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

Keep API keys in your local PowerShell session or local ignored `backend/.env`; never commit them. The backend's agents use Groq model `openai/gpt-oss-20b` and Tavily search. Do not paste keys into chat.

## 2. Download the official English task subset
In a second PowerShell terminal, from the repository root:

```powershell
python benchmark/prepare_official_tasks.py
```

The helper downloads the official DeepResearch-Bench generated-report JSONL, extracts only the English prompts, checks that exactly 50 were found, and writes them to `benchmark/questions.json`. The current checked-in `questions.json` contains one clearly marked demo task; it is not a benchmark result or an official task.

Dataset: https://huggingface.co/datasets/muset-ai/DeepResearch-Bench-Dataset
Paper: https://arxiv.org/abs/2506.11763
The dataset card lists the release under Apache-2.0 and describes 100 tasks (50 English, 50 Chinese).

## 3. Run the benchmark
With the backend still running:

```powershell
python benchmark/run_benchmark.py --base-url http://127.0.0.1:8000
```

For a one-question smoke test:
```powershell
python benchmark/run_benchmark.py --limit 1
```

The runner sends `use_cache=false` so an earlier report is not silently reused. It saves each raw response as JSON and an `evaluation_manifest.csv` under `benchmark/outputs/<UTC timestamp>/`. Generated outputs are ignored by git.

## 4. Human evaluation
The CSV contains blank annotation columns for:
- RACE: comprehensiveness, depth, instruction following, readability and overall score (0-100).
- Citation checks: citations checked, citations supporting their associated claims, citation accuracy and notes.

Use the official rubric and evaluation procedure; ideally have two independent evaluators and resolve disagreements. The app's Critic Chain self-score (0-10) is a separate diagnostic only. It is not RACE and must not be substituted for human/official RACE scores.

A URL listed in the report does not automatically count as a valid citation. Open the source and verify that it supports the specific claim. Keep a claim-to-source annotation sheet if the report's source list does not map claims to individual URLs.

## 5. Reporting and IRIS comparison
Report task IDs, number of successful runs, failed runs, mean/median latency, model identifier, prompt/template, temperature, search settings, run date and evaluation method. Latency is a system-performance measure, not report quality.

IRIS's published RACE table used the 50 English tasks. To compare fairly, use exactly those English prompts and the same RACE rubric/protocol. Do not present manually assigned scores as directly equivalent to IRIS published scores unless evaluator setup and scoring protocol match. Never invent or fill in ResearchMind scores before evaluation.

## Implementation notes
- The research pipeline currently waits 5 seconds between stages. End-to-end measured latency includes these fixed waits.
- Search uses Tavily and the reader scrapes one selected URL, so API availability and web-page accessibility can affect results.
- The Writer asks for a Sources list, but the current architecture does not enforce structured claim-to-source attribution. Report that limitation in the paper.
