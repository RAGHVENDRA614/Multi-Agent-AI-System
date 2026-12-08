#!/usr/bin/env python3
"""Run identical questions through three ResearchMind comparison modes.

Modes:
1. standard_llm: same configured LLM, no external search.
2. linear_search: Search -> Reader -> Writer, without Critic.
3. full_researchmind: the existing Search -> Reader -> Writer -> Critic pipeline.

Run from repository root. Results are saved locally under benchmark/outputs/.
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

QUESTIONS_PATH = ROOT / "benchmark" / "questions.json"
OUTPUT_ROOT = ROOT / "benchmark" / "outputs"

CSV_FIELDS = [
    "task_id", "category", "mode", "model", "status", "latency_seconds",
    "report_characters", "report_file", "search_characters", "scraped_characters",
    "critic_feedback", "error", "supported_sentences", "total_sentences",
    "valid_citations", "total_citations_checked", "evaluator_notes",
]


def load_questions(path: Path, limit: int) -> list[dict[str, Any]]:
    with path.open("r", encoding="utf-8-sig") as handle:
        questions = json.load(handle)
    if not isinstance(questions, list) or not questions:
        raise ValueError(f"{path} must contain a non-empty JSON array.")
    for index, item in enumerate(questions, start=1):
        if not isinstance(item, dict) or not str(item.get("question", "")).strip():
            raise ValueError(f"Invalid question at index {index}.")
    return questions[:limit] if limit > 0 else questions


def standard_llm(question: str) -> dict[str, Any]:
    from backend.agents import llm

    messages = [
        (
            "system",
            "You are a research assistant. Answer the user's question clearly and accurately. "
            "Do not claim to have searched the web. Do not invent citations or sources. "
            "State uncertainty when needed.",
        ),
        ("human", question),
    ]
    response = llm.invoke(messages)
    report = response.content
    if not isinstance(report, str):
        report = str(report)
    return {"report": report, "search_results": "", "scraped_content": "", "feedback": ""}


def linear_search(question: str) -> dict[str, Any]:
    from backend.agents import (
        build_reader_agent,
        build_search_agent,
        get_writer_chain,
    )

    search_agent = build_search_agent()
    search_response = search_agent.invoke({
        "messages": [("user", f"Find recent, reliable and detailed information about: {question}")]
    })
    search_results = search_response["messages"][-1].content

    reader_agent = build_reader_agent()
    reader_response = reader_agent.invoke({
        "messages": [(
            "user",
            f"Based on the search results about '{question}', select the most relevant URL "
            f"and scrape it for deeper information.\n\nSearch results:\n{search_results[:800]}"
        )]
    })
    scraped_content = reader_response["messages"][-1].content

    combined_research = (
        f"SEARCH RESULTS:\n{search_results}\n\n"
        f"DETAILED SCRAPED CONTENT:\n{scraped_content}"
    )
    report = get_writer_chain("academic").invoke({
        "topic": question,
        "research": combined_research,
    })
    return {
        "report": report,
        "search_results": search_results,
        "scraped_content": scraped_content,
        "feedback": "",
    }


def full_researchmind(question: str) -> dict[str, Any]:
    from backend.pipeline import run_research_pipeline

    result = run_research_pipeline(question, "academic")
    return {
        "report": result.get("report", ""),
        "search_results": result.get("search_results", ""),
        "scraped_content": result.get("scraped_content", ""),
        "feedback": result.get("feedback", ""),
    }


MODES = {
    "standard_llm": standard_llm,
    "linear_search": linear_search,
    "full_researchmind": full_researchmind,
}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--limit", type=int, default=1,
                        help="Number of questions to run (default: 1; use 5 for all pilot questions).")
    parser.add_argument("--questions", type=Path, default=QUESTIONS_PATH)
    parser.add_argument("--output-dir", type=Path, default=OUTPUT_ROOT)
    parser.add_argument("--delay", type=float, default=1.0,
                        help="Pause between model runs to reduce rate-limit pressure.")
    parser.add_argument(
        "--modes",
        nargs="+",
        choices=list(MODES),
        default=list(MODES),
        help="Optional subset of modes to run.",
    )
    args = parser.parse_args()

    questions = load_questions(args.questions, args.limit)
    from backend.agents import MODEL_NAME

    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    run_dir = args.output_dir / f"pilot_{run_id}"
    run_dir.mkdir(parents=True, exist_ok=True)

    rows: list[dict[str, Any]] = []
    total = len(questions) * len(args.modes)
    current = 0
    print(f"Questions: {len(questions)} | Modes: {', '.join(args.modes)}")
    print(f"Model: {MODEL_NAME}")
    print(f"Outputs: {run_dir}")

    for question_data in questions:
        task_id = str(question_data["task_id"])
        question = str(question_data["question"]).strip()
        category = str(question_data.get("category", "Unspecified"))
        for mode in args.modes:
            current += 1
            print(f"\n[{current}/{total}] {task_id} | {mode}")
            started = time.perf_counter()
            row: dict[str, Any] = {
                "task_id": task_id,
                "category": category,
                "mode": mode,
                "model": MODEL_NAME,
                "status": "failed",
                "latency_seconds": "",
                "report_characters": "",
                "report_file": "",
                "search_characters": "",
                "scraped_characters": "",
                "critic_feedback": "",
                "error": "",
                "supported_sentences": "",
                "total_sentences": "",
                "valid_citations": "",
                "total_citations_checked": "",
                "evaluator_notes": "",
            }
            try:
                result = MODES[mode](question)
                latency = round(time.perf_counter() - started, 3)
                report = str(result.get("report", ""))
                safe_id = "".join(ch if ch.isalnum() or ch in "-_" else "_" for ch in task_id)
                report_file = run_dir / f"{safe_id}__{mode}.json"
                payload = {
                    "task": question_data,
                    "mode": mode,
                    "model": MODEL_NAME,
                    "report": report,
                    "search_results": result.get("search_results", ""),
                    "scraped_content": result.get("scraped_content", ""),
                    "critic_feedback": result.get("feedback", ""),
                    "metadata": {
                        "recorded_at_utc": datetime.now(timezone.utc).isoformat(),
                        "latency_seconds": latency,
                        "temperature": 0,
                    },
                }
                report_file.write_text(
                    json.dumps(payload, ensure_ascii=False, indent=2),
                    encoding="utf-8",
                )
                row.update({
                    "status": "success",
                    "latency_seconds": latency,
                    "report_characters": len(report),
                    "report_file": str(report_file.relative_to(args.output_dir)),
                    "search_characters": len(str(result.get("search_results", ""))),
                    "scraped_characters": len(str(result.get("scraped_content", ""))),
                    "critic_feedback": str(result.get("feedback", "")),
                })
                print(f"  SUCCESS | {latency}s | report chars: {len(report)}")
            except Exception as exc:
                row["latency_seconds"] = round(time.perf_counter() - started, 3)
                row["error"] = f"{type(exc).__name__}: {exc}"
                print(f"  FAILED: {row['error']}", file=sys.stderr)
            rows.append(row)
            if current < total and args.delay > 0:
                time.sleep(args.delay)

    csv_path = run_dir / "comparison_manifest.csv"
    with csv_path.open("w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.DictWriter(handle, fieldnames=CSV_FIELDS)
        writer.writeheader()
        writer.writerows(rows)

    successes = sum(row["status"] == "success" for row in rows)
    print(f"\nFinished: {successes}/{total} runs successful.")
    print(f"Manifest: {csv_path}")
    print("Quality/citation evaluation columns remain blank for independent annotation.")
    return 0 if successes == total else 2


if __name__ == "__main__":
    raise SystemExit(main())
