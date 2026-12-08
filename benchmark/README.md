# Benchmark runner for ResearchMind

## 1. Start the backend
From the repository root, install the existing backend requirements and set the environment variables locally:
- `GROQ_API_KEY`
- `TAVILY_API_KEY`

Do not commit `.env` or API keys.

Run:
```powershell
uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

The current backend imports the agents at startup, so valid API keys are needed before starting the server.

## 2. Prepare the official task set
Edit `benchmark/questions.json` and insert the exact official DeepResearch-Bench task IDs and English prompts you are licensed to use. Keep the original benchmark task text unchanged. The current included entry is only a demo placeholder, not an official task.

## 3. Run
From the repository root:
```powershell
python benchmark/run_benchmark.py --base-url http://127.0.0.1:8000
```

For a smoke test:
```powershell
python benchmark/run_benchmark.py --limit 1
```

The runner forces `use_cache=false`, saves each full API response as JSON and creates `evaluation_manifest.csv`. Generated outputs are ignored by git.

## 4. Evaluate
Use the CSV columns to record RACE dimensions (0-100) under the benchmark's official rubric, ideally with independent annotators and adjudication. Treat the critic's self-score as a separate diagnostic only.

For citations, create claim/citation-level annotations: total checked citations, citations that verifiably support the associated claim, and any broken/unverifiable links. A source URL list alone cannot establish claim support.

## 5. Reporting
Report task coverage, successful/failed runs, mean/median latency, model and API settings, date, prompt/template version, and RACE/FACT method. Do not call latency a quality score. Do not label RACE as ordinary model accuracy.

Do not place manually assigned scores beside IRIS's published values without stating the difference in evaluation protocol. The IRIS comparison is meaningful only when the same task subset, rubric, language, and evaluator procedure are used.
