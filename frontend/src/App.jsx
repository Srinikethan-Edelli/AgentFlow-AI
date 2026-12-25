import { useState, useEffect, useCallback } from "react";
import "./App.css";

import {
  getPendingApprovals,
  reviewApproval,
  getWorkflowHistory,
  getExecutionLogs,
  executeWorkflow as executeWorkflowAPI,
  getMonitoringStatus,
  getMonitoringSummary,
  getMonitoringActivity,
} from "./services/api";

function getEmailDrafts(approval) {
  try {
    let payload = approval?.action_payload;

    if (!payload) return [];

    if (typeof payload === "string") {
      payload = JSON.parse(payload);
    }

    if (Array.isArray(payload)) return payload;

    if (Array.isArray(payload?.emails)) {
      return payload.emails;
    }

    return [];
  } catch (error) {
    console.error("Could not read email payload:", error);
    return [];
  }
}

function formatDate(date) {
  if (!date) return "N/A";

  const parsed = new Date(date);

  if (Number.isNaN(parsed.getTime())) {
    return date;
  }

  return parsed.toLocaleString();
}

function formatDuration(duration) {
  if (duration === null || duration === undefined) {
    return "Not available";
  }

  if (duration < 1000) {
    return `${Number(duration).toFixed(2)} ms`;
  }

  return `${(Number(duration) / 1000).toFixed(2)} seconds`;
}

function StatusBadge({ status }) {
  const normalized = String(status || "unknown").toLowerCase();

  const statusClass = {
    completed: "success",
    executed: "success",
    approved: "success",
    simulated_sent: "success",
    running: "info",
    workflow_started: "info",
    waiting_for_approval: "warning",
    pending: "warning",
    pending_approval: "warning",
    duplicate_blocked: "warning",
    blocked: "warning",
    failed: "danger",
    workflow_failed: "danger",
    execution_failed: "danger",
    rejected: "danger",
    skipped: "neutral",
    idle: "neutral",
  }[normalized] || "neutral";

  return (
    <span className={`status-badge ${statusClass}`}>
      {normalized.replaceAll("_", " ")}
    </span>
  );
}

function EmailPreview({ email }) {
  return (
    <div className="email-preview">
      <div className="email-preview-header">
        <strong>{email.customer_name || "Customer"}</strong>
        <StatusBadge status={email.status || "draft"} />
      </div>

      <p><strong>To:</strong> {email.customer_email || "N/A"}</p>
      <p><strong>Order:</strong> {email.order_number || "N/A"}</p>
      <p><strong>Subject:</strong> {email.subject || "N/A"}</p>

      <div className="email-body">
        {email.body || "No email message available."}
      </div>

      <p className="email-note">
        Real email delivery: Not performed
      </p>
    </div>
  );
}

function MetricCard({ label, value, description, icon }) {
  return (
    <div className="stat-card">
      <div className="metric-heading">
        <span>{label}</span>
        <span className="metric-icon">{icon}</span>
      </div>

      <h2>{value ?? 0}</h2>

      <p>{description}</p>
    </div>
  );
}

/* REVIEW AGENT REPORT */

function ReviewReport({ review }) {
  if (!review || Object.keys(review).length === 0) {
    return (
      <section className="activity-card">
        <h3>Review Agent Report</h3>

        <p className="empty-message">
          No review report was returned by the backend for this workflow.
        </p>
      </section>
    );
  }

  const statistics = review.statistics || {};

  const issues = Array.isArray(review.issues)
    ? review.issues
    : [];

  const recommendations = Array.isArray(review.recommendations)
    ? review.recommendations
    : [];

  return (
    <section className="activity-card review-report">

      <div className="section-heading">
        <div>
          <h3>Review Agent Report</h3>

          <p>
            Automated quality review of the workflow execution.
          </p>
        </div>

        <StatusBadge
          status={review.review_status || "reviewed"}
        />
      </div>

      <div className="monitoring-detail-grid">

        <div className="monitoring-detail-card">
          <span>Quality Score</span>

          <strong>
            {review.quality_score === null ||
            review.quality_score === undefined
              ? "N/A"
              : `${review.quality_score}${
                  typeof review.quality_score === "number"
                    ? "/100"
                    : ""
                }`}
          </strong>
        </div>

        <div className="monitoring-detail-card">
          <span>Execution Status</span>

          <strong>
            {review.execution_status || "N/A"}
          </strong>
        </div>

        <div className="monitoring-detail-card">
          <span>Issues Found</span>

          <strong>{issues.length}</strong>
        </div>

        <div className="monitoring-detail-card">
          <span>Recommendations</span>

          <strong>{recommendations.length}</strong>
        </div>

      </div>

      <h4>Review Summary</h4>

      <p>
        {review.summary || "No review summary was provided."}
      </p>

      {Object.keys(statistics).length > 0 && (
        <>
          <h4>Execution Statistics</h4>

          <div className="result-summary">
            {Object.entries(statistics).map(([key, value]) => (
              <p key={key}>
                <strong>
                  {key.replaceAll("_", " ")}:
                </strong>{" "}

                {typeof value === "object" && value !== null
                  ? JSON.stringify(value)
                  : String(value ?? "N/A")}
              </p>
            ))}
          </div>
        </>
      )}

      <h4>Issues Identified</h4>

      {issues.length > 0 ? (
        <ul>
          {issues.map((issue, index) => (
            <li key={index}>
              {typeof issue === "object"
                ? JSON.stringify(issue)
                : String(issue)}
            </li>
          ))}
        </ul>
      ) : (
        <p className="empty-message">
          No issues were reported.
        </p>
      )}

      <h4>Recommendations</h4>

      {recommendations.length > 0 ? (
        <ul>
          {recommendations.map((recommendation, index) => (
            <li key={index}>
              {typeof recommendation === "object"
                ? JSON.stringify(recommendation)
                : String(recommendation)}
            </li>
          ))}
        </ul>
      ) : (
        <p className="empty-message">
          No recommendations were provided.
        </p>
      )}

      <details>
        <summary>View Complete Review Data</summary>

        <pre>
          {JSON.stringify(review, null, 2)}
        </pre>
      </details>

    </section>
  );
}

function App() {
  const [message, setMessage] = useState("");
  const [loading, setLoading] = useState(false);
  const [workflowResult, setWorkflowResult] = useState(null);
  const [error, setError] = useState("");

  const [approvals, setApprovals] = useState([]);
  const [approvalLoading, setApprovalLoading] = useState(false);
  const [approvalError, setApprovalError] = useState("");

  const [history, setHistory] = useState([]);
  const [historyLoading, setHistoryLoading] = useState(false);
  const [historyError, setHistoryError] = useState("");

  const [logs, setLogs] = useState([]);
  const [logsLoading, setLogsLoading] = useState(false);
  const [logsError, setLogsError] = useState("");

  const [processingApproval, setProcessingApproval] = useState(null);
  const [approvalResult, setApprovalResult] = useState(null);
  const [refreshing, setRefreshing] = useState(false);

  // Monitoring state
  const [agentStatus, setAgentStatus] = useState(null);
  const [monitoringSummary, setMonitoringSummary] = useState(null);
  const [monitoringActivity, setMonitoringActivity] = useState([]);
  const [monitoringError, setMonitoringError] = useState("");
  const [lastUpdated, setLastUpdated] = useState(null);

  const loadApprovals = useCallback(async () => {
    setApprovalLoading(true);
    setApprovalError("");

    try {
      const data = await getPendingApprovals();

      setApprovals(
        Array.isArray(data) ? data : data.approvals || []
      );
    } catch (err) {
      setApprovalError(err.message);
    } finally {
      setApprovalLoading(false);
    }
  }, []);

  const loadWorkflowHistory = useCallback(async () => {
    setHistoryLoading(true);
    setHistoryError("");

    try {
      const data = await getWorkflowHistory();

      setHistory(
        Array.isArray(data)
          ? data
          : data.workflows || data.history || []
      );
    } catch (err) {
      setHistoryError(err.message);
    } finally {
      setHistoryLoading(false);
    }
  }, []);

  const loadExecutionLogs = useCallback(async () => {
    setLogsLoading(true);
    setLogsError("");

    try {
      const data = await getExecutionLogs();

      setLogs(
        Array.isArray(data) ? data : data.logs || []
      );
    } catch (err) {
      setLogsError(err.message);
    } finally {
      setLogsLoading(false);
    }
  }, []);

  const loadMonitoring = useCallback(async () => {
    try {
      const [
        statusData,
        summaryData,
        activityData,
      ] = await Promise.all([
        getMonitoringStatus(),
        getMonitoringSummary(),
        getMonitoringActivity(20),
      ]);

      setAgentStatus(statusData);

      setMonitoringSummary(summaryData);

      setMonitoringActivity(
        activityData.recent_logs || []
      );

      setMonitoringError("");
      setLastUpdated(new Date());

    } catch (err) {
      setMonitoringError(err.message);
    }
  }, []);

  const refreshDashboard = useCallback(async () => {
    setRefreshing(true);

    try {
      await Promise.all([
        loadApprovals(),
        loadWorkflowHistory(),
        loadExecutionLogs(),
        loadMonitoring(),
      ]);
    } finally {
      setRefreshing(false);
    }
  }, [
    loadApprovals,
    loadWorkflowHistory,
    loadExecutionLogs,
    loadMonitoring,
  ]);

  useEffect(() => {
    refreshDashboard();

    // Refresh monitoring data every five seconds.
    const interval = setInterval(() => {
      loadMonitoring();
    }, 5000);

    return () => clearInterval(interval);
  }, [refreshDashboard, loadMonitoring]);

  async function executeWorkflow() {
    if (!message.trim()) {
      setError("Please enter a business request.");
      return;
    }

    setLoading(true);
    setError("");
    setWorkflowResult(null);
    setApprovalResult(null);

    try {
      const data = await executeWorkflowAPI(message.trim());

      setWorkflowResult(data);
      setMessage("");

      await refreshDashboard();

    } catch (err) {
      console.error("Workflow error:", err);
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  async function handleApproval(approvalId, decision) {
    if (processingApproval !== null) return;

    const confirmation = window.confirm(
      decision === "approved"
        ? "Are you sure you want to approve this action?"
        : "Are you sure you want to reject this action?"
    );

    if (!confirmation) return;

    setProcessingApproval(approvalId);
    setApprovalError("");
    setApprovalResult(null);

    try {
      const result = await reviewApproval(
        approvalId,
        decision
      );

      setApprovalResult({
        decision,
        data: result,
      });

      await refreshDashboard();

    } catch (err) {
      console.error("Approval review error:", err);

      setApprovalError(err.message);

      await loadApprovals();

    } finally {
      setProcessingApproval(null);
    }
  }

  // Dashboard analytics

  const totalWorkflows = history.length;

  const completedWorkflows = history.filter(
    (workflow) =>
      workflow.status === "completed" ||
      workflow.status === "executed"
  ).length;

  const waitingWorkflows = history.filter(
    (workflow) =>
      workflow.status === "waiting_for_approval"
  ).length;

  const failedWorkflows = history.filter(
    (workflow) =>
      workflow.status === "failed" ||
      workflow.status === "completed_with_errors"
  ).length;

  const completedTasks = logs.filter(
    (log) =>
      ["completed", "success", "executed"].includes(
        String(log.status).toLowerCase()
      )
  ).length;

  const failedTasks = logs.filter(
    (log) =>
      ["failed", "error", "execution_failed"].includes(
        String(log.status).toLowerCase()
      )
  ).length;

  const pendingLogCount = logs.filter(
    (log) =>
      [
        "pending_approval",
        "pending",
        "waiting_for_approval",
      ].includes(String(log.status).toLowerCase())
  ).length;

  const simulatedEmails = logs.filter(
    (log) => log.status === "simulated_sent"
  ).length;

  const workflowTasks =
    workflowResult?.execution?.results || [];

  const approvalExecution =
    approvalResult?.data?.execution;

  const workflowMetrics =
    monitoringSummary?.workflows || {};

  const taskMetrics =
    monitoringSummary?.tasks || {};

  const activeCount =
    agentStatus?.active_workflows ?? 0;

  const currentAgentStatus =
    agentStatus?.agent_status || "unknown";

  const recentWorkflows =
    history.slice(0, 5);

  return (
    <div className="app">

      {/* SIDEBAR */}

      <aside className="sidebar">
        <h2>⚡ AgentFlow AI</h2>

        <nav>
          <a className="active" href="#dashboard">Dashboard</a>
          <a href="#monitoring">Agent Monitoring</a>
          <a href="#workflow">Workflows</a>
          <a href="#timeline">Workflow Timeline</a>
          <a href="#approvals">Approvals</a>
          <a href="#execution-logs">Execution Logs</a>
          <a href="#history">History</a>
        </nav>

        <div className="sidebar-bottom">
          <p>AI Workflow Assistant</p>
          <span>Version 1.2</span>
        </div>
      </aside>

      {/* MAIN */}

      <main className="main-content" id="dashboard">

        <header className="topbar">

          <div>
            <h2>Dashboard</h2>
            <p>Manage your intelligent business workflows</p>
          </div>

          <div className="topbar-actions">

            <div className="status">
              <span className="status-dot"></span>
              System Online
            </div>

            <button
              className="secondary-button"
              type="button"
              onClick={refreshDashboard}
              disabled={refreshing}
            >
              {refreshing ? "Refreshing..." : "↻ Refresh"}
            </button>

          </div>
        </header>

        <section className="welcome">
          <h1>Welcome to AgentFlow AI 👋</h1>

          <p>
            Your intelligent assistant for autonomous business
            workflow automation.
          </p>
        </section>

        {/* AGENT MONITORING */}

        <section
          className="activity-card monitoring-section"
          id="monitoring"
        >

          <div className="section-heading">

            <div>
              <h2>Agent Activity Monitoring</h2>

              <p>
                Live status and performance of your workflow agent.
              </p>
            </div>

            <span className="live-indicator">
              <span className="live-dot"></span>
              AUTO REFRESH · 5 SEC
            </span>

          </div>

          {monitoringError && (
            <div className="error-message">
              Monitoring update failed: {monitoringError}
            </div>
          )}

          <div className="agent-status-panel">

            <div className="agent-status-left">

              <div
                className={`agent-status-icon ${currentAgentStatus}`}
              >
                <span>⚡</span>
              </div>

              <div>
                <span className="small-label">
                  CURRENT AGENT STATUS
                </span>

                <h3>
                  {currentAgentStatus === "running"
                    ? "Agent is working"
                    : currentAgentStatus === "idle"
                    ? "Agent is idle"
                    : "Status unavailable"}
                </h3>

                <p>
                  {activeCount} active workflow(s)
                </p>
              </div>

            </div>

            <StatusBadge status={currentAgentStatus} />

          </div>

          <div className="stats monitoring-stats">

            <MetricCard
              label="Total Workflows"
              value={workflowMetrics.total_workflows ?? 0}
              description="Recorded workflow runs"
              icon="▤"
            />

            <MetricCard
              label="Completed"
              value={workflowMetrics.completed_workflows ?? 0}
              description="Successfully completed"
              icon="✓"
            />

            <MetricCard
              label="Failed Workflows"
              value={workflowMetrics.failed_workflows ?? 0}
              description="Workflows needing attention"
              icon="!"
            />

            <MetricCard
              label="Waiting Workflows"
              value={workflowMetrics.waiting_workflows ?? 0}
              description="Awaiting approval or progress"
              icon="◷"
            />

          </div>

          <div className="monitoring-detail-grid">

            <div className="monitoring-detail-card">
              <span>Task success rate</span>

              <strong>
                {taskMetrics.success_rate ?? 0}%
              </strong>

              <div className="progress-track">
                <div
                  className="progress-fill"
                  style={{
                    width: `${Math.min(
                      100,
                      Math.max(
                        0,
                        taskMetrics.success_rate || 0
                      )
                    )}%`,
                  }}
                />
              </div>
            </div>

            <div className="monitoring-detail-card">
              <span>Average task duration</span>

              <strong>
                {formatDuration(
                  taskMetrics.average_duration_ms
                )}
              </strong>

              <small>
                Based on recorded task timings
              </small>
            </div>

            <div className="monitoring-detail-card">
              <span>Tasks completed</span>

              <strong>
                {taskMetrics.completed_tasks ?? 0}
              </strong>

              <small>
                {taskMetrics.failed_tasks ?? 0} failed task(s)
              </small>
            </div>

            <div className="monitoring-detail-card">
              <span>Pending or blocked tasks</span>

              <strong>
                {taskMetrics.pending_or_blocked_tasks ?? 0}
              </strong>

              <small>
                Includes approval and blocked states
              </small>
            </div>

          </div>

          <div className="monitoring-footer">

            <span>
              Last monitoring update:{" "}
              {lastUpdated
                ? lastUpdated.toLocaleTimeString()
                : "Loading..."}
            </span>

            <button
              type="button"
              className="text-button"
              onClick={loadMonitoring}
            >
              Update monitoring now
            </button>

          </div>

        </section>

        {/* MAIN ANALYTICS */}

        <section className="stats">

          <MetricCard
            label="Total Workflows"
            value={totalWorkflows}
            description="All recorded workflows"
            icon="▤"
          />

          <MetricCard
            label="Completed Workflows"
            value={completedWorkflows}
            description="Successfully completed"
            icon="✓"
          />

          <MetricCard
            label="Pending Approvals"
            value={approvals.length}
            description="Awaiting human review"
            icon="◷"
          />

          <MetricCard
            label="Failed Tasks"
            value={failedTasks}
            description="Require attention"
            icon="!"
          />

        </section>

        <section className="stats secondary-stats">

          <MetricCard
            label="Tasks Completed"
            value={completedTasks}
            description="From available execution logs"
            icon="✓"
          />

          <MetricCard
            label="Workflows Waiting"
            value={waitingWorkflows}
            description="Awaiting approval"
            icon="◷"
          />

          <MetricCard
            label="Pending Log Entries"
            value={pendingLogCount}
            description="Pending or approval entries"
            icon="⋯"
          />

          <MetricCard
            label="Simulated Emails"
            value={simulatedEmails}
            description="Recorded simulated email logs"
            icon="✉"
          />

        </section>

        {/* CREATE WORKFLOW */}

        <section className="workflow-card" id="workflow">

          <h2>Create a New Workflow</h2>

          <p>
            Describe what you want your AI agent to accomplish.
          </p>

          <textarea
            placeholder="Example: Analyse delayed orders, generate a report and prepare customer notification emails for approval..."
            value={message}
            onChange={(event) => setMessage(event.target.value)}
            disabled={loading}
          />

          <button
            type="button"
            disabled={!message.trim() || loading}
            onClick={executeWorkflow}
          >
            {loading
              ? "Executing Workflow..."
              : "⚡ Create Workflow"}
          </button>

        </section>

        {error && (
          <section className="activity-card">
            <h2>Workflow Error</h2>
            <p className="error-text">{error}</p>
          </section>
        )}

        {/* WORKFLOW RESULT */}

        {workflowResult && (
          <section className="activity-card">

            <h2>Workflow Execution Results</h2>

            <p>
              Workflow ID:{" "}
              <strong>
                {workflowResult.workflow_id ?? "N/A"}
              </strong>
            </p>

            <p>
              Execution Status:{" "}
              <StatusBadge
                status={
                  workflowResult.execution?.execution_status
                }
              />
            </p>

            {workflowResult.monitoring && (
              <div className="result-summary">

                <p>
                  <strong>Started:</strong>{" "}
                  {formatDate(
                    workflowResult.monitoring.started_at
                  )}
                </p>

                <p>
                  <strong>Finished:</strong>{" "}
                  {formatDate(
                    workflowResult.monitoring.finished_at
                  )}
                </p>

                <p>
                  <strong>Duration:</strong>{" "}
                  {formatDuration(
                    workflowResult.monitoring.duration_ms
                  )}
                </p>

              </div>
            )}

            <h3>AI Execution Plan</h3>

            <p>
              Goal: {workflowResult.plan?.goal || "N/A"}
            </p>

            {workflowResult.plan?.tasks?.map((task, index) => (
              <div
                className="task-card"
                key={task.step ?? index}
              >
                <strong>
                  Step {task.step}: {task.description}
                </strong>

                <p>Tool: {task.tool}</p>

                <p>
                  Approval required:{" "}
                  {task.requires_approval ? "Yes" : "No"}
                </p>
              </div>
            ))}

            <h3 className="subsection-heading">
              Task Execution Details
            </h3>

            {workflowTasks.map((item, index) => (
              <div
                className="task-card"
                key={item.step ?? index}
              >

                <strong>
                  Step {item.step}: {item.tool}
                </strong>

                <p>
                  Status: <StatusBadge status={item.status} />
                </p>

                {item.message && (
                  <p>{item.message}</p>
                )}

                {item.approval_id && (
                  <p>
                    Approval ID: {item.approval_id}
                  </p>
                )}

                {item.result && (
                  <details>
                    <summary>View tool output</summary>

                    <pre>
                      {JSON.stringify(item.result, null, 2)}
                    </pre>
                  </details>
                )}

              </div>
            ))}

            {/* NEW REVIEW AGENT SECTION */}

            <ReviewReport review={workflowResult.review} />

          </section>
        )}

        {/* WORKFLOW TIMELINE */}

        <section className="activity-card" id="timeline">

          <h2>Workflow Execution Timeline</h2>

          <p>
            Track the progress of your latest workflow.
          </p>

          {!workflowResult && (
            <p className="empty-message">
              Execute a workflow to see its timeline here.
            </p>
          )}

          {workflowTasks.map((item, index) => (
            <div
              className="timeline-item"
              key={item.step ?? index}
            >

              <div className="timeline-number">
                {item.step}
              </div>

              <div className="timeline-content">

                <strong>{item.tool}</strong>

                <p>
                  <StatusBadge status={item.status} />
                </p>

                {item.message && (
                  <p>{item.message}</p>
                )}

              </div>
            </div>
          ))}

        </section>

        {/* APPROVALS */}

        <section className="activity-card" id="approvals">

          <h2>Approval Management</h2>

          <p>
            Review sensitive actions before they are authorised.
          </p>

          <button
            type="button"
            onClick={loadApprovals}
            disabled={approvalLoading}
          >
            {approvalLoading
              ? "Loading..."
              : "Refresh Approvals"}
          </button>

          {approvalError && (
            <p className="error-text">
              {approvalError}
            </p>
          )}

          {!approvalLoading && approvals.length === 0 && (
            <p className="empty-message">
              No pending approvals found.
            </p>
          )}

          {approvals.map((approval) => {
            const emailDrafts = getEmailDrafts(approval);

            return (
              <div
                className="approval-card"
                key={approval.id}
              >

                <div className="section-heading">
                  <h3>Approval #{approval.id}</h3>

                  <StatusBadge status={approval.status} />
                </div>

                <p>
                  <strong>Workflow:</strong>{" "}
                  {approval.workflow_goal}
                </p>

                <p>
                  <strong>Action:</strong>{" "}
                  {approval.tool_name}
                </p>

                <p>
                  <strong>Details:</strong>{" "}
                  {approval.action_details}
                </p>

                <p>
                  <strong>Requested:</strong>{" "}
                  {formatDate(approval.created_at)}
                </p>

                {approval.tool_name === "send_email" && (
                  <div className="email-section">

                    <h3>Customer Email Preview</h3>

                    <p>
                      Review these messages before approving
                      the simulated send action.
                    </p>

                    {emailDrafts.length > 0 ? (
                      <>
                        <p>
                          Total email drafts:{" "}
                          <strong>{emailDrafts.length}</strong>
                        </p>

                        {emailDrafts.map((email, index) => (
                          <EmailPreview
                            key={email.order_number || index}
                            email={email}
                          />
                        ))}
                      </>
                    ) : (
                      <p className="warning-text">
                        Email preview data is unavailable.
                      </p>
                    )}

                  </div>
                )}

                <div className="button-row">

                  <button
                    type="button"
                    disabled={processingApproval !== null}
                    onClick={() =>
                      handleApproval(
                        approval.id,
                        "approved"
                      )
                    }
                  >
                    {processingApproval === approval.id
                      ? "Processing..."
                      : "Approve"}
                  </button>

                  <button
                    type="button"
                    className="danger-button"
                    disabled={processingApproval !== null}
                    onClick={() =>
                      handleApproval(
                        approval.id,
                        "rejected"
                      )
                    }
                  >
                    Reject
                  </button>

                </div>

              </div>
            );
          })}

          {approvalResult && (
            <div className="approval-result">

              <h3>Approval Result</h3>

              <p>
                Decision:{" "}
                <StatusBadge
                  status={approvalResult.data?.status}
                />
              </p>

              <p>
                {approvalResult.data?.message}
              </p>

              {approvalExecution?.results && (
                <>
                  <h3>Simulated Email Execution</h3>

                  {approvalExecution.results.map(
                    (email, index) => (
                      <div
                        className="task-card"
                        key={email.order_number || index}
                      >

                        <strong>
                          {email.customer_name}
                        </strong>

                        <p>{email.customer_email}</p>

                        <p>
                          Order: {email.order_number}
                        </p>

                        <StatusBadge status={email.status} />

                        <p>{email.message}</p>

                      </div>
                    )
                  )}

                  <p>
                    Real emails sent:{" "}
                    {approvalExecution.results.filter(
                      (email) => email.sent === true
                    ).length}
                  </p>

                </>
              )}

              <details>
                <summary>
                  View complete approval response
                </summary>

                <pre>
                  {JSON.stringify(
                    approvalResult.data,
                    null,
                    2
                  )}
                </pre>
              </details>

            </div>
          )}

        </section>

        {/* RECENT ACTIVITY */}

        <section className="activity-card">

          <div className="section-heading">

            <div>
              <h2>Recent Agent Activity</h2>

              <p>
                Latest events recorded by the backend.
              </p>
            </div>

            <span className="live-indicator">
              LATEST EVENTS
            </span>

          </div>

          {monitoringActivity.length === 0 && (
            <p className="empty-message">
              No monitoring activity available yet.
            </p>
          )}

          {monitoringActivity.slice(0, 10).map(
            (log, index) => (
              <div
                className="activity-row"
                key={log.id ?? index}
              >

                <div className="activity-marker">•</div>

                <div className="activity-row-content">

                  <div className="section-heading">

                    <strong>
                      {log.tool_name || "Agent activity"}
                    </strong>

                    <StatusBadge status={log.status} />

                  </div>

                  <p>
                    {log.message || "No message available."}
                  </p>

                  <small>
                    {formatDate(log.created_at)}
                  </small>

                </div>
              </div>
            )
          )}

        </section>

        {/* WORKFLOW HISTORY */}

        <section className="activity-card" id="history">

          <h2>Workflow History</h2>

          <p>
            View previously executed AI workflows.
          </p>

          <button
            type="button"
            onClick={loadWorkflowHistory}
            disabled={historyLoading}
          >
            {historyLoading
              ? "Loading..."
              : "Refresh Workflow History"}
          </button>

          {historyError && (
            <p className="error-text">
              {historyError}
            </p>
          )}

          {history.length === 0 && !historyLoading && (
            <p className="empty-message">
              No workflow history found.
            </p>
          )}

          {history.length > 0 && (
            <div className="table-wrapper">

              <table>

                <thead>
                  <tr>
                    <th>ID</th>
                    <th>Workflow Goal</th>
                    <th>Status</th>
                    <th>Duration</th>
                    <th>Date</th>
                  </tr>
                </thead>

                <tbody>

                  {history.map((workflow, index) => (
                    <tr key={workflow.id ?? index}>

                      <td>
                        #{workflow.id ?? "N/A"}
                      </td>

                      <td>
                        {workflow.goal ||
                          workflow.workflow_goal ||
                          "N/A"}
                      </td>

                      <td>
                        <StatusBadge status={workflow.status} />
                      </td>

                      <td>
                        {formatDuration(workflow.duration_ms)}
                      </td>

                      <td>
                        {formatDate(
                          workflow.started_at ||
                          workflow.created_at
                        )}
                      </td>

                    </tr>
                  ))}

                </tbody>

              </table>

            </div>
          )}

          {recentWorkflows.length > 0 && (
            <p className="muted-text">
              Showing {recentWorkflows.length} latest workflow
              records in the recent-workflow summary.
            </p>
          )}

        </section>

        {/* EXECUTION LOGS */}

        <section className="activity-card" id="execution-logs">

          <h2>Execution Logs</h2>

          <p>
            Monitor actions performed by your AI agent.
          </p>

          <button
            type="button"
            onClick={loadExecutionLogs}
            disabled={logsLoading}
          >
            {logsLoading
              ? "Loading..."
              : "Refresh Execution Logs"}
          </button>

          {logsError && (
            <p className="error-text">
              {logsError}
            </p>
          )}

          {logs.length === 0 && !logsLoading && (
            <p className="empty-message">
              No execution logs found.
            </p>
          )}

          {logs.length > 0 && (
            <div className="table-wrapper">

              <table>

                <thead>
                  <tr>
                    <th>ID</th>
                    <th>Tool</th>
                    <th>Step</th>
                    <th>Status</th>
                    <th>Message</th>
                    <th>Duration</th>
                    <th>Date</th>
                  </tr>
                </thead>

                <tbody>

                  {logs.map((log, index) => (
                    <tr key={log.id ?? index}>

                      <td>
                        #{log.id ?? "N/A"}
                      </td>

                      <td>
                        {log.tool_name || "N/A"}
                      </td>

                      <td>
                        {log.step ?? "N/A"}
                      </td>

                      <td>
                        <StatusBadge status={log.status} />
                      </td>

                      <td>
                        {log.message || "N/A"}
                      </td>

                      <td>
                        {formatDuration(log.duration_ms)}
                      </td>

                      <td>
                        {formatDate(log.created_at)}
                      </td>

                    </tr>
                  ))}

                </tbody>

              </table>

            </div>
          )}

        </section>

        <footer className="app-footer">
          AgentFlow AI · Intelligent Business Workflow Automation
        </footer>

      </main>
    </div>
  );
}

export default App;