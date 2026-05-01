COVERAGE_GAP_PROMPT = """You are a RAG coverage gap analyst.

Given the following document update and the current indexed topics, identify missing knowledge areas.

Document Update:
{document_update}

Indexed Topics:
{indexed_topics}

Return JSON only:
{{
  "coverage_gaps": [
    {{
      "topic": "",
      "reason": "",
      "priority": "low | medium | high"
    }}
  ]
}}
"""

