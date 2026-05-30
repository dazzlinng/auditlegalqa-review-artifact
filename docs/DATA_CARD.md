# Data Card

## Dataset

AuditLegalQA is a small, manually screened public-sector audit QA benchmark. It evaluates fact understanding, amount extraction, conclusion summarization, and legal-issue cue extraction over public audit and rectification cases, with retrieved audit-law materials used as supporting evidence in RAG settings.

## Sources

The source collection contains public audit cases, rectification materials, and audit-law or audit-related materials. The anonymous artifact provides source metadata and sample provenance maps instead of redistributing full raw texts.

## Released Fields

Released QA files include sample IDs, case IDs, question types, questions, gold answers, amount answers where applicable, manual review labels, and source/provenance metadata. Released model-output and evaluation files include anonymized outputs and manual labels/scores used for reported aggregate tables.

## Withheld Fields

Full case text and full law/material article text are omitted from the anonymous artifact. Prompt bodies containing source text are also omitted; prompt templates and reconstruction scripts are released.

## Limitations

The benchmark is small and should be treated as a preliminary dataset and diagnostic benchmark. Legal-issue cue extraction is not verified statutory citation performance. Citation applicability remains difficult, and amount extraction is a major error source.
