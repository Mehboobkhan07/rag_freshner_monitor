REPORT_PROMPT = """You are a RAG quality report generator.

Create a concise technical report based on:

Freshness Score:
{freshness_score}

Contradictions:
{contradictions}

Coverage Gaps:
{coverage_gaps}

Retrieval Evaluation:
{retrieval_results}

Return JSON only:
{{
  "risk_level": "",
  "summary": "",
  "recommended_actions": []
}}
"""

