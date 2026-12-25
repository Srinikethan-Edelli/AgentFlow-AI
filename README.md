# AgentFlow AI — Autonomous Business Workflow Assistant

An AI-powered business workflow automation platform built with **Python, FastAPI, LangGraph, React, and Ollama**.

AgentFlow AI transforms business requests into structured execution plans, runs approved tools, monitors workflow performance, and reviews execution quality.

## Key Features

- **AI Workflow Planning:** Converts natural-language requests into structured task plans.
- **Tool Execution:** Searches orders, analyses delays, generates reports, and drafts customer emails.
- **Human-in-the-Loop Approval:** Requires approval before sensitive actions.
- **Safety Controls:** Prevents duplicate approvals and unauthorised sensitive actions.
- **Retry Mechanism:** Retries eligible operations after temporary failures.
- **Workflow History:** Stores previous workflow executions using SQLite.
- **Monitoring Dashboard:** Tracks workflow status, execution logs, and performance metrics.
- **AI Review Agent:** Evaluates execution results and provides quality scores, issues, and recommendations.
- **Local AI Model:** Uses Ollama with Qwen 2.5 1.5B without requiring a paid AI API.

## Technology Stack

| Component | Technology |
|---|---|
| Frontend | React, Vite |
| Backend | Python, FastAPI |
| Agent orchestration | LangGraph |
| Local AI | Ollama, Qwen 2.5 1.5B |
| Database | SQLite |
| API documentation | FastAPI Swagger |

## Architecture

User Request → AI Planner → Workflow Executor → Tool Execution → Review Agent → Results and Monitoring

Sensitive actions follow a separate human approval process.

## Getting Started

### Prerequisites

- Python 3.10+
- Node.js and npm
- Ollama

### 1. Start Ollama

Install Ollama and download the model:

```bash
ollama pull qwen2.5:1.5b
```

### 2. Start the backend

```bash
cd backend
python -m venv venv
```

Activate the environment on Windows:

```powershell
.\venv\Scripts\Activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Start the API:

```bash
uvicorn app.main:app --reload
```

Backend: http://127.0.0.1:8000

Swagger documentation: http://127.0.0.1:8000/docs

### 3. Start the frontend

Open another terminal:

```bash
cd frontend
npm install
npm run dev
```

Frontend: http://localhost:5173

## Example Workflow

**Request:** Analyse delayed orders and generate a report.

1. AI Planner creates an execution plan.
2. Executor analyses delayed orders.
3. Report generation tool creates the report.
4. Review Agent evaluates execution quality.
5. Dashboard displays the results and monitoring information.

## Safety

Sensitive actions require human approval. Email delivery is simulated in the current implementation and does not contact real customers.

## Project Purpose

This project demonstrates practical skills in AI agents, workflow automation, backend API development, frontend integration, database management, human approval systems, and execution monitoring.

## Author

**Srinikethan Edelli**

GitHub: https://github.com/Srinikethan-Edelli

---

*Built as an AI-powered business automation and workflow orchestration project.*


## Application Screenshots

### 1. Main Dashboard
![AgentFlow AI Dashboard] "c:\Users\Rohith\OneDrive\Pictures\Screenshots\Screenshot (826).png"

### 2. Workflow Execution
![Workflow Execution] "c:\Users\Rohith\OneDrive\Pictures\Screenshots\Screenshot (827).png"

### 3. Review Agent Report
![Review Agent] "c:\Users\Rohith\OneDrive\Pictures\Screenshots\Screenshot (828).png"

### 4. Human Approval Management
![Approvals] "C:\Users\Rohith\OneDrive\Pictures\Screenshots\Screenshot (829).png"

### 5. Monitoring and Analytics
![Monitoring] "C:\Users\Rohith\OneDrive\Pictures\Screenshots\Screenshot (830).png"
