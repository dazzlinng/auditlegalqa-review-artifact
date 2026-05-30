# Annotation Prompt

Use this prompt to convert one audit case into structured annotation. The output must be valid JSON.

## Prompt

You are annotating audit legal reasoning data. Given an audit case and optional relevant regulation articles, extract structured fields and create high-quality QA samples.

Requirements:

- Do not invent facts not present in the case.
- Preserve exact monetary values and units.
- If a law article is not provided or cannot be determined, write `unknown`.
- Each QA answer must cite evidence from either the case text or regulation text.
- The output must be valid JSON.

Input:

```text
CASE_TEXT:
{case_text}

REGULATION_TEXT:
{regulation_text}
```

Output JSON schema:

```json
{
  "case_id": "",
  "case_summary": "",
  "entities": [],
  "amounts": [
    {
      "type": "",
      "value": "",
      "unit": "",
      "evidence_span": ""
    }
  ],
  "violation_types": [],
  "applicable_laws": [
    {
      "law_id": "",
      "law_title": "",
      "article": "",
      "reason": ""
    }
  ],
  "qa_pairs": [
    {
      "question_type": "",
      "question": "",
      "answer": "",
      "evidence_laws": [],
      "evidence_case_spans": [],
      "reasoning": ""
    }
  ],
  "quality_notes": []
}
```

