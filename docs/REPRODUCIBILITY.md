# Reproducibility Notes

The released manual evaluation CSV files are the source of the aggregate tables. Use `scripts/summarize_manual_eval.py` and `scripts/compare_rag_citation_variants.py` to regenerate reported aggregate tables from released outputs and summaries.

Exact model-output regeneration is not guaranteed from this anonymous artifact alone because full source-text prompts are withheld and Qwen3-32B API behavior may vary over time. The released outputs and manual scores are therefore the stable basis for reproducing reported aggregate metrics.
