"""Generate deterministic candidate QA samples from normalized audit cases.

These samples are not final labels. They are a starting point for manual review
and for building the first paper draft quickly.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
PROCESSED = ROOT / "data" / "processed"


QUESTION_TEMPLATES = {
    "fact_qa": [
        "请概括该审计案例暴露出的主要违规行为和风险点。",
        "从审计事实看，本案最核心的问题是什么？请按问题类型归纳。",
        "该案例中哪些行为构成审计机关重点关注的风险？",
        "请根据案例材料提炼被审计对象存在的主要管理、资金或合规问题。",
        "本案反映出哪些审计发现中的关键问题？请简要归纳。",
    ],
    "amount_qa": [
        "请梳理本案涉及的主要金额、资金去向及其对应事项。",
        "案例中有哪些关键资金数额？它们分别对应什么问题或流向？",
        "请从案例材料中提取与违规行为相关的金额和资金流转情况。",
        "本案审计关注的资金规模、损失金额或异常资金流向是什么？",
        "请列出该案例中与审计问题直接相关的金额事实。",
    ],
    "conclusion_qa": [
        "审计机关或后续处理机关对本案作出了哪些发现、移送或处理结论？",
        "根据案例材料，本案最终形成了哪些审计处理结果或责任追究结果？",
        "请概括本案的审计发现结论以及后续整改、移送或处罚情况。",
        "该案例反映的问题最终如何被审计机关或相关部门处理？",
        "请总结本案的审计结论和后续处理结果。",
    ],
    "law_grounding_qa": [
        "若为本案检索审计法规，应围绕哪些违规事实、资金行为和责任要素构造检索线索？",
        "请提炼本案用于匹配法规依据的事实要素，包括违规类型、资金事项和责任线索。",
        "从法规适用角度看，本案应重点关注哪些行为类型和事实关键词？",
        "为支持本案的法规依据检索，请列出最关键的审计问题、金额事实和违规性质。",
        "如果要为该案例寻找审计法规依据，应优先抽取哪些案件事实作为检索和判断依据？",
    ],
}


def choose_question(question_type: str, case: dict[str, Any]) -> tuple[str, int]:
    """Choose a deterministic wording variant without calling an LLM."""
    templates = QUESTION_TEMPLATES[question_type]
    key = f"{case.get('case_id', '')}:{question_type}".encode("utf-8")
    idx = int(hashlib.sha1(key).hexdigest(), 16) % len(templates)
    return templates[idx], idx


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


def compact_case_text(case: dict[str, Any], limit: int = 2200) -> str:
    parts = [
        f"标题：{case.get('title', '')}",
        f"案例类型：{case.get('case_type', '')}",
        f"审计发现：{case.get('audit_findings', '')}",
        f"处理结果：{case.get('handling_result', '')}",
        f"原文：{case.get('content', '')}",
    ]
    text = "\n".join(p for p in parts if p and not p.endswith("："))
    return text[:limit]


def add_sample(
    rows: list[dict[str, Any]],
    case: dict[str, Any],
    question_type: str,
    answer: str,
) -> None:
    if not answer:
        return
    question, variant_id = choose_question(question_type, case)
    rows.append(
        {
            "sample_id": f"qa_{len(rows) + 1:04d}",
            "case_id": case["case_id"],
            "case_title": case.get("title", ""),
            "case_type": case.get("case_type", ""),
            "question_type": question_type,
            "question": question,
            "question_variant_id": variant_id,
            "gold_answer": answer,
            "case_text": compact_case_text(case),
            "gold_law_ids": [],
            "amount_answer": case.get("amount_involved", ""),
            "source": case.get("source", ""),
            "review_status": "candidate_unreviewed",
        }
    )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--case-limit", type=int, default=50)
    parser.add_argument("--output", type=Path, default=PROCESSED / "candidate_qa_v3.jsonl")
    args = parser.parse_args()

    cases = read_jsonl(PROCESSED / "cases_normalized.jsonl")
    cases = sorted(
        cases,
        key=lambda c: (
            0 if c.get("risk_level") == "高" else 1,
            0 if c.get("amount_involved") else 1,
            -len(c.get("audit_findings", "")),
        ),
    )[: args.case_limit]

    rows: list[dict[str, Any]] = []
    for case in cases:
        issues = "；".join(case.get("key_issues") or [])
        if issues:
            add_sample(
                rows,
                case,
                "fact_qa",
                issues,
            )
        add_sample(
            rows,
            case,
            "amount_qa",
            case.get("amount_involved", "") or case.get("fund_flow", ""),
        )
        add_sample(
            rows,
            case,
            "conclusion_qa",
            case.get("handling_result", "") or case.get("audit_findings", ""),
        )
        add_sample(
            rows,
            case,
            "law_grounding_qa",
            "；".join(
                x
                for x in [
                    case.get("violation_type", ""),
                    issues,
                    case.get("amount_involved", ""),
                ]
                if x
            ),
        )

    write_jsonl(args.output, rows)
    print(json.dumps({"candidate_qa_count": len(rows), "case_count": len(cases)}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
