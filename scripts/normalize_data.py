"""Normalize raw audit cases and law articles into JSONL files.

This script intentionally reads every JSON file with UTF-8. Do not replace this
with PowerShell Get-Content based parsing on Windows.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
RAW_CASES = ROOT / "data" / "raw" / "cases" / "audit_cases.json"
RAW_LAW_DIRS = [
    ROOT / "data" / "raw" / "laws" / "all" / "contry",
    ROOT / "data" / "raw" / "laws" / "all" / "elocal",
]
OUT_DIR = ROOT / "data" / "processed"


def load_json(path: Path) -> Any:
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")


def normalize_cases() -> list[dict[str, Any]]:
    raw_cases = load_json(RAW_CASES)
    rows: list[dict[str, Any]] = []
    for i, case in enumerate(raw_cases, start=1):
        extracted = case.get("LLM_EXTRACTED") or {}
        rows.append(
            {
                "case_id": case.get("CASE_ID") or f"case_{i:04d}",
                "title": case.get("CASE_TITLE", ""),
                "source": case.get("CASE_SOURCE", ""),
                "source_url": case.get("SOURCE_URL", ""),
                "publish_date": case.get("PUBLISH_DATE", ""),
                "case_type": case.get("CASE_TYPE", ""),
                "risk_level": case.get("RISK_LEVEL", ""),
                "industry": case.get("INDUSTRY", ""),
                "audit_target": case.get("AUDIT_TARGET") or {},
                "content": case.get("ORIGINAL_CONTENT", ""),
                "key_issues": extracted.get("KEY_ISSUES") or [],
                "violation_type": extracted.get("VIOLATION_TYPE", ""),
                "responsible_persons": extracted.get("RESPONSIBLE_PERSONS") or [],
                "amount_involved": extracted.get("AMOUNT_INVOLVED", ""),
                "fund_flow": extracted.get("FUND_FLOW", ""),
                "audit_findings": extracted.get("AUDIT_FINDINGS", ""),
                "handling_result": extracted.get("HANDLING_RESULT", ""),
                "keywords": case.get("KEYWORDS") or [],
                "applicable_laws": case.get("APPLICABLE_LAWS") or [],
                "content_length": len(case.get("ORIGINAL_CONTENT", "")),
            }
        )
    return rows


def iter_article_rows(law_file: Path, source_dir_name: str) -> list[dict[str, Any]]:
    law = load_json(law_file)
    rows: list[dict[str, Any]] = []
    law_base = {
        "law_name": law.get("name", law_file.stem),
        "law_type": law.get("type", ""),
        "publish_date": law.get("publish_date", ""),
        "source": law.get("source", ""),
        "url": law.get("url", ""),
        "source_dir": source_dir_name,
        "source_file": str(law_file.relative_to(ROOT)),
    }

    if isinstance(law.get("chapters"), list):
        for chapter in law["chapters"]:
            for article in chapter.get("articles") or []:
                article_number = article.get("article_number", "")
                text = article.get("content", "")
                rows.append(
                    {
                        **law_base,
                        "chapter_number": chapter.get("chapter_number", ""),
                        "chapter_title": chapter.get("chapter_title", ""),
                        "article_number": article_number,
                        "article_text": text,
                    }
                )

    if isinstance(law.get("articles"), list):
        for article in law["articles"]:
            article_number = article.get("article_number") or article.get("article") or ""
            text = article.get("content") or article.get("article_text") or ""
            rows.append(
                {
                    **law_base,
                    "chapter_number": "",
                    "chapter_title": "",
                    "article_number": article_number,
                    "article_text": text,
                }
            )

    if not rows and law.get("full_text"):
        rows.append(
            {
                **law_base,
                "chapter_number": "",
                "chapter_title": "",
                "article_number": "full_text",
                "article_text": law["full_text"],
            }
        )

    for idx, row in enumerate(rows, start=1):
        prefix = "country" if source_dir_name == "contry" else "local"
        row["law_id"] = f"{prefix}_{law_file.stem}_{idx:04d}"
        row["article_length"] = len(row.get("article_text", ""))
    return rows


def normalize_laws() -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for law_dir in RAW_LAW_DIRS:
        for law_file in sorted(law_dir.glob("*.json")):
            rows.extend(iter_article_rows(law_file, law_dir.name))
    return rows


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out-dir", type=Path, default=OUT_DIR)
    args = parser.parse_args()

    cases = normalize_cases()
    laws = normalize_laws()

    write_jsonl(args.out_dir / "cases_normalized.jsonl", cases)
    write_jsonl(args.out_dir / "laws_articles.jsonl", laws)

    inventory = {
        "case_count": len(cases),
        "law_article_count": len(laws),
        "law_article_count_by_source_dir": {
            "contry": sum(1 for row in laws if row["source_dir"] == "contry"),
            "elocal": sum(1 for row in laws if row["source_dir"] == "elocal"),
        },
        "case_type_count": {},
        "risk_level_count": {},
    }
    for case in cases:
        inventory["case_type_count"][case["case_type"]] = inventory["case_type_count"].get(case["case_type"], 0) + 1
        inventory["risk_level_count"][case["risk_level"]] = inventory["risk_level_count"].get(case["risk_level"], 0) + 1

    with (args.out_dir / "data_inventory.json").open("w", encoding="utf-8") as f:
        json.dump(inventory, f, ensure_ascii=False, indent=2)

    print(json.dumps(inventory, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
