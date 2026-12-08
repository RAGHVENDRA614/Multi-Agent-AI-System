#!/usr/bin/env python3
"""Download the official DeepResearch-Bench report JSONL and extract English prompts.

The report file contains generated answers plus task prompts. Only the prompt and task ID
are written to benchmark/questions.json; generated reference reports are not copied.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from urllib.request import Request, urlopen

SOURCE_URL = (
    "https://huggingface.co/datasets/muset-ai/DeepResearch-Bench-Dataset/"
    "resolve/main/generated_reports/gemini-2.5-pro-deepresearch.jsonl?download=true"
)
OUTPUT = Path(__file__).resolve().parent / "questions.json"
CJK_RE = re.compile(r"[\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff]")


def main() -> int:
    request = Request(SOURCE_URL, headers={"User-Agent": "ResearchMind-Benchmark/1.0"})
    try:
        with urlopen(request, timeout=90) as response:
            raw = response.read().decode("utf-8")
    except Exception as exc:
        print(f"Dataset download failed: {exc}", file=sys.stderr)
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

        prompt = str(record.get("prompt", "")).strip()
        if not prompt:
            continue
        if CJK_RE.search(prompt):
            continue

        english_tasks.append({
            "task_id": f"deepresearch_bench_{record.get('id', len(english_tasks) + 1):03}",
            "question": prompt,
            "source_dataset": "muset-ai/DeepResearch-Bench-Dataset",
            "source_record_id": record.get("id"),
        })

    if len(english_tasks) != 50:
        print(
            f"Expected 50 English prompts, found {len(english_tasks)}. "
            "No output file was written; inspect the upstream dataset format/version.",
            file=sys.stderr,
        )
        return 2

    OUTPUT.write_text(json.dumps(english_tasks, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Saved {len(english_tasks)} English tasks to {OUTPUT}")
    print("Review the prompts and cite DeepResearch-Bench in any resulting paper.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
