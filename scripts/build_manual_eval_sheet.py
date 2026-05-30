"""Build a manual evaluation CSV for model output rows."""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
PROCESSED = ROOT / "data" / "processed"

FIELDS = [
    "run_id",
    "sample_id",
    "case_id",
    "question_type",
    "method",
    "model",
    "question",
    "gold_answer",
    "answer",
    "retrieved_laws",
    "correctness",
    "groundedness",
    "hallucination",
    "amount_accuracy",
    "citation_presence",
    "citation_source_validity",
    "citation_applicability",
    "citation_accuracy",
    "citation_decision_quality",
    "citation_error_type",
    "citation_notes",
    "notes",
]


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    with path.open("r", encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def load_samples(path: Path) -> dict[str, dict[str, Any]]:
    return {row["sample_id"]: row for row in read_jsonl(path)}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--outputs", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--samples", type=Path, default=PROCESSED / "test_samples_reviewed_keep_v3.jsonl")
    parser.add_argument("--inputs", type=Path, default=PROCESSED / "experiment_inputs_reviewed_keep_v3_rag_conservative.jsonl")
    args = parser.parse_args()

    output_rows = read_jsonl(args.outputs)
    if not output_rows:
        output_rows = read_jsonl(args.inputs)
    samples = load_samples(args.samples)

    rows: list[dict[str, str]] = []
    for row in output_rows:
        sample = samples.get(row.get("sample_id", ""), {})
        retrieved_laws = row.get("retrieved_laws", [])
        rows.append(
            {
                "run_id": str(row.get("run_id", "")),
                "sample_id": str(row.get("sample_id", "")),
                "case_id": str(row.get("case_id", "")),
                "question_type": str(row.get("question_type", "")),
                "method": str(row.get("method", "")),
                "model": str(row.get("model", "")),
                "question": str(row.get("question") or sample.get("question", "")),
                "gold_answer": str(row.get("gold_answer") or sample.get("gold_answer", "")),
                "answer": str(row.get("answer", "")),
                "retrieved_laws": json.dumps(retrieved_laws, ensure_ascii=False),
                "correctness": "",
                "groundedness": "",
                "hallucination": "",
                "amount_accuracy": "",
                "citation_presence": "",
                "citation_source_validity": "",
                "citation_applicability": "",
                "citation_accuracy": "",
                "citation_decision_quality": "",
                "citation_error_type": "",
                "citation_notes": "",
                "notes": "",
            }
        )

    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)

    print(
        json.dumps(
            {
                "rows": len(rows),
                "used_outputs": bool(read_jsonl(args.outputs)),
                "output": str(args.output.resolve().relative_to(ROOT)),
            },
            ensure_ascii=False,
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
