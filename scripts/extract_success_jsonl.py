"""Extract successful Qwen output rows to a separate JSONL file."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        raise SystemExit(f"Input file does not exist: {path}")
    with path.open("r", encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")


def is_success(row: dict[str, Any]) -> bool:
    return bool(row.get("ok")) and bool(str(row.get("answer", "")).strip()) and not row.get("error")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()

    rows = read_jsonl(args.input)
    success_rows = [row for row in rows if is_success(row)]
    write_jsonl(args.output, success_rows)
    print(
        json.dumps(
            {
                "input": str(args.input.resolve().relative_to(ROOT)),
                "total_rows": len(rows),
                "success_rows": len(success_rows),
                "output": str(args.output.resolve().relative_to(ROOT)),
            },
            ensure_ascii=False,
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
