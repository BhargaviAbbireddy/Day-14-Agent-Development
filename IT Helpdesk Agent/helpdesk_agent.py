
from typing import TypedDict
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, TimeoutError
from pydantic import BaseModel, ValidationError
from langgraph.graph import StateGraph, END


MAX_STEPS = 5
TOOL_TIMEOUT = 5


# Typed input schemas
class CheckTicketInput(BaseModel):
    ticket_id: int


class ResetPasswordInput(BaseModel):
    username: str


class CreateTicketInput(BaseModel):
    issue: str


# Agent state
class HelpdeskState(TypedDict):
    request: str
    ticket_id: int
    action: str
    result: str
    approved: bool
    steps: int


# Mock IT tools
def check_ticket(ticket_id: int) -> str:
    tickets = {
        101: "Open",
        102: "Closed",
        103: "In Progress"
    }
    return tickets.get(ticket_id, "Ticket not found")


def reset_password(username: str) -> str:
    return f"Password reset request submitted for {username}"


def create_ticket(issue: str) -> str:
    return f"New ticket created for: {issue}"


# Tool permission levels
TOOLS = {
    "check_ticket": {"permission": "read"},
    "reset_password": {"permission": "write"},
    "create_ticket": {"permission": "write"}
}


# Trajectory logging
def log_action(message: str):
    with open("trajectory.log", "a", encoding="utf-8") as file:
        file.write(f"{datetime.now()} - {message}\n")


# Agent node
def agent_node(state: HelpdeskState):

    if state["steps"] >= MAX_STEPS:
        log_action("Maximum step limit reached")
        return {
            "action": "unknown",
            "steps": state["steps"],
            "result": "Maximum step limit reached. Stopping agent."
        }

    request = state["request"].lower()

    if "ticket" in request and any(char.isdigit() for char in request):
        action = "check_ticket"

    elif "reset" in request and "password" in request:
        action = "reset_password"

    elif "create" in request and "ticket" in request:
        action = "create_ticket"

    else:
        action = "unknown"

    log_action(f"Agent selected action: {action}")

    return {
        "action": action,
        "steps": state["steps"] + 1
    }


# Tool execution node
def tool_node(state: HelpdeskState):

    action = state["action"]
    request = state["request"]

    if state["steps"] > MAX_STEPS:
        return {"result": "Maximum step limit reached. Stopping agent."}

    if action == "unknown":
        result = "Request is unclear. Please provide more details."
        log_action(result)
        return {"result": result}

    # Approval check for write actions
    if TOOLS[action]["permission"] == "write" and not state["approved"]:
        result = "Approval required. Action was not performed."
        log_action(result)
        return {"result": result}

    try:
        # Validate typed tool inputs
        if action == "check_ticket":
            import re
            match = re.search(r"\d+", request)

            if not match:
                return {"result": "Ticket ID is missing."}

            arguments = CheckTicketInput(
                ticket_id=int(match.group())
            )
            def task(): return check_ticket(**arguments.model_dump())

        elif action == "reset_password":
            username = request.split()[-1]

            arguments = ResetPasswordInput(username=username)
            def task(): return reset_password(**arguments.model_dump())

        elif action == "create_ticket":
            arguments = CreateTicketInput(issue=state["request"])
            def task(): return create_ticket(**arguments.model_dump())

        else:
            return {"result": "Unknown tool."}

        # Execute tool with timeout
        executor = ThreadPoolExecutor(max_workers=1)

        try:
            future = executor.submit(task)
            result = future.result(timeout=TOOL_TIMEOUT)

        except TimeoutError:
            future.cancel()
            result = f"Tool error: Request timed out after {TOOL_TIMEOUT} seconds."

        finally:
            executor.shutdown(wait=False, cancel_futures=True)

    except (ValidationError, ValueError) as error:
        result = f"Input validation error: {error}"

    except Exception as error:
        result = f"Tool error: {error}"

    log_action(f"Tool {action}: {result}")

    return {"result": result}


# Create LangGraph workflow
graph = StateGraph(HelpdeskState)

graph.add_node("agent", agent_node)
graph.add_node("tool", tool_node)

graph.set_entry_point("agent")
graph.add_edge("agent", "tool")
graph.add_edge("tool", END)

app = graph.compile()


# Run the agent
def run_agent(request: str, approved: bool = False):

    initial_state = {
        "request": request,
        "ticket_id": 0,
        "action": "",
        "result": "",
        "approved": approved,
        "steps": 0
    }

    try:
        result = app.invoke(
            initial_state,
            config={"recursion_limit": MAX_STEPS + 2}
        )

        print("Request:", request)
        print("Action:", result["action"])
        print("Observation:", result["result"])
        print("Steps:", result["steps"])

        log_action(f"Final result: {result['result']}")

    except Exception as error:
        print("Agent error:", error)
        log_action(f"Agent error: {error}")


if __name__ == "__main__":

    run_agent("Check ticket 101")

    print("\n--- Write action without approval ---")
    run_agent("Reset password for user Ravi")

    print("\n--- Write action with approval ---")
    run_agent("Reset password for user Ravi", approved=True)

    print("\n--- Create ticket without approval ---")
    run_agent("Create ticket for network issue")

    print("\n--- Create ticket with approval ---")
    run_agent("Create ticket for network issue", approved=True)
