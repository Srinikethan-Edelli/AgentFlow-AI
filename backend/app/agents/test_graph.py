
from app.agents.graph import run_agentflow


user_request = (
    "Analyse delayed customer orders, "
    "generate a business report, "
    "and prepare emails for affected customers."
)

print("\n========================================")
print("       AGENTFLOW AI - LANGGRAPH")
print("========================================")

result = run_agentflow(user_request)

print("\nGENERATED AI PLAN")
print("----------------------------------------")

plan = result["plan"]

print("Goal:", plan["goal"])

for task in plan["tasks"]:

    print(
        f"Step {task['step']}: "
        f"{task['description']}"
    )

    print("Tool:", task["tool"])


print("\nWORKFLOW EXECUTION")
print("----------------------------------------")

execution = result["execution"]

print("Status:", execution["execution_status"])

for item in execution["results"]:

    print("\nStep:", item["step"])
    print("Tool:", item["tool"])
    print("Status:", item["status"])

    if "message" in item:
        print("Message:", item["message"])


print("\n========================================")
print("       LANGGRAPH TEST COMPLETED")
print("========================================")
