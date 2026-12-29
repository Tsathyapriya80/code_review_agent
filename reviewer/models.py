"""Data model for review findings. See rubric.md for the definitions."""

from enum import StrEnum

from pydantic import BaseModel, Field


class AgentName(StrEnum):
    BUG = "bug"
    SECURITY = "security"
    TEST_COVERAGE = "test_coverage"


class Severity(StrEnum):
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class Confidence(StrEnum):
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class Finding(BaseModel):
    agent: AgentName
    file: str = Field(min_length=1)
    line: int = Field(ge=1)
    severity: Severity
    confidence: Confidence
    problem: str = Field(min_length=1)
    evidence: str = Field(min_length=1)
    fix: str = Field(min_length=1)
    # True for findings made by a fixed rule and not by the model.
    rule_based: bool = False
