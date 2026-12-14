from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph

from app.agents.lead_qualification.extractor import LeadExtractor
from app.agents.lead_qualification.nodes import LeadQualificationNodes
from app.agents.lead_qualification.routing import route_qualification
from app.agents.lead_qualification.state import AgentState


def build_lead_qualification_graph(
    extractor: LeadExtractor,
    checkpointer: BaseCheckpointSaver | None = None,
) -> CompiledStateGraph:

    nodes = LeadQualificationNodes(extractor)

    builder = StateGraph(AgentState)

    # Register nodes

    builder.add_node(
        "extract_information",
        nodes.extract_information,
    )

    builder.add_node(
        "update_lead",
        nodes.update_lead,
    )

    builder.add_node(
        "evaluate_qualification",
        nodes.evaluate_qualification,
    )

    builder.add_node(
        "ask_missing_information",
        nodes.ask_missing_information,
    )

    builder.add_node(
        "qualified_response",
        nodes.qualified_response,
    )

    builder.add_node(
        "unqualified_response",
        nodes.unqualified_response,
    )

    # Sequential edges

    builder.add_edge(START, "extract_information")

    builder.add_edge(
        "extract_information",
        "update_lead",
    )

    builder.add_edge(
        "update_lead",
        "evaluate_qualification",
    )

    # Conditional edges

    builder.add_conditional_edges(
        "evaluate_qualification",
        route_qualification,
    )

    # Terminal edges

    builder.add_edge("ask_missing_information", END)

    builder.add_edge("qualified_response", END)

    builder.add_edge("unqualified_response", END)

    return builder.compile(checkpointer=checkpointer)
