from typing import TypedDict

from langgraph.graph import END, START, StateGraph


class AgentState(TypedDict):
    count: int


def increment(state: AgentState) -> dict[str, int]:
    print("Received state:", state)
    return {"count": state["count"] + 1}


builder = StateGraph(AgentState)


builder.add_node("increment", increment)
builder.add_edge(START, "increment")
builder.add_edge("increment", END)

graph = builder.compile()

graph.get_graph().draw_png(output_file_path="graph.png")

res = graph.invoke({"count": 10})
print("Result:", res)
