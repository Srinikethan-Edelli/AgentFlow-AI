
from app.database.approval import (
    initialize_approvals,
    create_approval_request,
    get_pending_approvals,
    review_approval
)

initialize_approvals()

# Create a sample sensitive-action request
approval_id = create_approval_request(
    workflow_goal="Notify customers about delayed orders",
    tool_name="send_email",
    action_details="Send a delay notification to affected customers."
)

print("\nAGENTFLOW AI - APPROVAL SYSTEM")
print("=" * 45)

print("\nCreated approval request:", approval_id)

print("\nPENDING APPROVALS:")

for approval in get_pending_approvals():
    print(approval)

# Test approving the request
review_approval(approval_id, "approved")

print("\nAFTER REVIEW:")

print("Remaining pending approvals:")
print(get_pending_approvals())

print("\nApproval system test completed.")
