
from app.database.logger import (
    initialize_logs,
    save_execution_log,
    get_execution_logs
)

initialize_logs()

save_execution_log(
    workflow_goal="Analyse delayed customer orders",
    step=1,
    tool_name="analyse_delays",
    status="completed",
    message="Found 3 delayed orders."
)

logs = get_execution_logs()

print("\nAGENTFLOW AI - EXECUTION HISTORY")
print("=" * 50)

for log in logs:

    print("\nLog ID:", log["id"])
    print("Workflow:", log["workflow_goal"])
    print("Tool:", log["tool_name"])
    print("Status:", log["status"])
    print("Message:", log["message"])
    print("Created:", log["created_at"])

print("\nTotal logs:", len(logs))
