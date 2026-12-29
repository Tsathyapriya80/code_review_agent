"""The three review agents, by name."""

from reviewer.agents.bug_agent import run_bug_agent
from reviewer.agents.coverage_agent import run_coverage_agent
from reviewer.agents.security_agent import run_security_agent
from reviewer.models import AgentName

AGENTS = {
    AgentName.BUG: run_bug_agent,
    AgentName.SECURITY: run_security_agent,
    AgentName.TEST_COVERAGE: run_coverage_agent,
}
