"""Run Qwen baselines for Direct, CoT, and RAG experiment inputs.

The script uses DashScope's OpenAI-compatible Chat Completions endpoint and
reads the API key from DASHSCOPE_API_KEY.
"""

from __future__ import annotations

import argparse
import json
import os
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
PROCESSED = ROOT / "data" / "processed"
EXPERIMENTS = ROOT / "experiments"

DEFAULT_ENDPOINT = "https://dashscope.aliyuncs.com/compatible-mode/v1/chat/completions"
ROOT_ENV = ROOT / ".env"


def load_root_env(path: Path = ROOT_ENV) -> list[str]:
    """Load KEY=VALUE pairs from the project-root .env without overriding OS env."""
    loaded: list[str] = []
    if not path.exists():
        return loaded
    with path.open("r", encoding="utf-8") as f:
        for raw_line in f:
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            key = key.strip()
            value = value.strip().strip('"').strip("'")
            if key and key not in os.environ:
                os.environ[key] = value
                loaded.append(key)
    return loaded


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    with path.open("r", encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def append_jsonl(path: Path, row: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")


def load_done_run_ids(path: Path) -> set[str]:
    if not path.exists():
        return set()
    done = set()
    for row in read_jsonl(path):
        if row.get("run_id") and row.get("ok") and row.get("answer") and not row.get("error"):
            done.add(row["run_id"])
    return done


def is_fatal_api_error(error: str) -> bool:
    fatal_markers = (
        "AllocationQuota",
        "InvalidApiKey",
        "Invalid API-key",
        "Incorrect API key",
        "Access denied",
        "HTTP 401",
        "HTTP 403",
        "invalid_parameter_error",
        "invalid_request_error",
        "parameter.enable_thinking",
    )
    return any(marker in error for marker in fatal_markers)


def call_qwen(
    *,
    api_key: str,
    endpoint: str,
    model: str,
    prompt: str,
    temperature: float,
    timeout: int,
    enable_thinking: bool | None,
) -> dict[str, Any]:
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": "You are a careful Chinese audit-law QA assistant."},
            {"role": "user", "content": prompt},
        ],
        "temperature": temperature,
    }
    if enable_thinking is not None:
        payload["enable_thinking"] = enable_thinking
    data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    request = urllib.request.Request(
        endpoint,
        data=data,
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            raw = response.read().decode("utf-8")
            parsed = json.loads(raw)
            answer = parsed["choices"][0]["message"]["content"]
            return {
                "ok": True,
                "answer": answer,
                "raw_response": parsed,
                "error": "",
            }
    except urllib.error.HTTPError as exc:
        error_body = exc.read().decode("utf-8", errors="replace")
        return {
            "ok": False,
            "answer": "",
            "raw_response": {},
            "error": f"HTTP {exc.code}: {error_body}",
        }
    except Exception as exc:  # noqa: BLE001
        return {
            "ok": False,
            "answer": "",
            "raw_response": {},
            "error": repr(exc),
        }


def apply_prompt_controls(prompt: str, *, qwen3_no_think: bool) -> str:
    if qwen3_no_think and not prompt.lstrip().startswith("/no_think"):
        return "/no_think\n" + prompt
    return prompt


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, default=PROCESSED / "experiment_inputs_v3.jsonl")
    parser.add_argument("--output", type=Path, default=EXPERIMENTS / "qwen_baseline_outputs_clean_v3.jsonl")
    parser.add_argument("--model", default="qwen-plus")
    parser.add_argument("--endpoint", default=DEFAULT_ENDPOINT)
    parser.add_argument("--limit", type=int, default=3, help="Number of QA samples, not number of method runs.")
    parser.add_argument("--temperature", type=float, default=0.0)
    parser.add_argument("--timeout", type=int, default=120)
    parser.add_argument("--sleep", type=float, default=0.5)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument(
        "--stop-on-fatal-error",
        action="store_true",
        help="Stop immediately on quota, authorization, or access errors.",
    )
    parser.add_argument(
        "--qwen3-no-think",
        action="store_true",
        help="Prefix prompts with /no_think to disable Qwen3 thinking mode.",
    )
    args = parser.parse_args()
    input_path = args.input.resolve()
    output_path = args.output.resolve()

    loaded_env_keys = load_root_env()
    api_key = os.getenv("DASHSCOPE_API_KEY")
    if not api_key and not args.dry_run:
        raise SystemExit(
            "DASHSCOPE_API_KEY is not set. Put it in the project-root .env "
            "or set it in the current terminal."
        )

    rows = read_jsonl(input_path)
    sample_ids = []
    for row in rows:
        if row["sample_id"] not in sample_ids:
            sample_ids.append(row["sample_id"])
        if len(sample_ids) >= args.limit:
            break
    target_sample_ids = set(sample_ids)
    targets = [row for row in rows if row["sample_id"] in target_sample_ids]

    if args.dry_run:
        print(
            json.dumps(
                {
                    "input": str(input_path),
                    "target_samples": len(target_sample_ids),
                    "target_runs": len(targets),
                    "model": args.model,
                    "endpoint": args.endpoint,
                    "loaded_env_keys": loaded_env_keys,
                    "has_api_key": bool(api_key),
                    "output": str(output_path),
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        return

    done_run_ids = load_done_run_ids(output_path)
    completed = 0
    failed = 0
    skipped = 0
    for row in targets:
        if row["run_id"] in done_run_ids:
            skipped += 1
            continue
        prompt = apply_prompt_controls(row["prompt"], qwen3_no_think=args.qwen3_no_think)
        result = call_qwen(
            api_key=api_key or "",
            endpoint=args.endpoint,
            model=args.model,
            prompt=prompt,
            temperature=args.temperature,
            timeout=args.timeout,
            enable_thinking=False if args.qwen3_no_think else None,
        )
        if args.stop_on_fatal_error and not result["ok"] and is_fatal_api_error(result["error"]):
            print(
                json.dumps(
                    {
                        "fatal_error": result["error"],
                        "stopped_at_run_id": row["run_id"],
                        "completed": completed,
                        "failed": failed,
                        "skipped_existing": skipped,
                        "output": str(output_path.relative_to(ROOT)),
                    },
                    ensure_ascii=False,
                    indent=2,
                )
            )
            return
        out = {
            **{k: row.get(k) for k in ("run_id", "sample_id", "case_id", "question_type", "method", "question", "gold_answer")},
            "model": args.model,
            "ok": result["ok"],
            "answer": result["answer"],
            "error": result["error"],
            "retrieved_laws": row.get("retrieved_laws", []),
            "usage": result["raw_response"].get("usage", {}),
            "prompt_controls": {
                "qwen3_no_think": args.qwen3_no_think,
            },
        }
        append_jsonl(output_path, out)
        if result["ok"]:
            completed += 1
        else:
            failed += 1
        time.sleep(args.sleep)

    print(
        json.dumps(
            {
                "target_samples": len(target_sample_ids),
                "target_runs": len(targets),
                "completed": completed,
                "failed": failed,
                "skipped_existing": skipped,
                "output": str(output_path.relative_to(ROOT)),
            },
            ensure_ascii=False,
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
