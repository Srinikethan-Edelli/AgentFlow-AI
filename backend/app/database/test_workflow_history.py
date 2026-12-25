
from app.database.workflow_history import (
    save_workflow_history,
    get_workflow_history
)

workflow_id = save_workflow_history(
    goal="Analyse delayed customer orders",
    status="completed",
    plan={
        "goal": "Analyse delayed customer orders",
        "tasks": [
            {
                "step": 1,
                "tool": "analyse_delays"
            }
        ]
    },
    results=[
        {
            "step": 1,
            "tool": "analyse_delays",
            "status": "completed"
        }
    ]
)

print("\nAGENTFLOW AI - WORKFLOW HISTORY")
print("=" * 45)

print("Saved workflow ID:", workflow_id)

records = get_workflow_history()

for record in records:

    print("\nWorkflow ID:", record["id"])
    print("Goal:", record["goal"])
    print("Status:", record["status"])
    print("Started:", record["started_at"])

print("\nTotal workflows:", len(records))
