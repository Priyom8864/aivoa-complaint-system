"""
Each function here is one LangGraph node. They're kept as plain functions
that take the shared graph state (a dict) and return a partial update to it -
this is the standard LangGraph node signature.

Nodes are intentionally single-purpose so the graph (see graph.py) reads like
a flowchart of the actual complaint-handling workflow:

    extract -> (completeness | risk | root_cause_capa | summary | duplicate) -> aggregate
"""
from difflib import SequenceMatcher

from app.agents.groq_client import call_json
from app.agents import prompts

REQUIRED_FIELDS = [
    "complaint_source", "customer_name", "product_name", "batch_lot_number",
    "complaint_type", "detailed_description", "initial_severity", "priority",
]


def extract_node(state: dict) -> dict:
    """Turns raw pasted/uploaded complaint text into structured form fields."""
    raw_text = state["source_text"]
    result = call_json(prompts.EXTRACTION_SYSTEM_PROMPT, raw_text)
    fields = result.get("fields", result)  # tolerate model wrapping or not wrapping
    return {"extracted_fields": fields}


def completeness_node(state: dict) -> dict:
    """Rule-based required-field check + a short LLM explanation of what's missing and why it matters."""
    fields = state["fields"]
    missing = [f for f in REQUIRED_FIELDS if not fields.get(f)]
    score = round(100 * (len(REQUIRED_FIELDS) - len(missing)) / len(REQUIRED_FIELDS))

    explanation = ""
    if missing:
        result = call_json(
            prompts.COMPLETENESS_SYSTEM_PROMPT,
            f"Missing fields: {missing}\nCurrent complaint data: {fields}",
        )
        explanation = result.get("explanation", "")

    return {
        "completeness": {
            "score": score,
            "missing_fields": missing,
            "explanation": explanation,
        }
    }


def risk_classification_node(state: dict) -> dict:
    """LLM classifies patient/business risk level based on complaint content - independent of the human-entered severity/priority."""
    fields = state["fields"]
    result = call_json(
        prompts.RISK_SYSTEM_PROMPT,
        f"Complaint details: {fields}",
    )
    return {
        "risk_classification": {
            "level": result.get("risk_level", "Unclassified"),
            "reasoning": result.get("reasoning", ""),
        }
    }


def root_cause_capa_node(state: dict) -> dict:
    """Suggests a plausible root cause and a first-pass CAPA (Corrective and Preventive Action)."""
    fields = state["fields"]
    result = call_json(
        prompts.ROOT_CAUSE_CAPA_SYSTEM_PROMPT,
        f"Complaint details: {fields}",
    )
    return {
        "root_cause_suggestion": result.get("root_cause", ""),
        "capa_recommendation": result.get("capa_recommendation", ""),
    }


def summary_node(state: dict) -> dict:
    """One-paragraph QA-review-ready summary."""
    fields = state["fields"]
    result = call_json(
        prompts.SUMMARY_SYSTEM_PROMPT,
        f"Complaint details: {fields}",
    )
    return {"summary": result.get("summary", "")}


def duplicate_detection_node(state: dict) -> dict:
    """
    Lightweight duplicate detection: compares this complaint's description + batch
    against existing complaints' text using string similarity, then asks the LLM
    to confirm on the top candidates only (keeps this fast/cheap - no vector DB
    required for an assessment project, per the doc: 'production-grade ... is not required').
    """
    fields = state["fields"]
    existing = state.get("existing_complaints", [])  # list of {id, batch_lot_number, detailed_description}
    target_text = f"{fields.get('batch_lot_number','')} {fields.get('detailed_description','')}".lower()

    scored = []
    for c in existing:
        candidate_text = f"{c.get('batch_lot_number','')} {c.get('detailed_description','')}".lower()
        if not candidate_text.strip():
            continue
        ratio = SequenceMatcher(None, target_text, candidate_text).ratio()
        if ratio > 0.55:
            scored.append({"id": c["id"], "similarity": round(ratio, 2)})

    scored.sort(key=lambda x: x["similarity"], reverse=True)
    top = scored[:3]

    if not top:
        return {"duplicate_matches": []}

    # Confirm with LLM only for the shortlisted candidates
    result = call_json(
        prompts.DUPLICATE_SYSTEM_PROMPT,
        f"New complaint: {fields}\nCandidates: {top}\nCandidate details: "
        f"{[c for c in existing if c['id'] in [t['id'] for t in top]]}",
    )
    return {"duplicate_matches": result.get("matches", top)}
