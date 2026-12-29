"""Agent 2: finds security vulnerabilities, using the model and rule-based checks."""

from langchain_core.language_models import BaseChatModel

from reviewer.agents.base import AgentResult, run_agent
from reviewer.agents.secret_rules import find_hardcoded_secrets
from reviewer.loader import CodeFile
from reviewer.models import AgentName

SECURITY_INSTRUCTIONS = """You are a code reviewer looking for security vulnerabilities in Python.
Look for: SQL, command and code injection, hardcoded passwords, keys and tokens, unsafe
deserialization, path traversal, weak password hashing or cryptography, disabled certificate
checks, missing permission checks and sensitive data written to logs.
Report only problems an attacker could use. Code that already handles input safely is not a finding.
Do not report ordinary bugs, missing tests, style, naming, typing or documentation.

Severity:
- critical: exploitable security hole or data loss (for example SQL injection or a hardcoded password)
- high: serious security weakness, fix before merging (for example a missing permission check)
- medium: weakness that needs unusual conditions to exploit
- low: minor hardening suggestion"""


def run_security_agent(files: list[CodeFile], llm: BaseChatModel) -> AgentResult:
    code_files = [f for f in files if not f.is_test]
    result = run_agent(AgentName.SECURITY, SECURITY_INSTRUCTIONS, code_files, llm)
    for file in code_files:
        try:
            result.findings.extend(find_hardcoded_secrets(file))
        except SyntaxError:
            result.errors.append(f"{file.path}: could not parse the file to check for hardcoded secrets")
    return result
