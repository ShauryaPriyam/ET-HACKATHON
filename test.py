from rag_agent import _call_groq, RISK_SIGNAL_SCHEMA_PROMPT
prompt = RISK_SIGNAL_SCHEMA_PROMPT.replace('__EVIDENCE__', 'Iran naval exercises near the Strait of Hormuz.')
result = _call_groq(prompt)
print(result)