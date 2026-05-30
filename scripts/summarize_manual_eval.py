"""Summarize manual evaluation CSV files."""

from __future__ import annotations

import argparse
import csv
import json
from collections import Counter, defaultdict
from pathlib import Path
from typing import Iterable


ROOT = Path(__file__).resolve().parents[1]

METRICS = [
    "correctness",
    "groundedness",
    "amount_accuracy",
    "citation_presence",
    "citation_source_validity",
    "citation_applicability",
    "citation_accuracy",
    "citation_decision_quality",
]


def norm(value: object) -> str:
    return str(value or "").strip()


def is_positive(value: str) -> bool:
    return value == "1"


def is_na(value: str) -> bool:
    return value.upper() == "NA"


def metric_summary(rows: Iterable[dict[str, str]], field: str) -> dict[str, object]:
    values = [norm(row.get(field)) for row in rows]
    scored = [value for value in values if value != "" and not is_na(value)]
    positive = sum(1 for value in scored if is_positive(value))
    return {
        "n": len(scored),
        "positive": positive,
        "rate": round(positive / len(scored), 4) if scored else None,
        "missing": sum(1 for value in values if value == ""),
        "na": sum(1 for value in values if is_na(value)),
    }


def summarize_group(rows: list[dict[str, str]]) -> dict[str, object]:
    result = {"n": len(rows)}
    for metric in METRICS:
        result[metric] = metric_summary(rows, metric)
    over_citation = [
        row
        for row in rows
        if "over_citation" in norm(row.get("citation_error_type")).lower()
    ]
    result["over_citation_rate"] = {
        "n": len(rows),
        "positive": len(over_citation),
        "rate": round(len(over_citation) / len(rows), 4) if rows else None,
    }
    result["citation_error_type_count"] = dict(Counter(norm(row.get("citation_error_type")) or "blank" for row in rows))
    return result


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def write_flat_csv(path: Path, summary: dict[str, object]) -> None:
    rows = []
    for group_name in ("overall", "by_method", "by_question_type"):
        group_value = summary[group_name]
        if group_name == "overall":
            items = [("overall", group_value)]
        else:
            items = sorted(group_value.items())
        for label, data in items:
            flat = {"group": group_name, "label": label, "n": data["n"]}
            for metric in METRICS:
                metric_data = data[metric]
                flat[f"{metric}_n"] = metric_data["n"]
                flat[f"{metric}_positive"] = metric_data["positive"]
                flat[f"{metric}_rate"] = metric_data["rate"]
                flat[f"{metric}_missing"] = metric_data["missing"]
                flat[f"{metric}_na"] = metric_data["na"]
            flat["over_citation_rate"] = data["over_citation_rate"]["rate"]
            rows.append(flat)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()) if rows else ["group"])
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--json-output", type=Path, required=True)
    parser.add_argument("--csv-output", type=Path, required=True)
    args = parser.parse_args()

    rows = read_csv(args.input)
    by_method: dict[str, list[dict[str, str]]] = defaultdict(list)
    by_question_type: dict[str, list[dict[str, str]]] = defaultdict(list)
    for row in rows:
        by_method[norm(row.get("method")) or "unknown"].append(row)
        by_question_type[norm(row.get("question_type")) or "unknown"].append(row)

    summary = {
        "input": str(args.input.resolve().relative_to(ROOT)),
        "overall": summarize_group(rows),
        "by_method": {key: summarize_group(value) for key, value in sorted(by_method.items())},
        "by_question_type": {key: summarize_group(value) for key, value in sorted(by_question_type.items())},
    }
    args.json_output.parent.mkdir(parents=True, exist_ok=True)
    with args.json_output.open("w", encoding="utf-8", newline="\n") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)
    write_flat_csv(args.csv_output, summary)
    print(json.dumps({"rows": len(rows), "json_output": str(args.json_output), "csv_output": str(args.csv_output)}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
