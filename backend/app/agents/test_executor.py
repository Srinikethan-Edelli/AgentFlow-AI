
from app.agents.planner import create_execution_plan
from app.agents.executor import execute_plan


user_request = (
    "Analyse delayed customer orders, "
    "generate a business report, "
    "and prepare emails for affected customers."
)

print("\nAGENTFLOW AI - WORKFLOW EXECUTION")
print("=" * 50)

# Generate the plan
plan = create_execution_plan(user_request)

print("\n1. GENERATED PLAN")
print(plan)

# Execute the plan
execution_result = execute_plan(plan)

print("\n2. EXECUTION RESULTS")
print("=" * 50)

for result in execution_result["results"]:

    print("\nStep:", result["step"])
    print("Tool:", result["tool"])
    print("Status:", result["status"])

    if "message" in result:
        print("Message:", result["message"])

print("\nWorkflow execution completed.")
