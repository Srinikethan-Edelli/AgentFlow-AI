
from typing import Any


def review_execution(execution: dict[str, Any]) -> dict[str, Any]:
    """
    Reviews workflow execution results and produces
    a structured quality report.
    """

    results = execution.get("results", [])

    if not isinstance(results, list):
        results = []

    total_tasks = len(results)

    completed = 0
    failed = 0
    rejected = 0
    skipped = 0
    pending_approval = 0
    duplicate_blocked = 0
    other = 0

    issues = []
    recommendations = []

    for item in results:

        if not isinstance(item, dict):
            other += 1
            issues.append("An invalid task result was found.")
            continue

        status = str(item.get("status", "unknown")).lower()
        tool_name = item.get("tool", "unknown")
        step = item.get("step", "?")

        if status == "completed":
            completed += 1

        elif status == "failed":
            failed += 1
            issues.append(
                f"Step {step} ({tool_name}) failed: "
                f"{item.get('message', 'No error details provided.')}"
            )

        elif status == "rejected":
            rejected += 1
            issues.append(
                f"Step {step} ({tool_name}) was rejected."
            )

        elif status == "skipped":
            skipped += 1

        elif status == "pending_approval":
            pending_approval += 1

        elif status == "duplicate_blocked":
            duplicate_blocked += 1
            issues.append(
                f"Step {step} ({tool_name}) was blocked "
                "because a duplicate approval already exists."
            )

        else:
            other += 1
            issues.append(
                f"Step {step} ({tool_name}) has status: {status}."
            )

    # Pending approval is not treated as an execution failure.
    if pending_approval:
        recommendations.append(
            "Review and approve or reject the pending sensitive action."
        )

    if duplicate_blocked:
        recommendations.append(
            "Check the existing approval before attempting the action again."
        )

    if failed:
        recommendations.append(
            "Investigate failed tasks before rerunning the workflow."
        )

    if rejected:
        recommendations.append(
            "Check whether the requested tools are authorised."
        )

    if not issues:
        recommendations.append(
            "No execution errors were detected by the review agent."
        )

    # Score completed tasks positively. Pending approval is neutral.
    score = 100

    if total_tasks > 0:
        score -= failed * 25
        score -= rejected * 20
        score -= duplicate_blocked * 10
        score -= other * 15
        score = max(0, min(100, score))

    execution_status = execution.get(
        "execution_status", "unknown"
    )

    if failed or rejected or other:
        review_status = "needs_attention"
    elif pending_approval or duplicate_blocked:
        review_status = "waiting_for_approval"
    else:
        review_status = "passed"

    summary = (
        f"Reviewed {total_tasks} task(s): "
        f"{completed} completed, "
        f"{failed} failed, "
        f"{rejected} rejected, "
        f"{skipped} skipped, "
        f"{pending_approval} awaiting approval, "
        f"{duplicate_blocked} duplicate blocked."
    )

    return {
        "review_status": review_status,
        "quality_score": score,
        "summary": summary,
        "execution_status": execution_status,
        "statistics": {
            "total_tasks": total_tasks,
            "completed": completed,
            "failed": failed,
            "rejected": rejected,
            "skipped": skipped,
            "pending_approval": pending_approval,
            "duplicate_blocked": duplicate_blocked,
            "other": other
        },
        "issues": issues,
        "recommendations": recommendations
    }
