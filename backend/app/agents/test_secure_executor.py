
from app.agents.executor import execute_plan


test_plan = {
    "goal": "Analyse delayed orders and notify customers",

    "tasks": [
        {
            "step": 1,
            "description": "Analyse delayed orders",
            "tool": "analyse_delays"
        },
        {
            "step": 2,
            "description": "Generate business report",
            "tool": "generate_report"
        },
        {
            "step": 3,
            "description": "Send notification emails",
            "tool": "send_email"
        }
    ]
}


print("\nAGENTFLOW AI - SECURE EXECUTION")
print("=" * 50)

result = execute_plan(test_plan)

print("\nEXECUTION STATUS:")
print(result["execution_status"])

print("\nTASK RESULTS:")

for item in result["results"]:

    print("\nStep:", item["step"])
    print("Tool:", item["tool"])
    print("Status:", item["status"])

    if "message" in item:
        print("Message:", item["message"])

    if "result" in item:
        print("Tool executed successfully.")

    if "approval_id" in item:
        print("Approval ID:", item["approval_id"])


print("\nSECURITY TEST COMPLETED")
