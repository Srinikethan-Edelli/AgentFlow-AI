
import os

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

import requests
import json
import time
import threading

from datetime import datetime, timezone

from app.tools.order_tools import (
    search_orders,
    analyse_delays
)

from app.tools.report_tools import generate_report

from app.tools.email_tools import (
    draft_emails,
    simulate_send_emails
)

from app.agents.planner import create_execution_plan
from app.database.seed import seed_database
from app.agents.graph import run_agentflow

from app.database.approval import (
    initialize_approvals,
    get_pending_approvals,
    get_approval_by_id,
    review_approval,
    claim_approved_approval,
    finish_approval_execution
)

from app.database.logger import (
    initialize_logs,
    get_execution_logs,
    save_execution_log,
    get_execution_summary
)

from app.database.workflow_history import (
    initialize_workflow_history,
    save_workflow_history,
    get_workflow_history,
    get_workflow_summary
)


app = FastAPI(
    title="AgentFlow AI",
    description="Autonomous Business Workflow Assistant",
    version="1.2.0"
)


AGENTFLOW_MODE = os.getenv("AGENTFLOW_MODE", "ollama").strip().lower()

CORS_ORIGINS = [
    origin.strip()
    for origin in os.getenv(
        "CORS_ORIGINS",
        "http://localhost:5173,http://127.0.0.1:5173"
    ).split(",")
    if origin.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)


class ChatRequest(BaseModel):
    message: str


class ApprovalReviewRequest(BaseModel):
    decision: str


# In-memory information about workflows currently executing.
# This is for live monitoring within the running backend process.
active_workflows = {}

active_workflows_lock = threading.Lock()


def current_timestamp():
    return datetime.now(timezone.utc).isoformat()


@app.on_event("startup")
def startup_event():

    seed_database()
    initialize_approvals()
    initialize_logs()
    initialize_workflow_history()

    print("AgentFlow AI database initialized.")
    print("Agent Activity Monitoring enabled.")
    print(f"AgentFlow AI mode: {AGENTFLOW_MODE}")


@app.get("/")
def home():

    return {
        "message": "Welcome to AgentFlow AI!",
        "status": "Backend is running",
        "version": "1.2.0"
    }


@app.get("/health")
def health():

    return {
        "status": "healthy",
        "application": "AgentFlow AI"
    }


@app.post("/chat")
def chat(request: ChatRequest):

    if AGENTFLOW_MODE == "demo":
        plan = create_execution_plan(request.message)

        tools = ", ".join(
            task["tool"]
            for task in plan["tasks"]
        )

        return {
            "success": True,
            "reply": (
                "AgentFlow AI is running in hosted demo mode. "
                "I can create rule-based business workflow plans "
                "using the sample order database. "
                f"For your request, the planned tools are: {tools}. "
                "This demo does not use a hosted AI model."
            )
        }

    try:

        response = requests.post(
            "http://localhost:11434/api/chat",
            json={
                "model": "qwen2.5:1.5b",
                "messages": [
                    {
                        "role": "system",
                        "content": (
                            "You are AgentFlow AI, an intelligent "
                            "business workflow assistant. "
                            "Help users understand and plan "
                            "business tasks clearly."
                        )
                    },
                    {
                        "role": "user",
                        "content": request.message
                    }
                ],
                "stream": False
            },
            timeout=180
        )

        response.raise_for_status()

        result = response.json()

        return {
            "success": True,
            "reply": result["message"]["content"]
        }

    except requests.exceptions.RequestException as error:

        raise HTTPException(
            status_code=503,
            detail=f"AI connection failed: {str(error)}"
        )


@app.post("/plan")
def plan(request: ChatRequest):

    try:

        execution_plan = create_execution_plan(
            request.message
        )

        return {
            "success": True,
            "plan": execution_plan
        }

    except requests.exceptions.RequestException as error:

        raise HTTPException(
            status_code=503,
            detail=f"AI connection failed: {str(error)}"
        )

    except (ValueError, KeyError) as error:

        raise HTTPException(
            status_code=502,
            detail=f"Could not create a valid plan: {str(error)}"
        )


@app.get("/orders")
def get_orders(status: str = None):

    orders = search_orders(status)

    return {
        "success": True,
        "total_orders": len(orders),
        "orders": orders
    }


@app.get("/tools/analyse-delays")
def analyse_delayed_orders():

    result = analyse_delays()

    return {
        "success": True,
        "analysis": result
    }


@app.get("/tools/generate-report")
def create_business_report():

    return generate_report()


@app.get("/tools/draft-emails")
def create_customer_email_drafts():

    return draft_emails()


# --------------------------------------------------
# WORKFLOW EXECUTION WITH ACTIVITY MONITORING
# --------------------------------------------------

@app.post("/workflows/execute")
def run_workflow(request: ChatRequest):

    started_at = current_timestamp()
    start_time = time.perf_counter()

    monitoring_id = f"workflow-{time.time_ns()}"

    with active_workflows_lock:

        active_workflows[monitoring_id] = {
            "monitoring_id": monitoring_id,
            "goal": request.message,
            "status": "running",
            "started_at": started_at
        }

    save_execution_log(
        workflow_goal=request.message,
        step=0,
        tool_name="workflow",
        status="workflow_started",
        message="Workflow execution started."
    )

    try:

        graph_result = run_agentflow(request.message)

        plan = graph_result["plan"]
        execution = graph_result["execution"]
        review = graph_result.get("review", {})

        finished_at = current_timestamp()

        duration_ms = round(
            (time.perf_counter() - start_time) * 1000,
            2
        )

        workflow_id = save_workflow_history(
            goal=plan.get("goal", request.message),
            status=execution["execution_status"],
            plan=plan,
            results=execution["results"],
            started_at=started_at,
            finished_at=finished_at,
            duration_ms=duration_ms,
            review=review
        )

        save_execution_log(
            workflow_goal=request.message,
            step=0,
            tool_name="workflow",
            status="workflow_completed",
            message=(
                f"Workflow finished with status "
                f"{execution['execution_status']}. "
                f"Duration: {duration_ms} ms."
            ),
            duration_ms=duration_ms,
            workflow_id=workflow_id
        )

        with active_workflows_lock:

            active_workflows[monitoring_id]["status"] = (
                execution["execution_status"]
            )

            active_workflows[monitoring_id]["finished_at"] = (
                finished_at
            )

            active_workflows[monitoring_id]["duration_ms"] = (
                duration_ms
            )

            active_workflows[monitoring_id]["workflow_id"] = (
                workflow_id
            )

            active_workflows.pop(monitoring_id, None)

        return {
            "success": True,
            "workflow_id": workflow_id,
            "plan": plan,
            "execution": execution,
            "review":review,
            "monitoring": {
                "status": execution["execution_status"],
                "started_at": started_at,
                "finished_at": finished_at,
                "duration_ms": duration_ms
            }
        }

    except requests.exceptions.RequestException as error:

        finished_at = current_timestamp()

        duration_ms = round(
            (time.perf_counter() - start_time) * 1000,
            2
        )

        save_execution_log(
            workflow_goal=request.message,
            step=0,
            tool_name="workflow",
            status="workflow_failed",
            message=str(error),
            duration_ms=duration_ms
        )

        try:

            save_workflow_history(
                goal=request.message,
                status="failed",
                plan={},
                results={"error": str(error)},
                started_at=started_at,
                finished_at=finished_at,
                duration_ms=duration_ms
            )

        except Exception:
            pass

        raise HTTPException(
            status_code=503,
            detail=f"AI connection failed: {str(error)}"
        )

    except (ValueError, KeyError) as error:

        finished_at = current_timestamp()

        duration_ms = round(
            (time.perf_counter() - start_time) * 1000,
            2
        )

        save_execution_log(
            workflow_goal=request.message,
            step=0,
            tool_name="workflow",
            status="workflow_failed",
            message=str(error),
            duration_ms=duration_ms
        )

        try:

            save_workflow_history(
                goal=request.message,
                status="failed",
                plan={},
                results={"error": str(error)},
                started_at=started_at,
                finished_at=finished_at,
                duration_ms=duration_ms
            )

        except Exception:
            pass

        raise HTTPException(
            status_code=502,
            detail=str(error)
        )

    except Exception as error:

        finished_at = current_timestamp()

        duration_ms = round(
            (time.perf_counter() - start_time) * 1000,
            2
        )

        save_execution_log(
            workflow_goal=request.message,
            step=0,
            tool_name="workflow",
            status="workflow_failed",
            message=str(error),
            duration_ms=duration_ms
        )

        try:

            save_workflow_history(
                goal=request.message,
                status="failed",
                plan={},
                results={"error": str(error)},
                started_at=started_at,
                finished_at=finished_at,
                duration_ms=duration_ms
            )

        except Exception:
            pass

        raise HTTPException(
            status_code=500,
            detail=f"Workflow execution failed: {str(error)}"
        )

    finally:

        with active_workflows_lock:

            active_workflows.pop(monitoring_id, None)


# --------------------------------------------------
# WORKFLOW HISTORY
# --------------------------------------------------

@app.get("/workflows/history")
def workflow_history():

    records = get_workflow_history()

    return {
        "success": True,
        "total": len(records),
        "workflows": records
    }


# --------------------------------------------------
# APPROVAL MANAGEMENT
# --------------------------------------------------

@app.get("/approvals/pending")
def pending_approvals():

    initialize_approvals()

    approvals = get_pending_approvals()

    return {
        "success": True,
        "total": len(approvals),
        "approvals": approvals
    }


@app.post("/approvals/{approval_id}/review")
def review_approval_request(
    approval_id: int,
    request: ApprovalReviewRequest
):

    if request.decision not in {"approved", "rejected"}:

        raise HTTPException(
            status_code=400,
            detail="Decision must be approved or rejected."
        )

    approval = get_approval_by_id(approval_id)

    if not approval:

        raise HTTPException(
            status_code=404,
            detail="Approval request not found."
        )

    if approval["status"] != "pending":

        raise HTTPException(
            status_code=409,
            detail="This approval has already been reviewed."
        )

    # Rejection never executes the action.
    if request.decision == "rejected":

        updated = review_approval(
            approval_id,
            "rejected"
        )

        if not updated:

            raise HTTPException(
                status_code=409,
                detail="Approval could not be updated."
            )

        return {
            "success": True,
            "approval_id": approval_id,
            "status": "rejected",
            "message": "Action rejected. Nothing was executed."
        }

    # Approve the request.
    updated = review_approval(
        approval_id,
        "approved"
    )

    if not updated:

        raise HTTPException(
            status_code=409,
            detail="Approval could not be updated."
        )

    # Claim the action exactly once.
    if not claim_approved_approval(approval_id):

        raise HTTPException(
            status_code=409,
            detail="Action is already being processed."
        )

    try:

        approval = get_approval_by_id(approval_id)

        if approval["tool_name"] != "send_email":

            raise ValueError(
                "No executor is configured for this action."
            )

        payload = approval.get("action_payload")

        if not payload:

            raise ValueError(
                "No stored email drafts found. "
                "This may be an older approval request."
            )

        email_drafts = json.loads(payload)

        if not isinstance(email_drafts, list):

            raise ValueError("Invalid email payload.")

        execution_result = simulate_send_emails(
            email_drafts
        )

        finish_approval_execution(
            approval_id,
            success=True
        )

        return {
            "success": True,
            "approval_id": approval_id,
            "status": "executed",
            "execution": execution_result,
            "message": (
                "Action simulated successfully. "
                "No real emails were sent."
            )
        }

    except Exception as error:

        finish_approval_execution(
            approval_id,
            success=False
        )

        raise HTTPException(
            status_code=500,
            detail=f"Approved action failed: {str(error)}"
        )


# --------------------------------------------------
# EXECUTION LOGS
# --------------------------------------------------

@app.get("/logs")
def execution_history():

    initialize_logs()

    logs = get_execution_logs()

    return {
        "success": True,
        "total": len(logs),
        "logs": logs
    }


# --------------------------------------------------
# AGENT ACTIVITY MONITORING
# --------------------------------------------------

@app.get("/monitoring/status")
def monitoring_status():

    with active_workflows_lock:

        running = list(active_workflows.values())

    return {
        "success": True,
        "agent_status": (
            "running" if running else "idle"
        ),
        "active_workflows": len(running),
        "workflows": running
    }


@app.get("/monitoring/summary")
def monitoring_summary():

    workflow_metrics = get_workflow_summary()

    task_metrics = get_execution_summary()

    with active_workflows_lock:

        active_count = len(active_workflows)

    return {
        "success": True,

        "agent": {
            "status": (
                "running" if active_count > 0 else "idle"
            ),
            "active_workflows": active_count
        },

        "workflows": workflow_metrics,

        "tasks": task_metrics
    }


@app.get("/monitoring/activity")
def monitoring_activity(limit: int = 20):

    if limit < 1 or limit > 100:

        raise HTTPException(
            status_code=400,
            detail="Limit must be between 1 and 100."
        )

    logs = get_execution_logs(limit=limit)

    workflows = get_workflow_history(limit=limit)

    return {
        "success": True,
        "recent_logs": logs,
        "recent_workflows": workflows
    }
