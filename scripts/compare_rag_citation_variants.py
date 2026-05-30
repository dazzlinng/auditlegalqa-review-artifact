"""Compare original RAG and conservative RAG manual evaluation files."""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
METRICS = [
    "correctness",
    "groundedness",
    "hallucination",
    "citation_presence",
    "citation_source_validity",
    "citation_applicability",
    "citation_accuracy",
    "citation_decision_quality",
]


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def norm(value: object) -> str:
    return str(value or "").strip()


def rate(rows: list[dict[str, str]], field: str) -> dict[str, object]:
    values = [norm(row.get(field)) for row in rows]
    scored = [value for value in values if value and value.upper() != "NA"]
    positive = sum(1 for value in scored if value == "1")
    return {
        "n": len(scored),
        "positive": positive,
        "rate": round(positive / len(scored), 4) if scored else None,
        "missing": sum(1 for value in values if not value),
    }


def summarize(label: str, rows: list[dict[str, str]]) -> dict[str, object]:
    data = {"variant": label, "rows": len(rows)}
    for metric in METRICS:
        data[metric] = rate(rows, metric)
    over = [row for row in rows if "over_citation" in norm(row.get("citation_error_type")).lower()]
    data["over_citation_rate"] = round(len(over) / len(rows), 4) if rows else None
    return data


def write_csv(path: Path, summaries: list[dict[str, object]]) -> None:
    fields = ["variant", "rows"]
    for metric in METRICS:
        fields.extend([f"{metric}_n", f"{metric}_positive", f"{metric}_rate", f"{metric}_missing"])
    fields.append("over_citation_rate")
    out_rows = []
    for summary in summaries:
        row = {"variant": summary["variant"], "rows": summary["rows"], "over_citation_rate": summary["over_citation_rate"]}
        for metric in METRICS:
            metric_data = summary[metric]
            row[f"{metric}_n"] = metric_data["n"]
            row[f"{metric}_positive"] = metric_data["positive"]
            row[f"{metric}_rate"] = metric_data["rate"]
            row[f"{metric}_missing"] = metric_data["missing"]
        out_rows.append(row)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(out_rows)


def write_md(path: Path, summaries: list[dict[str, object]]) -> None:
    lines = [
        "# RAG vs Conservative Citation Comparison",
        "",
        "This comparison uses manual evaluation fields. If conservative rows are not yet scored, missing counts indicate that rates should not be interpreted.",
        "",
        "| Variant | Rows | Correctness | Groundedness | Hallucination | Citation presence | Source validity | Applicability | Citation accuracy | Citation decision quality | Over-citation |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for summary in summaries:
        def pct(metric: str) -> str:
            value = summary[metric]["rate"]
            return "NA" if value is None else f"{value * 100:.1f}%"

        over_citation = summary["over_citation_rate"]
        over_citation_text = "NA" if over_citation is None else f"{over_citation * 100:.1f}%"
        lines.append(
            f"| {summary['variant']} | {summary['rows']} | {pct('correctness')} | {pct('groundedness')} | {pct('hallucination')} | "
            f"{pct('citation_presence')} | {pct('citation_source_validity')} | {pct('citation_applicability')} | "
            f"{pct('citation_accuracy')} | {pct('citation_decision_quality')} | "
            f"{over_citation_text} |"
        )
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--original", type=Path, required=True)
    parser.add_argument("--conservative", type=Path, required=True)
    parser.add_argument("--csv-output", type=Path, required=True)
    parser.add_argument("--md-output", type=Path, required=True)
    args = parser.parse_args()

    original_rows = [row for row in read_csv(args.original) if row.get("method") == "rag"]
    conservative_rows = [row for row in read_csv(args.conservative) if row.get("method") == "rag_conservative"]
    summaries = [summarize("rag", original_rows), summarize("rag_conservative", conservative_rows)]
    write_csv(args.csv_output, summaries)
    write_md(args.md_output, summaries)
    print(json.dumps({"variants": len(summaries), "csv_output": str(args.csv_output), "md_output": str(args.md_output)}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
