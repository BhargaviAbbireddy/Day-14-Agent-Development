
MAX_STEPS = 5


def check_ticket(ticket_id):
    tickets = {
        101: "Open",
        102: "Closed",
        103: "In Progress"
    }
    if ticket_id not in tickets:
        raise ValueError("Ticket not found")
    return tickets[ticket_id]


def call_model(messages):
    if len(messages) == 1:
        return {
            "thought": "I need to check the requested ticket.",
            "tool_call": {
                "name": "check_ticket",
                "arguments": {"ticket_id": 101}
            }
        }

    last_result = messages[-1]["content"]

    if str(last_result).startswith("Tool error:"):
        return {
            "thought": "The tool returned an error.",
            "tool_call": None,
            "answer": f"I could not complete the request. {last_result}"
        }

    return {
        "thought": "I received the ticket status.",
        "tool_call": None,
        "answer": f"Ticket status: {last_result}"
    }


def agent_loop(user_request):
    messages = [{"role": "user", "content": user_request}]

    for step in range(MAX_STEPS):
        response = call_model(messages)
        print("\nThought:", response["thought"])

        tool_call = response["tool_call"]

        if tool_call:
            print("Action:", tool_call["name"])
            try:
                result = check_ticket(**tool_call["arguments"])
                print("Observation:", result)
            except Exception as error:
                result = f"Tool error: {error}"
                print("Observation:", result)

            messages.append({"role": "tool", "content": result})
        else:
            print("Final Answer:", response["answer"])
            return

    print("Maximum steps reached. Stopping agent.")


agent_loop("Check the status of ticket 101")
