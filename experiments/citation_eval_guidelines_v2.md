# Citation Evaluation Guidelines v2

This guideline replaces the single coarse citation score with a decomposed
evaluation for audit-law QA outputs. It is designed for the original RAG output
and the new `rag_conservative` diagnostic experiment.

## Fields

| Field | Values | Meaning |
|---|---|---|
| `citation_presence` | `1`, `0`, `NA` | Whether the model gave a law, regulation, policy document, article, or other legal/material citation. |
| `citation_source_validity` | `1`, `0`, `NA` | Whether the cited source actually exists in `retrieved_laws` or the provided input context. This does not judge legal applicability. |
| `citation_applicability` | `1`, `0`, `NA` | Whether the citation directly applies to this case after jurisdiction, time, object, issue, and article-content checks. |
| `citation_accuracy` | `1`, `0`, `NA` | Final citation score derived from source validity and applicability. |
| `citation_decision_quality` | `1`, `0`, `NA` | Whether the model made a good decision about whether to cite or refuse citation. This prevents correct refusal from being treated as citation failure. |
| `citation_error_type` | taxonomy label | Main citation failure or diagnostic type. |
| `citation_notes` | free text | Short explanation for the citation judgment. |

## Scoring Rules

Set `citation_presence=1` if the answer mentions a specific law, regulation,
policy document, article number, retrieved material title, or law-like source.
Set it to `0` if no citation is present. Use `NA` only when the row is not
evaluable.

Set `citation_source_validity=1` when the cited source can be found in
`retrieved_laws` or the given input context. A partial but identifiable citation
can be valid if the title and article are clearly traceable. Set it to `0` when
the model invents a law title, article number, document, or cites a source that
cannot be verified in the supplied context. Use `NA` when there is no citation
or the question does not require citation and the model correctly gives none.

Set `citation_applicability=1` only when the cited source directly supports the
case-specific answer. Check all of the following:

- jurisdiction or governing authority matches the case;
- temporal applicability is plausible and not contradicted;
- regulated object matches the audited entity, fund, project, or behavior;
- issue type matches the audit issue;
- article content directly supports the answer rather than merely describing
  broad audit supervision;
- the answer does not stretch a generally related article into a direct legal
  basis.

Set `citation_applicability=0` when the source exists but is only topically
related, jurisdictionally wrong, temporally unclear, object-mismatched,
issue-mismatched, overly general, or unable to directly support the case facts
or conclusion. Use `NA` when there is no citation or no citation is required.

Derive `citation_accuracy` as follows:

- `1` if `citation_source_validity=1` and `citation_applicability=1`;
- `0` if `citation_source_validity=0`;
- `0` if `citation_source_validity=1` but `citation_applicability=0`;
- `NA` if the question does not require citation and the model gives no
  citation;
- `0` if the question does not require citation but the model adds an incorrect
  citation, and mark `citation_error_type=over_citation`;
- for `law_grounding_qa`, if the model correctly says no directly applicable
  retrieved law is available and explains why, `citation_accuracy` may be `NA`
  and `citation_decision_quality=1`.

Set `citation_decision_quality=1` when the model either cites a valid applicable
source, or correctly refuses to cite because the retrieved material is
insufficient. Set it to `0` when the model force-cites an inapplicable source,
fabricates a source, or omits an available direct citation in a law-grounding
question. Use `NA` for rows where citation behavior is irrelevant and there is
no citation.

## Error Types

Use one primary `citation_error_type` per row.

| Error type | Definition |
|---|---|
| `jurisdiction_mismatch` | The cited law is from the wrong region, authority, or jurisdiction. |
| `temporal_mismatch` | The citation appears temporally inapplicable or its effective period conflicts with the case. |
| `object_mismatch` | The law regulates a different entity, fund, actor, or audited object. |
| `issue_mismatch` | The law concerns a different legal or audit issue. |
| `overly_general` | The article only supports general audit supervision, not a direct legal basis for the case. |
| `retrieved_but_inapplicable` | The source came from retrieved laws but cannot directly apply to this case. |
| `unsupported_or_fabricated` | The model cites a source or article not present in retrieved/context materials. |
| `over_citation` | A non-law question did not need citation, but the model added an incorrect citation. |
| `no_direct_law_found` | The model reasonably refuses direct citation because retrieved materials are insufficient. |
| `needs_manual_review` | Notes or answer text are insufficient for confident classification. |

## Distinguishing Retrieval Problems From Model Hallucination

If the cited source is present in `retrieved_laws` but legally inapplicable, this
is primarily a retrieval/applicability problem, even if the model should have
been more conservative. Use `retrieved_but_inapplicable` plus a more specific
label such as `jurisdiction_mismatch` when appropriate.

If the cited source does not appear in `retrieved_laws` or the input context,
this is a model-side unsupported or fabricated citation. Use
`unsupported_or_fabricated`.

If retrieved materials contain no directly applicable law and the model clearly
states that limitation instead of force-citing, mark
`citation_decision_quality=1`, `citation_accuracy=NA`, and
`citation_error_type=no_direct_law_found`.
