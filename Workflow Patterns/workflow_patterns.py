
import asyncio

# 1. Prompt Chaining


def prompt_chaining(request):
    print("\n--- Prompt Chaining ---")

    step1 = request.strip().lower()
    step2 = step1.replace("problem", "issue")
    step3 = "Support request: " + step2

    print("Input:", request)
    print("Step 1:", step1)
    print("Step 2:", step2)
    print("Final:", step3)


# 2. Structured Output Routing

def billing_handler(request):
    return "Billing team will help with: " + request


def tech_handler(request):
    return "Technical team will help with: " + request


def other_handler(request):
    return "General support will help with: " + request


def classify_request(request):
    text = request.lower()

    if any(word in text for word in ["payment", "bill", "refund"]):
        return {"category": "billing", "request": request}

    elif any(word in text for word in ["error", "bug", "login", "computer"]):
        return {"category": "tech", "request": request}

    else:
        return {"category": "other", "request": request}


def router(request):
    print("\n--- Structured Output Routing ---")

    result = classify_request(request)

    category = result["category"]
    original_request = result["request"]

    print("Structured Output:", result)

    handlers = {
        "billing": billing_handler,
        "tech": tech_handler,
        "other": other_handler
    }

    return handlers[category](original_request)


# 3. Parallelization
async def handler_one():
    await asyncio.sleep(1)
    return "Handler 1 completed"


async def handler_two():
    await asyncio.sleep(1)
    return "Handler 2 completed"


async def parallelization():
    print("\n--- Parallelization ---")

    results = await asyncio.gather(
        handler_one(),
        handler_two()
    )

    for result in results:
        print(result)


# Run all patterns
if __name__ == "__main__":
    prompt_chaining("I have a payment problem")

    result = router("I have a login error")
    print("Routed Result:", result)

    asyncio.run(parallelization())
