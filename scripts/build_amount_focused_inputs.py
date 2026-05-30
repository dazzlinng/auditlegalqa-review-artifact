"""Build the amount-focused prompt-ablation inputs for the 16 revised amount QA samples."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
PROCESSED = ROOT / "data" / "processed"
EXPERIMENTS = ROOT / "experiments"


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")


def format_revised_gold(gold: dict[str, Any]) -> str:
    revised = gold["revised_gold_answer"]
    sections = [
        ("核心金额", revised.get("core_amounts", [])),
        ("补充金额", revised.get("secondary_amounts", [])),
        ("不确定或非计分信息", revised.get("non_scoring_context", [])),
    ]
    parts: list[str] = []
    for title, items in sections:
        parts.append(f"{title}：")
        if items:
            parts.extend(f"- {item}" for item in items)
        else:
            parts.append("- 无")
    return "\n".join(parts)


def amount_focused_prompt(sample: dict[str, Any]) -> str:
    return f"""你是审计案例金额抽取助手。请只根据给定案例原文回答金额题，任务是抽取核心金额和资金流，不要进行法律分析，不要引用法规。

案例原文：
{sample["case_text"]}

问题：
{sample["question"]}

输出要求：
1. 只列案例原文支持的金额事实。
2. 按以下三类输出：核心金额 / 补充金额 / 不确定或非计分信息。
3. 每个金额必须说明对应主体、行为、问题或资金流向。
4. 不要把工程量、股数、比例、刑期、人数作为金额答案。
5. 不要编造案例中没有的金额、法规或处理结论。
6. 如果某个金额的主体、行为或流向不清楚，请放入“不确定或非计分信息”。
"""


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--input",
        type=Path,
        default=PROCESSED / "test_samples_reviewed_keep_v3_amount_revised.jsonl",
    )
    parser.add_argument(
        "--gold",
        type=Path,
        default=EXPERIMENTS / "_revised_amount_gold_all16.json",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=PROCESSED / "experiment_inputs_amount_focused_v3.jsonl",
    )
    args = parser.parse_args()

    samples = [row for row in read_jsonl(args.input) if row.get("question_type") == "amount_qa"]
    with args.gold.open("r", encoding="utf-8") as f:
        gold_rows = json.load(f)

    if not isinstance(gold_rows, list):
        raise SystemExit("Revised amount gold file must be a JSON array.")

    gold_by_id = {row["sample_id"]: row for row in gold_rows}
    sample_ids = [row["sample_id"] for row in samples]
    gold_ids = [row["sample_id"] for row in gold_rows]

    if len(samples) != 16:
        raise SystemExit(f"Expected 16 amount_qa samples, found {len(samples)}.")
    if len(gold_rows) != 16:
        raise SystemExit(f"Expected 16 revised gold rows, found {len(gold_rows)}.")
    if set(sample_ids) != set(gold_ids):
        missing_in_gold = sorted(set(sample_ids) - set(gold_ids))
        missing_in_samples = sorted(set(gold_ids) - set(sample_ids))
        raise SystemExit(
            "Sample IDs and revised gold IDs do not match: "
            f"missing_in_gold={missing_in_gold}, missing_in_samples={missing_in_samples}"
        )

    rows: list[dict[str, Any]] = []
    for sample in samples:
        gold = gold_by_id[sample["sample_id"]]
        rows.append(
            {
                "run_id": f"{sample['sample_id']}_amount_focused",
                "sample_id": sample["sample_id"],
                "case_id": sample["case_id"],
                "question_type": "amount_qa",
                "method": "amount_focused",
                "question": sample["question"],
                "gold_answer": format_revised_gold(gold),
                "retrieved_laws": [],
                "prompt": amount_focused_prompt(sample),
            }
        )

    write_jsonl(args.output, rows)
    print(
        json.dumps(
            {
                "input": str(args.input.resolve().relative_to(ROOT)),
                "gold": str(args.gold.resolve().relative_to(ROOT)),
                "output": str(args.output.resolve().relative_to(ROOT)),
                "experiment_inputs": len(rows),
                "methods": sorted({row["method"] for row in rows}),
                "question_types": sorted({row["question_type"] for row in rows}),
                "sample_ids_match_gold": set(sample_ids) == set(gold_ids),
            },
            ensure_ascii=False,
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
