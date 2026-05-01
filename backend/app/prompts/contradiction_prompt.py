CONTRADICTION_PROMPT = """You are a knowledge base consistency auditor.

Compare the following two chunks.

Chunk A:
{chunk_a}

Chunk B:
{chunk_b}

Classify the relationship as:
- contradiction
- agreement
- neutral

Return JSON only:
{{
  "relationship": "",
  "severity": "low | medium | high",
  "topic": "",
  "explanation": "",
  "recommended_action": ""
}}
"""

