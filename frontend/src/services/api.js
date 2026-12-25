const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000";

async function apiRequest(endpoint, options = {}) {
  let response;

  try {
    response = await fetch(`${API_BASE_URL}${endpoint}`, {
      ...options,
      headers: {
        "Content-Type": "application/json",
        ...options.headers,
      },
    });
  } catch (error) {
    throw new Error(
      "Cannot connect to AgentFlow AI backend. Check whether the backend is running."
    );
  }

  const data = await response.json().catch(() => ({}));

  if (!response.ok) {
    throw new Error(
      data.detail || data.message || "Something went wrong."
    );
  }

  return data;
}

export async function getPendingApprovals() {
  return apiRequest("/approvals/pending");
}

export async function reviewApproval(approvalId, decision) {
  return apiRequest(`/approvals/${approvalId}/review`, {
    method: "POST",
    body: JSON.stringify({ decision }),
  });
}

export async function getWorkflowHistory() {
  return apiRequest("/workflows/history");
}

export async function getExecutionLogs() {
  return apiRequest("/logs");
}

export async function executeWorkflow(message) {
  return apiRequest("/workflows/execute", {
    method: "POST",
    body: JSON.stringify({ message }),
  });
}

export async function getMonitoringStatus() {
  return apiRequest("/monitoring/status");
}

export async function getMonitoringSummary() {
  return apiRequest("/monitoring/summary");
}

export async function getMonitoringActivity(limit = 20) {
  return apiRequest(`/monitoring/activity?limit=${limit}`);
}
