
import json
import requests


OLLAMA_URL = "http://localhost:11434/api/chat"
MODEL_NAME = "qwen2.5:1.5b"


ALLOWED_TOOLS = {
    "search_orders",
    "analyse_delays",
    "generate_report",
    "draft_email",
    "send_email",
    "none"
}

SENSITIVE_TOOLS = {
    "send_email",
    "update_customer",
    "delete_customer"
}


def create_execution_plan(user_request: str):

    system_prompt = """
You are AgentFlow AI, an intelligent business workflow planner.

Your job is to understand business requests and create
clear step-by-step execution plans.

Available tools:
- search_orders
- analyse_delays
- generate_report
- draft_email
- send_email
- none

Rules:

1. Break the request into logical steps.
2. Select only tools from the available tools list.
3. Never claim that an action has been executed.
4. Never send emails or modify business records yourself.
5. The draft_email tool prepares email drafts automatically.
6. The send_email tool represents a request to send those emails.
7. ALWAYS mark send_email as requiring human approval.
8. NEVER mark draft_email as requiring approval.
9. If the user asks to notify customers about delayed orders,
   include these steps where appropriate:
   - analyse_delays
   - generate_report (if requested)
   - draft_email
   - send_email
10. The send_email step must come AFTER draft_email.
11. If no tool is required, use "none".

Return valid JSON in this exact structure:

{
    "goal": "Short description of the goal",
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
                {
                    "role": "system",
                    "content": system_prompt
                },
                {
                    "role": "user",
                    "content": user_request
                }
            ],
            "format": "json",
            "stream": False,
            "options": {
                "temperature": 0.2
            }
        },
        timeout=180
    )

    response.raise_for_status()

    result = response.json()
    plan_text = result["message"]["content"]

    plan = json.loads(plan_text)

    if not isinstance(plan, dict):
        raise ValueError("Invalid plan format")

    if not isinstance(plan.get("goal"), str):
        raise ValueError("Plan is missing a valid goal")

    tasks = plan.get("tasks")

    if not isinstance(tasks, list) or not tasks:
        raise ValueError("Plan must contain at least one task")

    validated_tasks = []

    for index, task in enumerate(tasks, start=1):

        if not isinstance(task, dict):
            raise ValueError("Invalid task format")

        tool = task.get("tool", "none")

        if tool not in ALLOWED_TOOLS:
            raise ValueError(f"Unknown tool requested: {tool}")

        description = task.get("description")

        if not isinstance(description, str) or not description.strip():
            raise ValueError("Task description is missing")

        # Approval is determined by our security policy,
        # not by the AI model's response.
        requires_approval = tool in SENSITIVE_TOOLS

        validated_tasks.append({
            "step": index,
            "description": description.strip(),
            "tool": tool,
            "requires_approval": requires_approval
        })

    return {
        "goal": plan["goal"],
        "tasks": validated_tasks,
        "status": "plan_created",
        "executed": False
    }
