#!/usr/bin/env python3
"""Run ResearchMind benchmark tasks against its local FastAPI endpoint.

Outputs raw JSON for reproducibility and a CSV manifest for human evaluation.
This script does not calculate RACE scores or claim citation correctness.
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_QUESTIONS = ROOT / "benchmark" / "questions.json"
DEFAULT_OUTPUT = ROOT / "benchmark" / "outputs"
CSV_FIELDS = [
    "model", "task_id", "question", "status", "http_status", "latency_seconds",
    "from_cache", "report_file", "critic_feedback", "error",
    "race_comprehensiveness", "race_depth", "race_instruction_following",
    "race_readability", "race_overall", "citation_accuracy",
    "effective_citations", "total_citations_checked", "annotator", "notes",
]


def read_questions(path: Path) -> list[dict[str, Any]]:
    with path.open("r", encoding="utf-8") as f:
        raw = json.load(f)
    if not isinstance(raw, list) or not raw:
        raise ValueError("Questions JSON must contain a non-empty array.")
    for i, item in enumerate(raw):
        if not isinstance(item, dict) or not str(item.get("question", "")).strip():
            raise ValueError(f"Question at index {i} is missing a non-empty 'question'.")
        item.setdefault("task_id", f"task_{i + 1:03d}")
    return raw


def post_research(base_url: str, question: str, timeout: int) -> tuple[int, dict[str, Any]]:
    body = json.dumps({
        "topic": question,
        "use_cache": False,
        "template": "academic",
    }).encode("utf-8")
    req = Request(
        base_url.rstrip("/") + "/research",
        data=body,
        headers={"Content-Type": "application/json", "Accept": "application/json"},
        method="POST",
    )
    try:
        with urlopen(req, timeout=timeout) as response:
            status = response.status
            payload = response.read().decode("utf-8")
    except HTTPError as exc:
        status = exc.code
        payload = exc.read().decode("utf-8", errors="replace")
    except (URLError, TimeoutError) as exc:
        raise RuntimeError(f"Could not reach API: {exc}") from exc

    try:
        data = json.loads(payload)
    except json.JSONDecodeError:
        data = {"raw_response": payload}
    if status >= 400:
        raise RuntimeError(f"API returned HTTP {status}: {data}")
    return status, data


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", default=os.getenv("RESEARCHMIND_API", "http://127.0.0.1:8000"))
    parser.add_argument("--questions", type=Path, default=DEFAULT_QUESTIONS)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--timeout", type=int, default=240)
    parser.add_argument("--limit", type=int, default=0, help="Run only the first N tasks (0 = all).")
    parser.add_argument("--delay", type=float, default=1.0, help="Pause between calls to avoid rate limits.")
    args = parser.parse_args()

    tasks = read_questions(args.questions)
    if args.limit > 0:
        tasks = tasks[:args.limit]

    model_name = os.getenv("RESEARCHMIND_MODEL", "openai/gpt-oss-20b")
    run_stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ") + "_" + model_name.replace("/", "-")
    run_dir = args.output_dir / run_stamp
    run_dir.mkdir(parents=True, exist_ok=True)
    rows: list[dict[str, Any]] = []

    print(f"Tasks: {len(tasks)}")
    print(f"API: {args.base_url}")
    print(f"Output: {run_dir}")

    for index, task in enumerate(tasks, start=1):
        task_id = str(task["task_id"])
        question = str(task["question"]).strip()
        print(f"[{index}/{len(tasks)}] {task_id}: {question[:90]}")
        started = time.perf_counter()
        row: dict[str, Any] = {
            "model": model_name,
            "task_id": task_id,
            "question": question,
            "status": "failed",
            "http_status": "",
            "latency_seconds": "",
            "from_cache": "",
            "report_file": "",
            "critic_feedback": "",
            "error": "",
        }
        try:
            http_status, response = post_research(args.base_url, question, args.timeout)
            latency = time.perf_counter() - started
            row.update({
                "status": "success",
                "http_status": http_status,
                "latency_seconds": round(latency, 3),
                "from_cache": response.get("from_cache", False),
                "critic_feedback": response.get("feedback", ""),
            })
            safe_id = "".join(c if c.isalnum() or c in "-_" else "_" for c in task_id)
            report_path = run_dir / f"{safe_id}.json"
            with report_path.open("w", encoding="utf-8") as f:
                json.dump({
                    "task": task,
                    "response": response,
                    "metadata": {
                        "recorded_at_utc": datetime.now(timezone.utc).isoformat(),
                        "latency_seconds": round(latency, 3),
                        "api_url": args.base_url,
                        "model": model_name,
                    },
                }, f, ensure_ascii=False, indent=2)
            row["report_file"] = str(report_path.relative_to(args.output_dir))
        except Exception as exc:  # preserve failures to avoid silent task loss
            row["latency_seconds"] = round(time.perf_counter() - started, 3)
            row["error"] = str(exc)
            print(f"  FAILED: {exc}", file=sys.stderr)
        rows.append(row)
        if index < len(tasks) and args.delay > 0:
            time.sleep(args.delay)

    csv_path = run_dir / "evaluation_manifest.csv"
    with csv_path.open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=CSV_FIELDS, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)

    successes = sum(r["status"] == "success" for r in rows)
    print(f"\nCompleted: {successes}/{len(rows)} successful")
    print(f"Manifest: {csv_path}")
    print("RACE and citation columns are intentionally blank for human/official evaluation.")
    return 0 if successes == len(rows) else 2


if __name__ == "__main__":
    raise SystemExit(main())
