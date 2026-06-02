from functools import lru_cache
from typing import TypedDict

from langgraph.graph import END, StateGraph

from app.agents.query_planner import QueryPlannerAgent
from app.agents.report_skill_memory import ReportSkillMemoryAgent
from app.agents.sql_safety_executor import SQLSafetyExecutorAgent


class WorkflowState(TypedDict, total=False):
    task_id: str
    question: str
    template_mode: str
    user: dict
    started_at: float
    plan: dict
    generated_sql: str | None
    final_sql: str | None
    safety_result: dict
    risk_level: str
    status: str
    query_result: list[dict]
    result: list[dict]
    report: str
    agent_trace: list[dict]
    cost: dict
    mcp_status: dict
    error: str | None
    approval_request_no: str | None


def planner_node(state: WorkflowState) -> WorkflowState:
    return QueryPlannerAgent().run(dict(state))


def executor_node(state: WorkflowState) -> WorkflowState:
    return SQLSafetyExecutorAgent().run(dict(state))


def report_node(state: WorkflowState) -> WorkflowState:
    return ReportSkillMemoryAgent().run(dict(state))


@lru_cache
def get_query_workflow():
    workflow = StateGraph(WorkflowState)
    workflow.add_node("planner_node", planner_node)
    workflow.add_node("executor_node", executor_node)
    workflow.add_node("report_node", report_node)
    workflow.set_entry_point("planner_node")
    workflow.add_edge("planner_node", "executor_node")
    workflow.add_edge("executor_node", "report_node")
    workflow.add_edge("report_node", END)
    return workflow.compile()


def run_query_workflow(initial_state: WorkflowState) -> WorkflowState:
    return get_query_workflow().invoke(initial_state)
