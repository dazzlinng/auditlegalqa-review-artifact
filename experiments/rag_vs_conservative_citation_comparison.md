# RAG vs Conservative Citation Comparison

This comparison uses manual evaluation fields. If conservative rows are not yet scored, missing counts indicate that rates should not be interpreted.

| Variant | Rows | Correctness | Groundedness | Hallucination | Citation presence | Source validity | Applicability | Citation accuracy | Citation decision quality | Over-citation |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| rag | 55 | 74.6% | 98.2% | 16.4% | NA | NA | NA | 22.6% | NA | 0.0% |
| rag_conservative | 55 | 83.6% | 100.0% | 0.0% | 58.2% | 100.0% | 46.9% | 46.9% | 69.1% | 12.7% |
