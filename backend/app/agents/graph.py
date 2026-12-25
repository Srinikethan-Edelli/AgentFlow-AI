
from typing import TypedDict, Any

from langgraph.graph import StateGraph, START, END

from app.agents.planner import create_execution_plan
from app.agents.executor import execute_plan
from app.agents.review_agent import review_execution


# Information passed between LangGraph nodes
class AgentFlowState(TypedDict, total=False):

    message: str
    plan: dict[str, Any]
    execution: dict[str, Any]
    review: dict[str, Any]


# NODE 1: AI Planning Agent
def planner_node(state: AgentFlowState):

    user_message = state["message"]

    plan = create_execution_plan(user_message)

    print("\nPlanner Agent completed.")

    return {
        "plan": plan
    }


# NODE 2: Execution Agent
def execution_node(state: AgentFlowState):

    plan = state["plan"]

    result = execute_plan(plan)

    print("\nExecution Agent completed.")

    return {
        "execution": result
    }


# NODE 3: Review Agent
def review_node(state: AgentFlowState):

    execution = state.get("execution", {})

    review = review_execution(execution)

    print("\nReview Agent completed.")
    print("Review status:", review["review_status"])
    print("Quality score:", review["quality_score"])

    return {
        "review": review
    }


# Build the complete multi-agent workflow
def build_agentflow():

    graph = StateGraph(AgentFlowState)

    graph.add_node("planner", planner_node)
    graph.add_node("executor", execution_node)
    graph.add_node("reviewer", review_node)

    graph.add_edge(START, "planner")

    graph.add_edge("planner", "executor")

    graph.add_edge("executor", "reviewer")

    graph.add_edge("reviewer", END)

    return graph.compile()


# Compile the workflow
agentflow = build_agentflow()


# Run the complete AgentFlow AI system
def run_agentflow(user_message: str):

    result = agentflow.invoke({
        "message": user_message
    })

    return result
