"""
BaseClaw — the workflow execution engine inherited by every Claw.

Responsibilities:
  - Register ordered workflow steps
  - Execute steps sequentially with shared context
  - Handle exceptions per-step (log, attempt recovery, escalate)
  - Produce a structured ClawOutput envelope
  - Persist outputs and workflow history to disk
"""

from __future__ import annotations

import json
import time
import traceback
from abc import ABC, abstractmethod
from datetime import datetime
from pathlib import Path
from typing import Any, Callable

from config import OUTPUT_DIR, AI_PROVIDER
from core.logger import ClawLogger
from core.types import (
    ClawOutput,
    EscalationLevel,
    StepResult,
    WorkflowState,
)


class BaseClaw(ABC):
    """Abstract base for all Claw implementations."""

    name: str = "base"
    description: str = ""

    def __init__(self):
        self.logger = ClawLogger(self.name)
        self._provider = AI_PROVIDER
        self._init_provider()
        self._steps: list[tuple[str, Callable]] = []
        self._register_steps()

    def _init_provider(self):
        """Initialise the configured AI provider."""
        if self._provider == "openrouter":
            from config import validate_openrouter_key
            validate_openrouter_key()
            self.logger.info("Using OpenRouter provider")
        elif self._provider == "groq":
            from config import validate_groq_key
            validate_groq_key()
            self.logger.info("Using Groq provider")
        else:
            from config import get_gemini_model
            self.model = get_gemini_model()
            self.logger.info("Using Gemini provider")

    # ------------------------------------------------------------------
    # Step registration
    # ------------------------------------------------------------------

    def _register_steps(self):
        """Populate self._steps from the subclass definition."""
        for step_name, handler in self.define_steps():
            self._steps.append((step_name, handler))

    @abstractmethod
    def define_steps(self) -> list[tuple[str, Callable]]:
        """Return an ordered list of (step_name, handler_method) tuples."""
        ...

    # ------------------------------------------------------------------
    # AI helper (provider-agnostic)
    # ------------------------------------------------------------------

    def ask_gemini(self, prompt: str) -> str:
        """Send a prompt to the AI provider and return the text response.

        Routes to OpenRouter, Groq, or Gemini based on config.
        Retries once on transient errors.
        """
        for attempt in range(2):
            try:
                if self._provider == "openrouter":
                    return self._call_openai_compatible(
                        prompt, "openrouter"
                    )
                elif self._provider == "groq":
                    return self._call_openai_compatible(
                        prompt, "groq"
                    )
                else:
                    response = self.model.generate_content(prompt)
                    return response.text
            except Exception as exc:
                if attempt == 0:
                    self.logger.warn(f"AI call failed (attempt 1), retrying: {exc}")
                    time.sleep(2)
                else:
                    raise

    def ask_gemini_json(self, prompt: str) -> dict:
        """Send a prompt to the AI provider and parse the response as JSON.

        The prompt should instruct the model to reply with pure JSON.
        Strips markdown fences if present.
        """
        raw = self.ask_gemini(prompt)
        cleaned = raw.strip()
        if cleaned.startswith("```"):
            lines = cleaned.split("\n")
            lines = [l for l in lines if not l.strip().startswith("```")]
            cleaned = "\n".join(lines)
        return json.loads(cleaned)

    def _call_openai_compatible(self, prompt: str, provider: str) -> str:
        """Call an OpenAI-compatible API (OpenRouter or Groq)."""
        import requests

        if provider == "openrouter":
            from config import (
                OPENROUTER_API_KEY, OPENROUTER_MODEL, OPENROUTER_API_URL,
            )
            url = OPENROUTER_API_URL
            key = OPENROUTER_API_KEY
            model = OPENROUTER_MODEL
        else:
            from config import GROQ_API_KEY, GROQ_MODEL, GROQ_API_URL
            url = GROQ_API_URL
            key = GROQ_API_KEY
            model = GROQ_MODEL

        resp = requests.post(
            url,
            headers={
                "Authorization": f"Bearer {key}",
                "Content-Type": "application/json",
            },
            json={
                "model": model,
                "messages": [{"role": "user", "content": prompt}],
                "temperature": 0.3,
                "max_tokens": 4096,
            },
            timeout=120,
        )
        resp.raise_for_status()
        data = resp.json()
        return data["choices"][0]["message"]["content"]

    # ------------------------------------------------------------------
    # Workflow execution
    # ------------------------------------------------------------------

    def execute(self, input_data: dict[str, Any]) -> ClawOutput:
        """Run the full workflow and return a structured ClawOutput."""
        self.logger.info(f"Workflow started for {self.name}")
        workflow_start = datetime.now()
        context: dict[str, Any] = {"input": input_data}
        step_results: list[StepResult] = []
        escalation = EscalationLevel.NONE
        overall_state = WorkflowState.RUNNING

        for step_name, handler in self._steps:
            self.logger.step_start(step_name)
            t0 = time.time()
            sr = StepResult(
                step_name=step_name,
                status=WorkflowState.RUNNING,
                started_at=datetime.now().isoformat(),
            )
            try:
                result_data = handler(context)
                elapsed = time.time() - t0
                sr.status = WorkflowState.COMPLETED
                sr.data = result_data if isinstance(result_data, dict) else {}
                sr.finished_at = datetime.now().isoformat()
                sr.duration_seconds = elapsed
                context[step_name] = sr.data
                self.logger.step_end(step_name, elapsed)
            except Exception as exc:
                elapsed = time.time() - t0
                sr.status = WorkflowState.FAILED
                sr.error = f"{type(exc).__name__}: {exc}"
                sr.finished_at = datetime.now().isoformat()
                sr.duration_seconds = elapsed
                self.logger.step_fail(step_name, sr.error)

                # Escalation on failure
                escalation = EscalationLevel.REVIEW
                self.logger.escalation(
                    escalation.value,
                    f"Step '{step_name}' failed — {sr.error}",
                )
                overall_state = WorkflowState.FAILED
                step_results.append(sr)
                break

            step_results.append(sr)

        if overall_state != WorkflowState.FAILED:
            overall_state = WorkflowState.COMPLETED

        # Check if the claw itself signals escalation in its result
        final_data = self._build_final_result(context, step_results)
        if final_data.get("escalation_recommended"):
            escalation = max(
                escalation,
                EscalationLevel.NOTIFY,
                key=lambda e: list(EscalationLevel).index(e),
            )

        workflow_end = datetime.now()
        output = ClawOutput(
            claw_name=self.name,
            workflow_state=overall_state,
            input_data=input_data,
            steps=[sr.to_dict() for sr in step_results],
            result=final_data,
            escalation=escalation,
            started_at=workflow_start.isoformat(),
            finished_at=workflow_end.isoformat(),
            duration_seconds=(workflow_end - workflow_start).total_seconds(),
        )

        self._persist(output)
        self.logger.info(
            f"Workflow finished — state={overall_state.value}, "
            f"escalation={escalation.value}, "
            f"duration={output.duration_seconds:.2f}s"
        )
        return output

    # ------------------------------------------------------------------
    # Subclass hook for final result assembly
    # ------------------------------------------------------------------

    def _build_final_result(
        self, context: dict, step_results: list[StepResult]
    ) -> dict:
        """Override in subclass to customise the final result dict.

        Default implementation merges all step data.
        """
        merged: dict[str, Any] = {}
        for sr in step_results:
            if sr.status == WorkflowState.COMPLETED:
                merged[sr.step_name] = sr.data
        return merged

    # ------------------------------------------------------------------
    # Persistence
    # ------------------------------------------------------------------

    def _persist(self, output: ClawOutput):
        """Save the structured output and a human-readable report."""
        out_dir = OUTPUT_DIR / self.name
        out_dir.mkdir(parents=True, exist_ok=True)

        json_path = out_dir / f"result_{self.logger.run_id}.json"
        with open(json_path, "w", encoding="utf-8") as fh:
            json.dump(output.to_dict(), fh, indent=2, default=str)
        self.logger.info(f"Structured output saved to {json_path}")

        report_path = out_dir / f"report_{self.logger.run_id}.md"
        report = self._render_report(output)
        with open(report_path, "w", encoding="utf-8") as fh:
            fh.write(report)
        self.logger.info(f"Report saved to {report_path}")

    def _render_report(self, output: ClawOutput) -> str:
        """Produce a Markdown report from the output."""
        lines = [
            f"# {self.name} — Execution Report",
            f"",
            f"**Status:** {output.workflow_state.value}",
            f"**Escalation:** {output.escalation.value}",
            f"**Duration:** {output.duration_seconds:.2f}s",
            f"**Started:** {output.started_at}",
            f"**Finished:** {output.finished_at}",
            f"",
            f"## Input",
            f"```json",
            json.dumps(output.input_data, indent=2, default=str),
            f"```",
            f"",
            f"## Workflow Steps",
            f"",
        ]
        for step in output.steps:
            status_icon = "✅" if step["status"] == "completed" else "❌"
            lines.append(
                f"### {status_icon} {step['step_name']} "
                f"({step['duration_seconds']:.2f}s)"
            )
            if step.get("error"):
                lines.append(f"\n**Error:** {step['error']}\n")
            if step.get("data"):
                lines.append("```json")
                lines.append(json.dumps(step["data"], indent=2, default=str)[:2000])
                lines.append("```\n")

        lines.append("## Final Result\n")
        lines.append("```json")
        lines.append(json.dumps(output.result, indent=2, default=str)[:5000])
        lines.append("```\n")

        return "\n".join(lines)
