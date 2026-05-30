"""Summarize the amount-focused revised manual evaluation CSV."""

from __future__ import annotations

import argparse
import csv
import json
from collections import Counter, defaultdict
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
EXPERIMENTS = ROOT / "experiments"

METRICS = [
    "revised_correctness",
    "amount_revised_accuracy",
    "amount_core_correct",
    "amount_flow_correct",
    "revised_groundedness",
    "revised_hallucination",
]


def norm(value: object) -> str:
    return str(value or "").strip()


def metric_summary(rows: list[dict[str, str]], field: str) -> dict[str, object]:
    values = [norm(row.get(field)) for row in rows]
    scored = [value for value in values if value != "" and value.upper() != "NA"]
    positive = sum(1 for value in scored if value == "1")
    return {
        "n": len(scored),
        "positive": positive,
        "rate": round(positive / len(scored), 4) if scored else None,
        "missing": sum(1 for value in values if value == ""),
        "na": sum(1 for value in values if value.upper() == "NA"),
    }


def summarize_group(rows: list[dict[str, str]]) -> dict[str, object]:
    summary: dict[str, object] = {"n": len(rows)}
    for metric in METRICS:
        summary[metric] = metric_summary(rows, metric)
    summary["amount_secondary_covered_count"] = dict(
        Counter(norm(row.get("amount_secondary_covered")) or "blank" for row in rows)
    )
    return summary


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--input",
        type=Path,
        default=EXPERIMENTS / "manual_eval_amount_focused_qwen3_32b_v3.csv",
    )
    parser.add_argument(
        "--json-output",
        type=Path,
        default=EXPERIMENTS / "manual_eval_amount_focused_summary_qwen3_32b_v3.json",
    )
    args = parser.parse_args()

    rows = read_csv(args.input)
    by_method: dict[str, list[dict[str, str]]] = defaultdict(list)
    for row in rows:
        by_method[norm(row.get("method")) or "unknown"].append(row)

    summary = {
        "input": str(args.input.resolve().relative_to(ROOT)),
        "overall": summarize_group(rows),
        "by_method": {key: summarize_group(value) for key, value in sorted(by_method.items())},
        "comparison_baselines": {
            "direct_amount_revised": {"correct": 6, "total": 16, "rate": 0.375},
            "cot_amount_revised": {"correct": 7, "total": 16, "rate": 0.4375},
            "rag_amount_revised": {"correct": 5, "total": 16, "rate": 0.3125},
        },
        "paper_decision_threshold": {
            "minimum_correct_for_prompt_ablation": 9,
            "total": 16,
        },
    }

    args.json_output.parent.mkdir(parents=True, exist_ok=True)
    with args.json_output.open("w", encoding="utf-8", newline="\n") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)

    print(
        json.dumps(
            {
                "rows": len(rows),
                "json_output": str(args.json_output.resolve().relative_to(ROOT)),
                "amount_revised_accuracy": summary["overall"]["amount_revised_accuracy"],
                "revised_correctness": summary["overall"]["revised_correctness"],
            },
            ensure_ascii=False,
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
