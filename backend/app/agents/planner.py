import json
import os
import requests

OLLAMA_URL = "http://localhost:11434/api/chat"
MODEL_NAME = "qwen2.5:1.5b"

AGENTFLOW_MODE = os.getenv("AGENTFLOW_MODE", "ollama").strip().lower()

ALLOWED_TOOLS = {
    "search_orders",
    "analyse_delays",
    "generate_report",
    "draft_email",
    "send_email",
    "none",
}

SENSITIVE_TOOLS = {
    "send_email",
    "update_customer",
    "delete_customer",
}


def validate_plan(plan):
    if not isinstance(plan, dict):
        raise ValueError("Invalid plan format.")

    goal = plan.get("goal")
    tasks = plan.get("tasks")

    if not isinstance(goal, str) or not goal.strip():
        raise ValueError("Plan is missing a valid goal.")

    if not isinstance(tasks, list) or not tasks:
        raise ValueError("Plan must contain at least one task.")

    validated_tasks = []

    for index, task in enumerate(tasks, start=1):
        if not isinstance(task, dict):
            raise ValueError("Invalid task format.")

        tool = task.get("tool", "none")
        description = task.get("description")

        if tool not in ALLOWED_TOOLS:
            raise ValueError(f"Tool is not permitted: {tool}")

        if not isinstance(description, str) or not description.strip():
            raise ValueError("Task description is missing.")

        validated_tasks.append({
            "step": index,
            "description": description.strip(),
            "tool": tool,
            "requires_approval": tool in SENSITIVE_TOOLS,
        })

    return {
        "goal": goal.strip(),
        "tasks": validated_tasks,
        "status": "plan_created",
        "executed": False,
    }


def create_demo_plan(user_request):
    message = user_request.strip()
    text = message.lower()

    tasks = []

    asks_about_orders = any(word in text for word in (
        "order", "orders", "customer", "customers"
    ))

    asks_about_delays = any(word in text for word in (
        "delay", "delayed", "late", "overdue"
    ))

    asks_for_report = any(word in text for word in (
        "report", "summary report", "business report"
    ))

    asks_for_email = any(word in text for word in (
        "email", "emails", "notify", "notification",
        "contact customer", "contact customers"
    ))

    asks_to_send = any(word in text for word in (
        "send", "sending", "notify", "notification"
    ))

    if asks_about_delays or asks_for_report or asks_for_email:
        tasks.append({
            "description": "Analyse delayed customer orders.",
            "tool": "analyse_delays",
        })

    elif asks_about_orders:
        tasks.append({
            "description": "Search customer orders.",
            "tool": "search_orders",
        })

    if asks_for_report:
        tasks.append({
            "description": "Generate a business report from the order analysis.",
            "tool": "generate_report",
        })

    if asks_for_email:
        tasks.append({
            "description": "Prepare email drafts for affected customers.",
            "tool": "draft_email",
        })

        if asks_to_send:
            tasks.append({
                "description": (
                    "Request human approval before simulating "
                    "sending customer notification emails."
                ),
                "tool": "send_email",
            })

    if not tasks:
        tasks.append({
            "description": (
                "No supported business tool was identified. "
                "Try asking about orders, delays, reports or email drafts."
            ),
            "tool": "none",
        })

    return validate_plan({
        "goal": message,
        "tasks": tasks,
    })


def create_execution_plan(user_request: str):
    if not isinstance(user_request, str) or not user_request.strip():
        raise ValueError("Please provide a valid workflow request.")

    if AGENTFLOW_MODE == "demo":
        return create_demo_plan(user_request)

    if AGENTFLOW_MODE != "ollama":
        raise ValueError(
            "Invalid AGENTFLOW_MODE. Use 'ollama' or 'demo'."
        )

    system_prompt = """
You are AgentFlow AI, an intelligent business workflow planner.

Available tools:
- search_orders
- analyse_delays
- generate_report
- draft_email
- send_email
- none

Rules:
1. Break the request into logical steps.
2. Select only tools from the available list.
3. Never claim an action has already executed.
4. Never send emails or modify records yourself.
5. draft_email prepares email drafts.
6. send_email represents a request to send those drafts.
7. ALWAYS mark send_email as requiring approval.
8. NEVER mark draft_email as requiring approval.
9. For delayed-order analysis, use analyse_delays.
10. For reports, use analyse_delays before generate_report.
11. For customer emails, use analyse_delays before draft_email.
12. Use send_email only if the user explicitly requests sending or notifying.
13. Place send_email after draft_email.
14. If no tool is required, use none.

Return valid JSON:
{
  "goal": "Short description",
  "tasks": [
    {
      "step": 1,
      "description": "Task description",
      "tool": "analyse_delays",
      "requires_approval": false
    }
  ]
}
"""

    response = requests.post(
        OLLAMA_URL,
        json={
            "model": MODEL_NAME,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_request},
            ],
            "format": "json",
            "stream": False,
            "options": {"temperature": 0.2},
        },
        timeout=180,
    )

    response.raise_for_status()

    result = response.json()
    plan_text = result["message"]["content"]
    plan = json.loads(plan_text)

    return validate_plan(plan)
