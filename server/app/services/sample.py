from langchain_core.messages import HumanMessage

from app.agents.sample.graph import get_graph


def run_langgraph_agent(user_input: str) -> str:
    app = get_graph()
    inputs = {"messages": [HumanMessage(content=user_input)]}
    final_state = app.invoke(inputs)
    final_message = final_state["messages"][-1]
    return final_message.content
