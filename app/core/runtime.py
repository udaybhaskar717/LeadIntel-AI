from langgraph.graph.state import CompiledStateGraph

from app.agents.lead_qualification.extractor import LeadExtractor
from app.agents.lead_qualification.graph import (
    build_lead_qualification_graph,
)
from app.agents.lead_qualification.memory import create_checkpointer
from app.agents.lead_qualification.responder import LeadResponder
from app.core.llm import create_chat_model


def create_agent_runtime() -> CompiledStateGraph:

    model = create_chat_model()

    extractor = LeadExtractor(model=model)

    responder = LeadResponder(model=model)

    checkpointer = create_checkpointer()

    graph = build_lead_qualification_graph(
        extractor=extractor,
        responder=responder,
        checkpointer=checkpointer,
    )

    return graph
