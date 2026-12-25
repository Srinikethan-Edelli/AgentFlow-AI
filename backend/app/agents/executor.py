
import time
from time import perf_counter

from app.tools.order_tools import (
    search_orders,
    analyse_delays
)

from app.tools.report_tools import generate_report
from app.tools.email_tools import draft_emails

from app.database.logger import (
    initialize_logs,
    save_execution_log
)

from app.database.approval import (
    create_approval_request,
    DuplicateApprovalError
)


# Tools permitted to execute automatically.
AVAILABLE_TOOLS = {
    "search_orders": search_orders,
    "analyse_delays": analyse_delays,
    "generate_report": generate_report,
    "draft_email": draft_emails
}


# Only read-only tools are eligible for automatic retries.
RETRYABLE_TOOLS = {
    "search_orders",
    "analyse_delays"
}


# Sensitive actions always require human approval.
SENSITIVE_TOOLS = {
    "send_email",
    "update_customer",
    "delete_customer"
}


MAX_ATTEMPTS = 3


def execute_with_retry(tool_name, tool_function):
    """
    Execute safe, read-only tools with bounded retries.

    Non-retryable tools are executed only once.
    """

    max_attempts = (
        MAX_ATTEMPTS
        if tool_name in RETRYABLE_TOOLS
        else 1
    )

    errors = []
    started = perf_counter()

    for attempt in range(1, max_attempts + 1):

        try:
            output = tool_function()

            duration_ms = (
                perf_counter() - started
            ) * 1000

            return {
                "success": True,
                "output": output,
                "attempts": attempt,
                "duration_ms": round(duration_ms, 2),
                "errors": errors
            }

        except Exception as error:

            error_message = str(error)
            errors.append({
                "attempt": attempt,
                "error": error_message
            })

            if attempt >= max_attempts:
                break

            # Small exponential backoff.
            time.sleep(0.5 * attempt)

    duration_ms = (
        perf_counter() - started
    ) * 1000

    return {
        "success": False,
        "output": None,
        "attempts": max_attempts,
        "duration_ms": round(duration_ms, 2),
        "errors": errors,
        "message": errors[-1]["error"] if errors else "Unknown error"
    }


def execute_plan(plan):

    initialize_logs()

    tasks = plan.get("tasks", [])
    goal = plan.get("goal", "Unknown workflow")

    results = []
    email_drafts = None

    for task in tasks:

        step = task.get("step")
        tool_name = task.get("tool")

        # ---------------------------------------------
        # INVALID TOOL NAME
        # ---------------------------------------------

        if not isinstance(tool_name, str):

            status = "rejected"
            message = "Invalid tool name."

            results.append({
                "step": step,
                "tool": tool_name,
                "status": status,
                "message": message
            })

            save_execution_log(
                goal, step, str(tool_name), status, message
            )

            continue

        # ---------------------------------------------
        # NO TOOL REQUIRED
        # ---------------------------------------------

        if tool_name == "none":

            status = "skipped"
            message = "No tool execution required."

            results.append({
                "step": step,
                "tool": tool_name,
                "status": status,
                "message": message
            })

            save_execution_log(
                goal, step, tool_name, status, message
            )

            continue

        # ---------------------------------------------
        # SENSITIVE ACTIONS
        # ---------------------------------------------

        if tool_name in SENSITIVE_TOOLS:

            started = perf_counter()

            try:

                action_payload = None

                if tool_name == "send_email":

                    if email_drafts is None:

                        draft_result = draft_emails()

                        if isinstance(draft_result, dict):
                            email_drafts = draft_result.get(
                                "emails", []
                            )

                        elif isinstance(draft_result, list):
                            email_drafts = draft_result

                        else:
                            email_drafts = []

                    action_payload = email_drafts

                    if not action_payload:
                        raise ValueError(
                            "No email drafts are available for approval."
                        )

                approval_id = create_approval_request(
                    workflow_goal=goal,
                    tool_name=tool_name,
                    action_details=task.get(
                        "description",
                        "Sensitive action requires approval."
                    ),
                    action_payload=action_payload
                )

                status = "pending_approval"
                message = "Waiting for human approval."

                results.append({
                    "step": step,
                    "tool": tool_name,
                    "status": status,
                    "approval_id": approval_id,
                    "message": message
                })

            except DuplicateApprovalError as error:

                status = "duplicate_blocked"

                message = (
                    "Duplicate action blocked. "
                    f"Existing approval #{error.approval_id} "
                    f"has status: {error.approval_status}. "
                    "No new approval was created."
                )

                results.append({
                    "step": step,
                    "tool": tool_name,
                    "status": status,
                    "existing_approval_id": error.approval_id,
                    "existing_approval_status": error.approval_status,
                    "message": message
                })

            except Exception as error:

                status = "failed"
                message = str(error)

                results.append({
                    "step": step,
                    "tool": tool_name,
                    "status": status,
                    "message": message
                })

            duration_ms = (
                perf_counter() - started
            ) * 1000

            save_execution_log(
                goal,
                step,
                tool_name,
                status,
                message,
                duration_ms=round(duration_ms, 2)
            )

            continue

        # ---------------------------------------------
        # AUTHORISED AUTOMATIC TOOLS
        # ---------------------------------------------

        if tool_name not in AVAILABLE_TOOLS:

            status = "rejected"
            message = "Tool is not authorised."

            results.append({
                "step": step,
                "tool": tool_name,
                "status": status,
                "message": message
            })

            save_execution_log(
                goal, step, tool_name, status, message
            )

            continue

        # ---------------------------------------------
        # CONTROLLED EXECUTION AND RETRIES
        # ---------------------------------------------

        execution = execute_with_retry(
            tool_name,
            AVAILABLE_TOOLS[tool_name]
        )

        if execution["success"]:

            output = execution["output"]

            if tool_name == "draft_email":

                if isinstance(output, dict):
                    email_drafts = output.get("emails", [])

                elif isinstance(output, list):
                    email_drafts = output

                else:
                    email_drafts = []

            status = "completed"
            message = (
                "Tool executed successfully."
                if execution["attempts"] == 1
                else (
                    "Tool executed successfully after "
                    f"{execution['attempts']} attempts."
                )
            )

            results.append({
                "step": step,
                "tool": tool_name,
                "status": status,
                "result": output,
                "attempts": execution["attempts"],
                "duration_ms": execution["duration_ms"],
                "retry_errors": execution["errors"]
            })

        else:

            status = "failed"
            message = (
                "Tool execution failed after "
                f"{execution['attempts']} attempt(s): "
                f"{execution['message']}"
            )

            results.append({
                "step": step,
                "tool": tool_name,
                "status": status,
                "message": message,
                "attempts": execution["attempts"],
                "duration_ms": execution["duration_ms"],
                "retry_errors": execution["errors"]
            })

        save_execution_log(
            goal,
            step,
            tool_name,
            status,
            message,
            duration_ms=execution["duration_ms"]
        )

    # ---------------------------------------------
    # FINAL WORKFLOW STATUS
    # ---------------------------------------------

    if any(
        item["status"] == "failed"
        for item in results
    ):

        execution_status = "completed_with_errors"

    elif any(
        item["status"] == "pending_approval"
        or (
            item["status"] == "duplicate_blocked"
            and item.get("existing_approval_status")
            in {"pending", "approved", "executing"}
        )
        for item in results
    ):

        execution_status = "waiting_for_approval"

    else:

        execution_status = "completed"

    return {
        "goal": goal,
        "execution_status": execution_status,
        "results": results
    }
