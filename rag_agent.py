"""
RAG + LLM signal extraction pipeline.

Flow: query -> Tavily web search (or local corpus fallback) -> TF-IDF retrieval of
top-k relevant snippets -> Groq structured JSON extraction -> Gemini as a fallback
if Groq fails or returns invalid JSON.

All external calls are wrapped so the app degrades gracefully to rule-based mock
behaviour if API keys are missing or a network call fails -- critical for a live
demo where you cannot afford a blank screen because wifi hiccuped.
"""
import os
import re
import json
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from data import NEWS_CORPUS, CORRIDORS
from dotenv import load_dotenv
load_dotenv()

TAVILY_API_KEY = os.environ.get("TAVILY_API_KEY", "")
GROQ_API_KEY = os.environ.get("GROQ_API_KEY", "")
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "")
RISK_SIGNAL_SCHEMA_PROMPT = """You are an energy market and geopolitical risk analyst.
Given the evidence snippets below, extract a single structured risk signal.

Respond with ONLY a JSON object, no other text, no markdown fences, matching exactly:
{
  "corridor": one of ["Strait of Hormuz", "Bab-el-Mandeb/Red Sea", "Cape of Good Hope", "Malacca Strait", "Atlantic (US Gulf)"],
  "risk_level": one of ["Low", "Medium", "High", "Critical"],
  "capacity_cut_pct": integer 0-100 estimate of corridor capacity impact,
  "probability": float 0.0-1.0,
  "summary": short one-sentence analysis
}

Evidence:
__EVIDENCE__
"""


def tavily_search(query, max_results=5):
    """Live web search via Tavily if a key is set, else fall back to the local corpus."""
    if TAVILY_API_KEY:
        try:
            from tavily import TavilyClient
            client = TavilyClient(api_key=TAVILY_API_KEY)
            res = client.search(query=query, max_results=max_results)
            return [{"source": r.get("url", "web"), "text": r.get("content", "")}
                    for r in res.get("results", [])]
        except Exception as e:
            return _corpus_fallback(query, note=f"Tavily call failed ({e}), using local corpus")
    return _corpus_fallback(query)


def _corpus_fallback(query, note="No TAVILY_API_KEY set, using curated local corpus"):
    return [{"source": c["source"], "text": c["text"], "_note": note} for c in NEWS_CORPUS]


def retrieve_relevant(query, documents, top_k=3):
    """TF-IDF + cosine similarity retrieval over the candidate documents (the RAG step)."""
    texts = [d["text"] for d in documents]
    if len(texts) == 0:
        return []
    vectorizer = TfidfVectorizer(stop_words="english")
    try:
        matrix = vectorizer.fit_transform(texts + [query])
    except ValueError:
        return documents[:top_k]
    sims = cosine_similarity(matrix[-1], matrix[:-1]).flatten()
    ranked_idx = sims.argsort()[::-1][:top_k]
    return [{**documents[i], "relevance": round(float(sims[i]), 3)} for i in ranked_idx]


def _extract_json(text):
    """Pull a JSON object out of an LLM response, tolerating stray text/fences."""
    text = text.strip()
    text = re.sub(r"^```(json)?", "", text).strip()
    text = re.sub(r"```$", "", text).strip()
    match = re.search(r"\{.*\}", text, re.DOTALL)
    if match:
        return json.loads(match.group(0))
    return json.loads(text)


def _call_groq(prompt):
    from groq import Groq
    client = Groq(api_key=GROQ_API_KEY)
    resp = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[{"role": "user", "content": prompt}],
        temperature=0,
    )
    return resp.choices[0].message.content


def _call_gemini(prompt):
    import google.generativeai as genai
    genai.configure(api_key=GEMINI_API_KEY)
    model = genai.GenerativeModel("gemini-1.5-flash")
    resp = model.generate_content(prompt)
    return resp.text


def _rule_based_fallback(evidence_snippets):
    """Deterministic keyword classifier used when no LLM key is available or both
    LLM calls fail. Keeps the demo alive with a defensible, explainable result."""
    text = " ".join(s["text"].lower() for s in evidence_snippets)
    corridor_keywords = {
        "Strait of Hormuz": ["hormuz", "iran", "persian gulf"],
        "Bab-el-Mandeb/Red Sea": ["red sea", "houthi", "bab-el-mandeb", "suez"],
        "Cape of Good Hope": ["cape of good hope", "cape route"],
        "Malacca Strait": ["malacca", "singapore strait"],
        "Atlantic (US Gulf)": ["us gulf", "gulf of mexico", "hurricane"],
    }
    best_corridor, best_hits = "Strait of Hormuz", 0
    for corridor, kws in corridor_keywords.items():
        hits = sum(text.count(k) for k in kws)
        if hits > best_hits:
            best_corridor, best_hits = corridor, hits

    severity_words = {"attack": 30, "strike": 25, "sanctions": 15, "exercises": 10,
                       "congestion": 15, "aground": 20, "cut": 15}
    cut = min(80, 10 + sum(v for w, v in severity_words.items() if w in text))
    risk_level = "Critical" if cut > 50 else "High" if cut > 25 else "Medium"

    return {
        "corridor": best_corridor, "risk_level": risk_level, "capacity_cut_pct": cut,
        "probability": round(min(0.95, 0.4 + best_hits * 0.08), 2),
        "summary": f"Keyword-based classification from {len(evidence_snippets)} retrieved snippets "
                   f"(no LLM key active) -- corridor selected by keyword frequency match.",
        "_method": "rule_based_fallback",
    }


def extract_risk_signal(query, top_k=3):
    """
    Full pipeline: search -> retrieve -> LLM structured extraction (Groq, then Gemini
    fallback, then rule-based fallback). Returns (risk_signal_dict, evidence_used).
    """
    documents = tavily_search(query)
    evidence = retrieve_relevant(query, documents, top_k=top_k)
    evidence_text = "\n".join(f"- [{e['source']}] {e['text']}" for e in evidence)
    prompt = RISK_SIGNAL_SCHEMA_PROMPT.replace("__EVIDENCE__", evidence_text)

    if GROQ_API_KEY:
        try:
            raw = _call_groq(prompt)
            signal = _extract_json(raw)
            signal["_method"] = "groq"
            return signal, evidence
        except Exception:
            pass

    if GEMINI_API_KEY:
        try:
            raw = _call_gemini(prompt)
            signal = _extract_json(raw)
            signal["_method"] = "gemini_fallback"
            return signal, evidence
        except Exception:
            pass

    return _rule_based_fallback(evidence), evidence
