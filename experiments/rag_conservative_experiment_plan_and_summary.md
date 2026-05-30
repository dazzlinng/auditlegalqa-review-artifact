# RAG-Conservative Citation Experiment Plan and Summary

## Motivation

The main reviewed-keep experiment shows that RAG improves factual grounding and
reduces hallucination compared with CoT, but citation accuracy remains weak.
The current RAG citation accuracy is low because BM25 retrieval often returns
materials that are topically related but not directly applicable to the audited
case.

This supplementary experiment is a prompt-level diagnostic experiment. It does
not replace the main Direct/CoT/RAG results. The conservative outputs have now
been generated and manually evaluated on the same 55 reviewed `keep=yes`
samples, so the results can be used as an auxiliary diagnostic comparison.

## Why Citation Accuracy Needs Decomposition

A single `citation_accuracy` field mixes several different phenomena:

- the model may cite a fabricated source;
- the model may cite a real retrieved source that is legally inapplicable;
- the retrieved source may be generally related but fail jurisdiction, time,
  object, or issue checks;
- the question may not require citation at all;
- the model may correctly refuse to cite because retrieved materials are
  insufficient.

The v2 evaluation therefore splits citation behavior into source validity,
legal applicability, final accuracy, and citation decision quality.

## New Citation Metrics

| Metric | Purpose |
|---|---|
| `citation_presence` | Whether the answer contains a legal/material citation. |
| `citation_source_validity` | Whether the cited source exists in retrieved/input context. |
| `citation_applicability` | Whether the source directly applies to the case. |
| `citation_accuracy` | Final citation correctness derived from source validity and applicability. |
| `citation_decision_quality` | Whether the model made the right cite-or-refuse decision. |
| `citation_error_type` | Error taxonomy label for analysis. |

`citation_decision_quality` is especially important for `law_grounding_qa`: a
well-reasoned refusal to cite inapplicable retrieved material should not be
treated as a citation failure.

## Conservative Citation Prompt Design

The `rag_conservative` prompt still uses the same BM25 retrieved laws/materials
as the original RAG baseline, but it adds a strict applicability gate:

- cite only retrieved laws/materials that directly support the case facts and
  conclusion;
- do not cite materials that are merely broad, topical, or generally related;
- check jurisdiction, temporal applicability, regulated object, issue type, and
  direct article support before citation;
- for `fact_qa`, `amount_qa`, and `conclusion_qa`, do not add legal citation
  unless the question requires it;
- for `law_grounding_qa`, if no direct law is available, explain the useful case
  facts for future legal search and why the retrieved material is insufficient;
- never invent law titles, article numbers, document names, or facts.

## New Files

Scripts:

- `scripts/build_conservative_rag_inputs.py`
- `scripts/extract_success_jsonl.py`
- `scripts/build_manual_eval_sheet.py`
- `scripts/summarize_manual_eval.py`
- `scripts/analyze_rag_citation_errors.py`
- `scripts/compare_rag_citation_variants.py`

Generated or planned artifacts:

- `data/processed/experiment_inputs_reviewed_keep_v3_rag_conservative.jsonl`
- `experiments/qwen_baseline_outputs_qwen3_32b_reviewed_keep_v3_rag_conservative_clean.jsonl`
- `experiments/qwen_baseline_outputs_qwen3_32b_reviewed_keep_v3_rag_conservative_success.jsonl`
- `experiments/manual_eval_qwen3_32b_reviewed_keep_v3_rag_conservative.csv`
- `experiments/manual_eval_summary_qwen3_32b_reviewed_keep_v3_rag_conservative.json`
- `experiments/manual_eval_summary_qwen3_32b_reviewed_keep_v3_rag_conservative.csv`
- `experiments/citation_eval_guidelines_v2.md`
- `experiments/citation_error_analysis_rag_v3.csv`
- `experiments/citation_error_analysis_rag_v3.md`
- `experiments/rag_vs_conservative_citation_comparison.csv`
- `experiments/rag_vs_conservative_citation_comparison.md`

## Completed Results

The conservative run contains 55 successful `rag_conservative` outputs. The
manual evaluation sheet is complete and includes the new `retrieved_laws` and
`citation_decision_quality` fields.

Overall conservative RAG results:

- Correctness: 46/55 = 83.6%.
- Groundedness: 55/55 = 100.0%.
- Hallucination: 0/55 = 0.0%.
- Amount accuracy on amount-scored rows: 7/16 = 43.8%.
- Citation presence: 32/55 = 58.2%.
- Citation source validity on cited rows: 32/32 = 100.0%.
- Citation applicability on cited rows: 15/32 = 46.9%.
- Citation accuracy on cited rows: 15/32 = 46.9%.
- Citation decision quality: 38/55 = 69.1%.
- Over-citation rate: 7/55 = 12.7%.

Compared with the original RAG baseline, conservative prompting improves the
measured citation accuracy from 12/53 = 22.6% to 15/32 = 46.9% on scored/cited
rows. This should be interpreted cautiously because the denominator changes:
the conservative prompt cites fewer materials and correctly refuses citation in
23 rows. The most important finding is not simply "better citation accuracy";
it is that conservative prompting separates two phenomena: whether the model
can avoid unnecessary citation, and whether retrieved materials are legally
applicable when cited.

The source-validity result is especially informative. In the conservative run,
all final citations that were counted as citations came from retrieved/input
context, so the remaining citation failures are mostly applicability failures,
not fabricated-source failures. This supports the paper's argument that BM25
retrieval can improve answer grounding but does not guarantee legal
applicability.

## Commands

Generate conservative inputs:

```powershell
cd "<REPOSITORY_ROOT>"
python scripts\build_conservative_rag_inputs.py --samples data\processed\test_samples_reviewed_keep_v3.jsonl --retrieval data\processed\retrieval_preview_reviewed_keep_v3.jsonl --output data\processed\experiment_inputs_reviewed_keep_v3_rag_conservative.jsonl
```

Run Qwen locally after turning VPN off:

```powershell
cd "<REPOSITORY_ROOT>"
python scripts\run_qwen_baselines.py --input data\processed\experiment_inputs_reviewed_keep_v3_rag_conservative.jsonl --output experiments\qwen_baseline_outputs_qwen3_32b_reviewed_keep_v3_rag_conservative_clean.jsonl --model qwen3-32b --limit 55 --qwen3-no-think --sleep 8 --timeout 240 --stop-on-fatal-error
```

Extract success-only rows:

```powershell
cd "<REPOSITORY_ROOT>"
python scripts\extract_success_jsonl.py --input experiments\qwen_baseline_outputs_qwen3_32b_reviewed_keep_v3_rag_conservative_clean.jsonl --output experiments\qwen_baseline_outputs_qwen3_32b_reviewed_keep_v3_rag_conservative_success.jsonl
```

Create manual evaluation sheet:

```powershell
cd "<REPOSITORY_ROOT>"
python scripts\build_manual_eval_sheet.py --outputs experiments\qwen_baseline_outputs_qwen3_32b_reviewed_keep_v3_rag_conservative_success.jsonl --output experiments\manual_eval_qwen3_32b_reviewed_keep_v3_rag_conservative.csv
```

If model outputs have not been generated yet, create a blank sheet from inputs:

```powershell
cd "<REPOSITORY_ROOT>"
python scripts\build_manual_eval_sheet.py --outputs experiments\qwen_baseline_outputs_qwen3_32b_reviewed_keep_v3_rag_conservative_success.jsonl --inputs data\processed\experiment_inputs_reviewed_keep_v3_rag_conservative.jsonl --output experiments\manual_eval_qwen3_32b_reviewed_keep_v3_rag_conservative.csv
```

After manual scoring:

```powershell
cd "<REPOSITORY_ROOT>"
python scripts\summarize_manual_eval.py --input experiments\manual_eval_qwen3_32b_reviewed_keep_v3_rag_conservative.csv --json-output experiments\manual_eval_summary_qwen3_32b_reviewed_keep_v3_rag_conservative.json --csv-output experiments\manual_eval_summary_qwen3_32b_reviewed_keep_v3_rag_conservative.csv
```

Compare original RAG and conservative RAG:

```powershell
cd "<REPOSITORY_ROOT>"
python scripts\compare_rag_citation_variants.py --original experiments\manual_eval_qwen3_32b_reviewed_keep_v3.csv --conservative experiments\manual_eval_qwen3_32b_reviewed_keep_v3_rag_conservative.csv --csv-output experiments\rag_vs_conservative_citation_comparison.csv --md-output experiments\rag_vs_conservative_citation_comparison.md
```

## Manual Evaluation Steps

1. Run the conservative Qwen command and extract success-only rows.
2. Build `experiments/manual_eval_qwen3_32b_reviewed_keep_v3_rag_conservative.csv`.
3. Fill correctness, groundedness, hallucination, amount accuracy, and citation
   fields.
4. Use `retrieved_laws` to verify whether each cited source exists.
5. Judge applicability separately from source validity.
6. Mark correct refusal with `citation_decision_quality=1`, `citation_accuracy=NA`,
   and `citation_error_type=no_direct_law_found`.
7. Run the summary and comparison scripts.

## Citation Error Taxonomy

The analysis uses:

- `jurisdiction_mismatch`
- `temporal_mismatch`
- `object_mismatch`
- `issue_mismatch`
- `overly_general`
- `retrieved_but_inapplicable`
- `unsupported_or_fabricated`
- `over_citation`
- `no_direct_law_found`
- `needs_manual_review`

## Paper Wording Draft

RAG improves factual grounding and reduces hallucination compared with CoT, but
BM25 retrieval does not guarantee legally applicable citations. Many retrieved
materials are only topically related and fail jurisdictional, temporal,
object-level, or issue-specific applicability checks. We therefore introduce a
conservative citation prompt and decompose citation accuracy into source
validity and legal applicability, in order to distinguish answer grounding from
precise legal citation.

The conservative citation experiment suggests that stricter citation
instructions can reduce forced legal citation and improve citation accuracy
among cited answers, but it does not solve legal citation. The remaining errors
are dominated by applicability failures: retrieved materials may be real and
topically relevant, yet fail jurisdictional, temporal, object-level, or
issue-specific checks. This supports treating conservative RAG as an
error-analysis and prompt-level diagnostic experiment rather than as a new
complex agent method.
