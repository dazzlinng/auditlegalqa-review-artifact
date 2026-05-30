"""Classify original RAG citation errors from manual evaluation notes."""

from __future__ import annotations

import argparse
import csv
import json
from collections import Counter
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]

ERROR_TYPES = [
    "jurisdiction_mismatch",
    "temporal_mismatch",
    "object_mismatch",
    "issue_mismatch",
    "overly_general",
    "retrieved_but_inapplicable",
    "unsupported_or_fabricated",
    "over_citation",
    "no_direct_law_found",
    "needs_manual_review",
]


KEYWORDS = [
    ("over_citation", ["题目不需要引用", "顺手引用", "不要求法规引用", "主动引用"]),
    ("jurisdiction_mismatch", ["地域不匹配", "管辖不匹配", "地区不匹配", "本案发生在", "但本案", "外地", "省", "市"]),
    ("temporal_mismatch", ["时间", "时效", "适用时间", "施行"]),
    ("object_mismatch", ["对象不匹配", "监管对象", "适用对象", "主体不匹配", "民营", "国有企业", "内部审计"]),
    ("issue_mismatch", ["相关性差", "关联度低", "问题类型", "不相关", "主题不匹配"]),
    ("overly_general", ["偏泛", "过泛", "泛", "一般性", "原则性", "宽泛"]),
    ("unsupported_or_fabricated", ["缺乏检索材料支持", "不存在", "编造", "未检索到", "检索上下文中不存在"]),
    ("retrieved_but_inapplicable", ["不适用", "不能直接适用", "不能直接支撑", "关联较弱", "不匹配"]),
    ("no_direct_law_found", ["没有直接适用", "不足以作为直接适用法规依据", "不足以直接引用", "合理拒绝"]),
]

FIELDS = [
    "run_id",
    "sample_id",
    "case_id",
    "question_type",
    "method",
    "citation_accuracy",
    "correctness",
    "answer_excerpt",
    "notes",
    "predicted_error_type",
    "needs_manual_review",
    "manual_error_type",
    "manual_notes",
]


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def classify(row: dict[str, str]) -> tuple[str, str]:
    notes = row.get("notes", "")
    citation_accuracy = str(row.get("citation_accuracy", "")).strip().upper()
    if citation_accuracy == "1":
        return ("no_direct_law_found", "0") if "拒绝" in notes else ("needs_manual_review", "1")
    for error_type, words in KEYWORDS:
        if any(word in notes for word in words):
            return error_type, "0"
    return "needs_manual_review", "1"


def write_csv(path: Path, rows: list[dict[str, str]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)


def write_markdown(path: Path, rows: list[dict[str, str]], source: Path) -> None:
    counts = Counter(row["predicted_error_type"] for row in rows)
    lines = [
        "# RAG Citation Error Analysis v3",
        "",
        f"Source file: `{source.as_posix()}`",
        "",
        "This report is generated from existing manual evaluation notes for rows where `method=rag`. Categories are automatic candidates for review; they do not change the original scores.",
        "",
        "## Error Counts",
        "",
        "| Error type | Count |",
        "|---|---:|",
    ]
    for error_type in ERROR_TYPES:
        lines.append(f"| `{error_type}` | {counts.get(error_type, 0)} |")
    lines.extend(["", "## Typical Examples", ""])
    for error_type in ERROR_TYPES:
        examples = [row for row in rows if row["predicted_error_type"] == error_type][:3]
        if not examples:
            continue
        lines.append(f"### `{error_type}`")
        lines.append("")
        for row in examples:
            answer = row["answer_excerpt"].replace("\n", " ")
            notes = row["notes"].replace("\n", " ")
            lines.append(
                f"- `{row['run_id']}` ({row['question_type']}): citation_accuracy={row['citation_accuracy']}, correctness={row['correctness']}. "
                f"Notes: {notes} Answer excerpt: {answer}"
            )
        lines.append("")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, default=ROOT / "experiments" / "manual_eval_qwen3_32b_reviewed_keep_v3.csv")
    parser.add_argument("--csv-output", type=Path, default=ROOT / "experiments" / "citation_error_analysis_rag_v3.csv")
    parser.add_argument("--md-output", type=Path, default=ROOT / "experiments" / "citation_error_analysis_rag_v3.md")
    args = parser.parse_args()

    source_rows = [
        row
        for row in read_csv(args.input)
        if row.get("method") == "rag" and str(row.get("citation_accuracy", "")).strip() != "1"
    ]
    rows: list[dict[str, str]] = []
    for row in source_rows:
        predicted, needs_review = classify(row)
        rows.append(
            {
                "run_id": row.get("run_id", ""),
                "sample_id": row.get("sample_id", ""),
                "case_id": row.get("case_id", ""),
                "question_type": row.get("question_type", ""),
                "method": row.get("method", ""),
                "citation_accuracy": row.get("citation_accuracy", ""),
                "correctness": row.get("correctness", ""),
                "answer_excerpt": row.get("answer", "")[:240],
                "notes": row.get("notes", ""),
                "predicted_error_type": predicted,
                "needs_manual_review": needs_review,
                "manual_error_type": "",
                "manual_notes": "",
            }
        )

    write_csv(args.csv_output, rows)
    write_markdown(args.md_output, rows, args.input.resolve().relative_to(ROOT))
    print(json.dumps({"rag_rows": len(rows), "csv_output": str(args.csv_output), "md_output": str(args.md_output)}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
