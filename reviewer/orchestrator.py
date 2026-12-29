"""LangGraph workflow: the three agents fan out, their findings are verified, then combined."""

import operator
from collections.abc import Callable
from typing import Annotated, TypedDict

from langchain_core.language_models import BaseChatModel
from langgraph.graph import END, START, StateGraph

from reviewer.agents.base import AgentResult
from reviewer.agents.registry import AGENTS
from reviewer.agents.verifier import Dispute, verify_findings
from reviewer.loader import CodeFile
from reviewer.models import AgentName, Finding
from reviewer.report import Group, prioritize


class ReviewState(TypedDict):
    files: list[CodeFile]
    results: Annotated[dict[AgentName, AgentResult], operator.or_]
    findings: list[Finding]
    disputed: list[Dispute]
    verify_errors: list[str]
    groups: list[Group]


def build_graph(llm: BaseChatModel, progress: Callable[[str], None], verify: bool = True):
    def agent_node(name: AgentName):
        def node(state: ReviewState):
            result = AGENTS[name](state["files"], llm)
            progress(f"{name} agent finished: {len(result.findings)} finding(s)")
            return {"results": {name: result}}

        return node

    def verify_node(state: ReviewState):
        findings = [finding for name in AGENTS for finding in state["results"][name].findings]
        disputed, errors = [], []
        if verify:
            findings, disputed, errors = verify_findings(state["files"], findings, llm)
            progress(f"verification finished: {len(disputed)} finding(s) disputed")
        return {"findings": findings, "disputed": disputed, "verify_errors": errors}

    def combine(state: ReviewState):
        return {"groups": prioritize(state["findings"])}

    graph = StateGraph(ReviewState)
    for name in AGENTS:
        graph.add_node(str(name), agent_node(name))
        graph.add_edge(START, str(name))
    graph.add_node("verify", verify_node)
    graph.add_node("combine", combine)
    graph.add_edge([str(name) for name in AGENTS], "verify")
    graph.add_edge("verify", "combine")
    graph.add_edge("combine", END)
    return graph.compile()


def review(
    files: list[CodeFile], llm: BaseChatModel, progress: Callable[[str], None] = print, verify: bool = True
) -> ReviewState:
    return build_graph(llm, progress, verify).invoke({"files": files, "results": {}})
