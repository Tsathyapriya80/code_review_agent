"""Agent 1: finds bugs and anti-patterns."""

from langchain_core.language_models import BaseChatModel

from reviewer.agents.base import AgentResult, run_agent
from reviewer.loader import CodeFile
from reviewer.models import AgentName

BUG_INSTRUCTIONS = """You are a code reviewer looking for bugs and anti-patterns in Python.
Look for: wrong logic, off-by-one errors, unhandled None or empty input, swallowed exceptions,
resources that are never closed, mutable default arguments and race conditions.
Do not report security vulnerabilities, missing tests, style, naming, typing or documentation.

Severity:
- critical: data loss, or a crash that stops the main function
- high: likely bug, fix before merging
- medium: edge-case bug or anti-pattern
- low: minor maintainability issue"""


def run_bug_agent(files: list[CodeFile], llm: BaseChatModel) -> AgentResult:
    return run_agent(AgentName.BUG, BUG_INSTRUCTIONS, [f for f in files if not f.is_test], llm)
