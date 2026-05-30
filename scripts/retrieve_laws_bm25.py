"""Retrieve audit law articles for candidate QA with a lightweight BM25 scorer."""

from __future__ import annotations

import argparse
import json
import math
import re
from collections import Counter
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
    with path.open("w", encoding="utf-8", newline="\n") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")


def tokenize(text: str) -> list[str]:
    text = re.sub(r"\s+", "", (text or "").lower())
    chunks = re.findall(r"[a-z0-9]+|[\u4e00-\u9fff]+", text)
    tokens: list[str] = []
    for chunk in chunks:
        tokens.append(chunk)
        if len(chunk) >= 2:
            tokens.extend(chunk[i : i + 2] for i in range(len(chunk) - 1))
        if len(chunk) >= 3:
            tokens.extend(chunk[i : i + 3] for i in range(len(chunk) - 2))
    return tokens


def build_index(laws: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], Counter[str], float]:
    docs: list[dict[str, Any]] = []
    df: Counter[str] = Counter()
    total_len = 0
    for law in laws:
        text = " ".join(
            [
                law.get("law_name", ""),
                law.get("law_type", ""),
                law.get("chapter_title", ""),
                law.get("article_number", ""),
                law.get("article_text", ""),
            ]
        )
        tokens = tokenize(text)
        tf = Counter(tokens)
        total_len += len(tokens)
        docs.append({"law": law, "tokens": tokens, "tf": tf, "dl": len(tokens)})
        for token in tf:
            df[token] += 1
    avgdl = total_len / len(docs) if docs else 0.0
    return docs, df, avgdl


def search(query: str, docs: list[dict[str, Any]], df: Counter[str], avgdl: float, top_k: int) -> list[dict[str, Any]]:
    q_terms = set(tokenize(query))
    n_docs = len(docs)
    scored: list[tuple[float, dict[str, Any]]] = []
    k1 = 1.5
    b = 0.75
    for doc in docs:
        if doc["dl"] == 0:
            continue
        score = 0.0
        for term in q_terms:
            freq = doc["tf"].get(term, 0)
            if not freq:
                continue
            n_term = df.get(term, 0)
            idf = math.log(1 + (n_docs - n_term + 0.5) / (n_term + 0.5))
            denom = freq + k1 * (1 - b + b * doc["dl"] / avgdl)
            score += idf * (freq * (k1 + 1) / denom)
        if score > 0:
            scored.append((score, doc))
    scored.sort(key=lambda item: item[0], reverse=True)
    results = []
    for score, doc in scored[:top_k]:
        law = doc["law"]
        results.append(
            {
                "score": round(score, 4),
                "law_id": law["law_id"],
                "law_name": law["law_name"],
                "article_number": law["article_number"],
                "article_text": law["article_text"][:500],
                "source_dir": law["source_dir"],
            }
        )
    return results


def build_query(sample: dict[str, Any]) -> str:
    """Build a retrieval query only from fields visible at inference time."""
    return " ".join(
        [
            sample.get("case_title", ""),
            sample.get("case_type", ""),
            sample.get("question", ""),
            sample.get("case_text", "")[:800],
        ]
    )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, default=PROCESSED / "test_samples_draft_v3.jsonl")
    parser.add_argument("--top-k", type=int, default=5)
    parser.add_argument("--limit", type=int, default=80)
    parser.add_argument("--output", type=Path, default=PROCESSED / "retrieval_preview_v3.jsonl")
    args = parser.parse_args()

    laws = read_jsonl(PROCESSED / "laws_articles.jsonl")
    samples = read_jsonl(args.input)[: args.limit]
    docs, df, avgdl = build_index(laws)

    rows = []
    for sample in samples:
        query = build_query(sample)
        rows.append(
            {
                "sample_id": sample["sample_id"],
                "case_id": sample["case_id"],
                "question_type": sample["question_type"],
                "question": sample["question"],
                "retrieved_laws": search(query, docs, df, avgdl, args.top_k),
            }
        )

    write_jsonl(args.output, rows)
    print(json.dumps({"samples": len(rows), "laws": len(laws), "top_k": args.top_k}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
