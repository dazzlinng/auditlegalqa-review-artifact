# AuditLegalQA Anonymous Review Artifact

This repository is an anonymized review artifact for a BESC double-blind submission. It contains code, prompts, released derived data, provenance metadata, anonymized model outputs, manual evaluation labels/scores, and aggregate summaries for a small public-sector audit QA benchmark.

## What Is Included

- Construction, retrieval, prompt-building, model-running, and evaluation scripts.
- Prompt templates for Direct, CoT, RAG, and conservative citation settings where applicable.
- Released QA annotations and review labels for the 55 reviewed evaluation samples.
- Source metadata in `metadata/source_manifest.csv` and sample provenance in `metadata/sample_to_source_map.csv`.
- Sanitized retrieval previews, experiment-input metadata, anonymized model outputs, manual evaluation labels/scores, and aggregate result summaries.

The anonymous artifact does not directly redistribute the full raw public audit case texts or the full raw law/material texts. Full source texts are represented through source metadata, sample-to-source maps, selected retrieval excerpts, and reconstruction scripts/instructions.

## Reproducibility Scope

Fully reproducible from released files:

- Regenerate reported aggregate tables from released outputs and summaries.
- Recompute manual-evaluation summaries from released manual labels/scores.
- Recompute the original RAG vs conservative citation comparison from released evaluation files.
- Inspect released QA annotations, retrieval metadata, model answers, and evaluation scores.

Partially reproducible:

- Retrieval previews and full experiment prompts can be reconstructed only after obtaining the public raw source texts, because full source text is omitted from this anonymous artifact.
- Model outputs can be regenerated only with a valid `DASHSCOPE_API_KEY`, network access, and the same Qwen3-32B service behavior.
- Manual evaluation labels/scores are released for auditability, but reproducing them from scratch requires new human annotation.

Reproducible after obtaining sources:

- Full normalization from raw public audit cases and law/material texts, using the scripts and source metadata provided here.

## Key Data Sizes

- 296 public audit and rectification cases in the source collection.
- 2,447 article-level audit-law or audit-related material records.
- 55 manually reviewed evaluation QA samples.
- 165 main Direct/CoT/RAG model outputs.
- 55 conservative RAG diagnostic model outputs.

## Regenerating Aggregate Tables

Run these commands from the repository root:

```powershell
python scripts/summarize_manual_eval.py --input experiments/manual_eval_qwen3_32b_reviewed_keep_v3.csv --json-output reproduced/manual_eval_summary_qwen3_32b_reviewed_keep_v3.json --csv-output reproduced/manual_eval_summary_qwen3_32b_reviewed_keep_v3.csv

python scripts/summarize_manual_eval.py --input experiments/manual_eval_qwen3_32b_reviewed_keep_v3_rag_conservative.csv --json-output reproduced/manual_eval_summary_qwen3_32b_reviewed_keep_v3_rag_conservative.json --csv-output reproduced/manual_eval_summary_qwen3_32b_reviewed_keep_v3_rag_conservative.csv

python scripts/compare_rag_citation_variants.py --original experiments/manual_eval_qwen3_32b_reviewed_keep_v3.csv --conservative experiments/manual_eval_qwen3_32b_reviewed_keep_v3_rag_conservative.csv --csv-output reproduced/rag_vs_conservative_citation_comparison.csv --md-output reproduced/rag_vs_conservative_citation_comparison.md
```

The regenerated files should match the released aggregate summaries up to path metadata and formatting.

## Regenerating Model Outputs

Exact model-output regeneration requires the full source-text prompts, a DashScope-compatible API key, network access, and comparable Qwen3-32B service behavior:

```powershell
$env:DASHSCOPE_API_KEY="..."
python scripts/run_qwen_baselines.py --input data/processed/experiment_inputs_reviewed_keep_v3.jsonl --output reproduced/qwen_outputs.jsonl --model qwen3-32b --qwen3-no-think --stop-on-fatal-error
```

The `data/released/*_public.jsonl` files in this anonymous artifact are inspection metadata, not direct model-run inputs, because prompt bodies containing full source text are omitted. Reconstruct `data/processed/experiment_inputs_reviewed_keep_v3.jsonl` from public source texts before rerunning the model.

## Data Use Notes

The benchmark is intended for research on audit-case question answering and retrieval-supported legal grounding. The source documents are public, but public availability does not automatically imply unrestricted redistribution of full text. This anonymous artifact therefore releases derived annotations and provenance metadata while withholding full raw source text pending post-acceptance licensing and privacy review.
