"""Build Direct, CoT, and RAG prompt inputs without calling any LLM API."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
PROCESSED = ROOT / "data" / "processed"


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    rows = []
    with path.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    with path.open("w", encoding="utf-8", newline="\n") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")


def law_context(laws: list[dict[str, Any]]) -> str:
    chunks = []
    for i, law in enumerate(laws, start=1):
        chunks.append(
            f"[{i}] {law.get('law_name', '')} {law.get('article_number', '')}\n"
            f"{law.get('article_text', '')}"
        )
    return "\n\n".join(chunks)


def direct_prompt(sample: dict[str, Any]) -> str:
    return f"""你是审计法律推理助手。请只根据给定审计案例回答问题，不要编造法规条文。

审计案例：
{sample['case_text']}

问题：
{sample['question']}

请按以下格式回答：
1. 结论：
2. 事实依据：
3. 金额说明：
4. 不确定信息：
"""


def cot_prompt(sample: dict[str, Any]) -> str:
    return f"""你是审计法律推理助手。请根据给定审计案例进行分步分析。

审计案例：
{sample['case_text']}

问题：
{sample['question']}

请按以下步骤回答：
1. 提取关键事实。
2. 识别责任主体、违规行为和金额。
3. 分析可能涉及的审计法律问题。
4. 给出最终答案。

不要编造未给出的法规条号。
"""


def rag_prompt(sample: dict[str, Any], retrieved_laws: list[dict[str, Any]]) -> str:
    return f"""你是审计法律推理助手。请根据审计案例和检索到的法规条文回答问题。

审计案例：
{sample['case_text']}

检索到的法规条文：
{law_context(retrieved_laws)}

问题：
{sample['question']}

要求：
- 法律依据必须来自上方检索条文。
- 如果检索条文不足以支持结论，请明确说明依据不足。
- 不要编造法规名称或条号。

请按以下格式回答：
1. 结论：
2. 引用法规：
3. 事实依据：
4. 金额说明：
5. 不确定信息：
"""


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, default=PROCESSED / "test_samples_draft_v3.jsonl")
    parser.add_argument("--retrieval-input", type=Path, default=PROCESSED / "retrieval_preview_v3.jsonl")
    parser.add_argument("--limit", type=int, default=100)
    parser.add_argument("--output", type=Path, default=PROCESSED / "experiment_inputs_v3.jsonl")
    args = parser.parse_args()
    input_path = args.input.resolve()
    output_path = args.output.resolve()

    samples = read_jsonl(input_path)[: args.limit]
    retrieval_rows = {row["sample_id"]: row for row in read_jsonl(args.retrieval_input)}

    rows: list[dict[str, Any]] = []
    for sample in samples:
        retrieved_laws = retrieval_rows.get(sample["sample_id"], {}).get("retrieved_laws", [])
        prompt_by_method = {
            "direct": direct_prompt(sample),
            "cot": cot_prompt(sample),
            "rag": rag_prompt(sample, retrieved_laws),
        }
        for method, prompt in prompt_by_method.items():
            rows.append(
                {
                    "run_id": f"{sample['sample_id']}_{method}",
                    "sample_id": sample["sample_id"],
                    "case_id": sample["case_id"],
                    "question_type": sample["question_type"],
                    "method": method,
                    "question": sample["question"],
                    "gold_answer": sample["gold_answer"],
                    "retrieved_laws": retrieved_laws if method == "rag" else [],
                    "prompt": prompt,
                }
            )

    write_jsonl(output_path, rows)
    print(
        json.dumps(
            {
                "input": str(input_path.relative_to(ROOT)),
                "retrieval_input": str(args.retrieval_input.resolve().relative_to(ROOT)),
                "samples": len(samples),
                "experiment_inputs": len(rows),
                "output": str(output_path.relative_to(ROOT)),
            },
            ensure_ascii=False,
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
