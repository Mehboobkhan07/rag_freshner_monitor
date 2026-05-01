ANSWER_PROMPT = """You answer from a monitored RAG knowledge base.

Use only the provided sources. Prefer fresh, latest-version sources. If stale or contradictory sources are present, mention the warning briefly.

Question:
{question}

Sources:
{sources}

Return a concise answer.
"""

