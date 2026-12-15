from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph

from app.agents.lead_qualification.extractor import (
    LeadExtractor,
)
from app.agents.lead_qualification.nodes import (
    LeadQualificationNodes,
)
from app.agents.lead_qualification.responder import (
    LeadResponder,
)
from app.agents.lead_qualification.state import (
    AgentState,
)


def build_lead_qualification_graph(
    extractor: LeadExtractor,
    responder: LeadResponder,
    checkpointer: BaseCheckpointSaver | None = None,
) -> CompiledStateGraph:

    nodes = LeadQualificationNodes(
        extractor=extractor,
        responder=responder,
    )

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
        "prepare_response_context",
        nodes.prepare_response_context,
    )

    builder.add_node(
        "generate_response",
        nodes.generate_response,
    )

    # Register edges

    builder.add_edge(
        START,
        "extract_information",
    )

    builder.add_edge(
        "extract_information",
        "update_lead",
    )

    builder.add_edge(
        "update_lead",
        "evaluate_qualification",
    )

    builder.add_edge(
        "evaluate_qualification",
        "prepare_response_context",
    )

    builder.add_edge(
        "prepare_response_context",
        "generate_response",
    )

    builder.add_edge(
        "generate_response",
        END,
    )

    return builder.compile(
        checkpointer=checkpointer,
    )
