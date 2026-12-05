
import re
from langgraph.graph import StateGraph, END, MessagesState
from langgraph.prebuilt import ToolNode, tools_condition
from langchain_core.tools import tool
from langchain_core.messages import AIMessage, HumanMessage, ToolMessage


# Tool definition
@tool
def check_ticket(ticket_id: int) -> str:
    """Check the status of an IT support ticket."""
    tickets = {
        101: "Open",
        102: "Closed",
        103: "In Progress"
    }
    return tickets.get(ticket_id, "Ticket not found")


tools = [check_ticket]


# Agent node
def agent_node(state: MessagesState):
    last_message = state["messages"][-1]

    # After tool execution, prepare final answer
    if isinstance(last_message, ToolMessage):
        return {
            "messages": [
                AIMessage(content=f"Ticket status: {last_message.content}")
            ]
        }

    # Read ticket ID from user request
    request = last_message.content
    match = re.search(r"\d+", request)

    if not match:
        return {
            "messages": [
                AIMessage(content="Please provide a valid ticket ID.")
            ]
        }

    ticket_id = int(match.group())

    # Request tool execution
    return {
        "messages": [
            AIMessage(
                content="",
                tool_calls=[
                    {
                        "name": "check_ticket",
                        "args": {"ticket_id": ticket_id},
                        "id": "ticket_check_1",
                        "type": "tool_call"
                    }
                ]
            )
        ]
    }


# Create LangGraph workflow
graph = StateGraph(MessagesState)

graph.add_node("agent", agent_node)
graph.add_node("tools", ToolNode(tools))

graph.set_entry_point("agent")

# Conditional routing
graph.add_conditional_edges(
    "agent",
    tools_condition,
    {
        "tools": "tools",
        END: END
    }
)

graph.add_edge("tools", "agent")

app = graph.compile()


# Run the agent
result = app.invoke({
    "messages": [
        HumanMessage(content="Check ticket 101")
    ]
})

print("Final Answer:", result["messages"][-1].content)
