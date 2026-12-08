#!/usr/bin/env python3
"""Fetch the official DeepResearch-Bench task list and write its 50 English prompts.

The upstream file contains task IDs, topic labels, language labels, and prompts.
Only the English prompts and source IDs are written to benchmark/questions.json.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path
from urllib.request import Request, urlopen

SOURCE_URL = (
    "https://raw.githubusercontent.com/Ayanami0730/deep_research_bench/"
    "main/data/prompt_data/query.jsonl"
)
OUTPUT = Path(__file__).resolve().parent / "questions.json"


def main() -> int:
    request = Request(SOURCE_URL, headers={"User-Agent": "ResearchMind-Benchmark/1.0"})
    try:
        with urlopen(request, timeout=60) as response:
            raw = response.read().decode("utf-8")
    except Exception as exc:
        print(f"Official task-list download failed: {exc}", file=sys.stderr)
        return 1

    english_tasks = []
    for line_number, line in enumerate(raw.splitlines(), start=1):
        if not line.strip():
            continue
        try:
            record = json.loads(line)
        except json.JSONDecodeError as exc:
            print(f"Invalid JSONL at line {line_number}: {exc}", file=sys.stderr)
            return 1

        if str(record.get("language", "")).lower() != "en":
            continue

        task_id = record.get("id")
        prompt = str(record.get("prompt", "")).strip()
        if task_id is None or not prompt:
            print(f"English record at line {line_number} is missing id or prompt.", file=sys.stderr)
            return 1

        english_tasks.append({
            "task_id": f"deepresearch_bench_{int(task_id):03}",
            "question": prompt,
            "topic": record.get("topic", ""),
            "source_dataset": "DeepResearch-Bench",
            "source_record_id": int(task_id),
            "source_language": "en",
        })

    source_ids = [item["source_record_id"] for item in english_tasks]
    if len(english_tasks) != 50 or source_ids != list(range(51, 101)):
        print(
            "Expected exactly the 50 official English tasks (IDs 51–100); "
            f"found {len(english_tasks)} tasks with IDs {source_ids[:5]}...{source_ids[-5:] if source_ids else []}. "
            "No output file was written.",
            file=sys.stderr,
        )
        return 2

    OUTPUT.write_text(json.dumps(english_tasks, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Saved {len(english_tasks)} official English tasks (IDs 51–100) to {OUTPUT}")
    print("The task wording and IDs are preserved from the official benchmark task list.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
