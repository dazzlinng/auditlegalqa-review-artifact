"""Select a balanced draft test set from candidate audit-law QA samples.

The goal is not to create the final benchmark automatically. This script
produces a compact, diverse draft set that is easy to review manually.
"""

from __future__ import annotations

import argparse
import csv
import json
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
PROCESSED = ROOT / "data" / "processed"
EXPERIMENTS = ROOT / "experiments"

TARGET_TYPES = ("fact_qa", "amount_qa", "conclusion_qa", "law_grounding_qa")

LONG_ANSWER_LIMITS = {
    "fact_qa": 180,
    "amount_qa": 750,
    "conclusion_qa": 550,
    "law_grounding_qa": 850,
}


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    with path.open("r", encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")


def answer_len(row: dict[str, Any]) -> int:
    return len(row.get("gold_answer") or "")


def case_len(row: dict[str, Any]) -> int:
    return len(row.get("case_text") or "")


def is_usable(row: dict[str, Any]) -> bool:
    if not row.get("question") or not row.get("gold_answer"):
        return False
    if row.get("case_type") == "未知":
        return False
    if answer_len(row) < 8:
        return False
    if case_len(row) > 9000:
        return False
    return True


def is_long_answer(row: dict[str, Any]) -> bool:
    qtype = row.get("question_type", "")
    return answer_len(row) > LONG_ANSWER_LIMITS.get(qtype, 600)


def row_score(row: dict[str, Any]) -> tuple[int, int, int, int]:
    """Prefer moderate answers and shorter contexts for first-round tests."""
    qtype = row.get("question_type", "")
    length = answer_len(row)
    context_length = case_len(row)
    ideal_by_type = {
        "fact_qa": 45,
        "amount_qa": 220,
        "conclusion_qa": 120,
        "law_grounding_qa": 260,
    }
    ideal = ideal_by_type.get(qtype, 120)
    long_penalty = 1 if is_long_answer(row) else 0
    return (long_penalty, abs(length - ideal), context_length, length)


def selection_reason(row: dict[str, Any]) -> str:
    return "按题型均衡；按答案长度和案例长度确定性排序；每个案例最多入选两题"


def auto_keep_suggestion(row: dict[str, Any]) -> str:
    if is_long_answer(row):
        return "需要复核"
    if row.get("question_type") == "law_grounding_qa" and not row.get("gold_law_ids"):
        return "需要复核"
    return "倾向保留"


def review_focus(row: dict[str, Any]) -> str:
    qtype = row.get("question_type", "")
    focus_by_type = {
        "fact_qa": "检查答案列出的主要问题是否能在案例文本中看到，是否过于宽泛。",
        "amount_qa": "检查金额是否对应案例事实；如果只是大量金额堆叠，可考虑缩短或删除。",
        "conclusion_qa": "检查处理结论是否来自案例文本，是否混入无关叙述。",
        "law_grounding_qa": "检查它是否是在抽取用于法规匹配的案例事实；如果像是在假装引用具体法规但没有法规ID，应标风险。",
    }
    focus = focus_by_type.get(qtype, "检查问题是否清楚，答案是否有案例支撑。")
    if is_long_answer(row):
        focus += " 答案较长，可读性有风险。"
    return focus


def select_balanced(rows: list[dict[str, Any]], total: int) -> list[dict[str, Any]]:
    quota = max(1, total // len(TARGET_TYPES))
    selected: list[dict[str, Any]] = []
    used_cases: Counter[str] = Counter()

    rows_by_type: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        if is_usable(row):
            rows_by_type[row.get("question_type", "")].append(row)

    for qtype in TARGET_TYPES:
        candidates = sorted(rows_by_type[qtype], key=row_score)
        picked_for_type = 0
        for row in candidates:
            case_id = row.get("case_id", "")
            if used_cases[case_id] >= 2:
                continue
            selected.append(dict(row))
            used_cases[case_id] += 1
            picked_for_type += 1
            if picked_for_type >= quota:
                break

    if len(selected) < total:
        selected_ids = {row["sample_id"] for row in selected}
        fallback = sorted(
            [row for row in rows if is_usable(row) and row["sample_id"] not in selected_ids],
            key=row_score,
        )
        for row in fallback:
            case_id = row.get("case_id", "")
            if used_cases[case_id] >= 3:
                continue
            selected.append(dict(row))
            used_cases[case_id] += 1
            if len(selected) >= total:
                break

    selected = selected[:total]
    for row in selected:
        row["split"] = "test_draft"
        row["review_status"] = "needs_manual_review"
        row["selection_reason"] = selection_reason(row)
        row["auto_keep_suggestion"] = auto_keep_suggestion(row)
        row["review_focus"] = review_focus(row)
    return selected


def write_review_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    path = path.resolve()
    path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = [
        "sample_id",
        "case_id",
        "case_title",
        "case_type",
        "question_type",
        "question_variant_id",
        "question",
        "gold_answer",
        "auto_keep_suggestion",
        "review_focus",
        "keep",
        "question_clear",
        "answer_correct",
        "notes",
    ]
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow(
                {
                    "sample_id": row.get("sample_id", ""),
                    "case_id": row.get("case_id", ""),
                    "case_title": row.get("case_title", ""),
                    "case_type": row.get("case_type", ""),
                    "question_type": row.get("question_type", ""),
                    "question_variant_id": row.get("question_variant_id", ""),
                    "question": row.get("question", ""),
                    "gold_answer": row.get("gold_answer", ""),
                    "auto_keep_suggestion": row.get("auto_keep_suggestion", ""),
                    "review_focus": row.get("review_focus", ""),
                    "keep": "",
                    "question_clear": "",
                    "answer_correct": "",
                    "notes": "",
                }
            )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, default=PROCESSED / "candidate_qa_v3.jsonl")
    parser.add_argument("--total", type=int, default=80)
    parser.add_argument("--output", type=Path, default=PROCESSED / "test_samples_draft_v3.jsonl")
    parser.add_argument("--review-csv", type=Path, default=EXPERIMENTS / "manual_review_sheet_v3.csv")
    args = parser.parse_args()

    rows = read_jsonl(args.input)
    selected = select_balanced(rows, args.total)
    write_jsonl(args.output, selected)
    write_review_csv(args.review_csv, selected)

    output_path = args.output.resolve()
    review_csv_path = args.review_csv.resolve()
    summary = {
        "selected_count": len(selected),
        "by_question_type": dict(Counter(row["question_type"] for row in selected)),
        "by_case_type": dict(Counter(row.get("case_type", "") for row in selected)),
        "unique_cases": len({row["case_id"] for row in selected}),
        "output": str(output_path.relative_to(ROOT)),
        "review_csv": str(review_csv_path.relative_to(ROOT)),
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
