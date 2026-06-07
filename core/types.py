"""
Shared types and data structures for the Claw workflow engine.
"""

from __future__ import annotations

import enum
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any


class Severity(enum.Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class EscalationLevel(enum.Enum):
    NONE = "none"
    NOTIFY = "notify"
    REVIEW = "review"
    IMMEDIATE = "immediate"


class WorkflowState(enum.Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    ESCALATED = "escalated"


@dataclass
class StepResult:
    """Result produced by a single workflow step."""
    step_name: str
    status: WorkflowState
    data: dict[str, Any] = field(default_factory=dict)
    error: str | None = None
    started_at: str = ""
    finished_at: str = ""
    duration_seconds: float = 0.0

    def to_dict(self) -> dict:
        return {
            "step_name": self.step_name,
            "status": self.status.value,
            "data": self.data,
            "error": self.error,
            "started_at": self.started_at,
            "finished_at": self.finished_at,
            "duration_seconds": round(self.duration_seconds, 3),
        }


@dataclass
class ClawOutput:
    """Final output envelope produced by a Claw after workflow completion."""
    claw_name: str
    workflow_state: WorkflowState
    input_data: dict[str, Any]
    steps: list[dict]
    result: dict[str, Any]
    escalation: EscalationLevel
    started_at: str
    finished_at: str
    duration_seconds: float

    def to_dict(self) -> dict:
        return {
            "claw_name": self.claw_name,
            "workflow_state": self.workflow_state.value,
            "input_data": self.input_data,
            "steps": self.steps,
            "result": self.result,
            "escalation": self.escalation.value,
            "started_at": self.started_at,
            "finished_at": self.finished_at,
            "duration_seconds": round(self.duration_seconds, 3),
        }
