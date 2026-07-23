"""
Two LangGraph graphs power this system:

1. extraction_graph:  source_text -> extracted_fields
   Single node today, but kept as a graph (not a bare function call) so it's
   trivial to insert e.g. an OCR-cleanup node or a validation/retry node later
   without changing the router.

2. analysis_graph: fields (+ existing_complaints for dup-check) -> fan out to
   four independent bonus-feature nodes, then aggregate. Modeled as:

              ┌─> completeness_node ───────┐
              │                            │
   START ─────┼─> risk_classification_node ┼──> aggregate_node ──> END
              │                            │
              ├─> root_cause_capa_node     │
              │                            │
              └─> summary_node ────────────┘
              └─> duplicate_detection_node ┘

   Each node only reads `fields`/`existing_complaints` and writes its own key,
   so they can run independently - LangGraph merges their partial updates into
   one shared state automatically.
"""
from typing import TypedDict, Optional, Any
from langgraph.graph import StateGraph, END

from app.agents.nodes import (
    extract_node,
    completeness_node,
    risk_classification_node,
    root_cause_capa_node,
    summary_node,
    duplicate_detection_node,
)


# ---------------- Extraction graph ----------------

class ExtractionState(TypedDict, total=False):
    source_text: str
    extracted_fields: dict


def build_extraction_graph():
    graph = StateGraph(ExtractionState)
    graph.add_node("extract", extract_node)
    graph.set_entry_point("extract")
    graph.add_edge("extract", END)
    return graph.compile()


extraction_graph = build_extraction_graph()


# ---------------- Analysis graph ----------------

class AnalysisState(TypedDict, total=False):
    fields: dict
    existing_complaints: list
    completeness: dict
    risk_classification: dict
    root_cause_suggestion: str
    capa_recommendation: str
    summary: str
    duplicate_matches: list




def build_analysis_graph():
    graph = StateGraph(AnalysisState)
    graph.add_node("completeness_check", completeness_node)
    graph.add_node("risk_check", risk_classification_node)
    graph.add_node("root_cause_capa", root_cause_capa_node)
    graph.add_node("summary_check", summary_node)
    graph.add_node("duplicate_detection", duplicate_detection_node)
    

    # True fan-out from the graph's virtual START into all four independent
    # nodes, then fan-in to "aggregate" - LangGraph only runs "aggregate" once
    # every incoming edge has completed, matching the diagram above.
    for node_name in [
        "completeness_check", "risk_check", "root_cause_capa",
        "summary_check", "duplicate_detection",
    ]:
        graph.set_entry_point(node_name)
        graph.add_edge(node_name, END)
    return graph.compile()


analysis_graph = build_analysis_graph()
