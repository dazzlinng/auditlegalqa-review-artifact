"""Build conservative RAG citation inputs for the reviewed-keep v3 set.

This script intentionally creates only the new rag_conservative method. It does
not include gold answers in the generated model input rows.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
PROCESSED = ROOT / "data" / "processed"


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


def law_context(laws: list[dict[str, Any]]) -> str:
    chunks = []
    for i, law in enumerate(laws, start=1):
        chunks.append(
            f"[{i}] law_id: {law.get('law_id', '')}\n"
            f"法规/材料: {law.get('law_name', '')}\n"
            f"条款: {law.get('article_number', '')}\n"
            f"来源: {law.get('source_dir', '')}\n"
            f"内容: {law.get('article_text', '')}"
        )
    return "\n\n".join(chunks)


def conservative_prompt(sample: dict[str, Any], retrieved_laws: list[dict[str, Any]]) -> str:
    question_type = sample.get("question_type", "")
    citation_scope = (
        "本题不是专门要求法规依据的问题。除非检索材料能直接支持案件事实和结论，否则不要主动添加法规引用。"
        if question_type in {"fact_qa", "amount_qa", "conclusion_qa"}
        else
        "本题要求识别可能适用的法规依据；如果没有直接适用法规，应明确说明不足以直接引用，并给出可作为检索线索的案件事实。"
    )
    return f"""你是审计法律问答助手。请根据审计案例和检索到的法规/材料回答问题。

审计案例：
{sample.get('case_text', '')}

检索到的法规/材料：
{law_context(retrieved_laws)}

问题：
{sample.get('question', '')}

保守引用要求：
1. 只能引用上方检索材料中能够直接支持案件事实和结论的法规、文件或条款。
2. 如果检索材料只是宽泛相关、主题相近或一般性审计监督要求，不要强行引用。
3. 在引用任何法规之前，必须先判断该检索材料是否满足以下条件：地域/管辖是否匹配，时间是否可能适用，监管对象是否匹配，问题类型是否匹配，条款内容是否能直接支持本案事实。只有满足这些条件时，才可以作为引用法规。否则不要引用，只能在不确定信息或说明中指出其不适用原因。
4. 如果存在地域/管辖不匹配、时间适用性不明确或不匹配、监管对象不匹配、问题类型不匹配、条款内容过泛、或条款不能直接支撑本案事实或结论，应明确说明“不足以作为直接适用法规依据”，不要强行引用。
5. {citation_scope}
6. 引用格式必须尽量对应检索材料中的编号、law_id、法规/材料标题和条款，不能编造检索材料中不存在的法规名称、条款或文件。
7. 不要编造新的法规名称、条款号、文件名或案件事实。

请按以下格式回答：
1. 结论：
2. 案件事实依据：
3. 法规适用性判断：
4. 引用法规或不引用理由：
5. 金额说明：
6. 不确定信息：
"""


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--samples", type=Path, default=PROCESSED / "test_samples_reviewed_keep_v3.jsonl")
    parser.add_argument("--retrieval", type=Path, default=PROCESSED / "retrieval_preview_reviewed_keep_v3.jsonl")
    parser.add_argument("--output", type=Path, default=PROCESSED / "experiment_inputs_reviewed_keep_v3_rag_conservative.jsonl")
    parser.add_argument("--limit", type=int, default=None)
    args = parser.parse_args()

    samples = read_jsonl(args.samples)
    if args.limit is not None:
        samples = samples[: args.limit]
    retrieval_by_sample = {row["sample_id"]: row for row in read_jsonl(args.retrieval)}

    rows: list[dict[str, Any]] = []
    for sample in samples:
        retrieved_laws = retrieval_by_sample.get(sample["sample_id"], {}).get("retrieved_laws", [])
        rows.append(
            {
                "run_id": f"{sample['sample_id']}_rag_conservative",
                "sample_id": sample["sample_id"],
                "case_id": sample["case_id"],
                "question_type": sample["question_type"],
                "method": "rag_conservative",
                "question": sample["question"],
                "retrieved_laws": retrieved_laws,
                "prompt": conservative_prompt(sample, retrieved_laws),
            }
        )

    write_jsonl(args.output, rows)
    print(
        json.dumps(
            {
                "samples": len(samples),
                "experiment_inputs": len(rows),
                "method": "rag_conservative",
                "contains_gold_answer_field": any("gold_answer" in row for row in rows),
                "output": str(args.output.resolve().relative_to(ROOT)),
            },
            ensure_ascii=False,
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
