"""
AI Research Claw

Workflow:
  Research Request → Gather Context → Analyze Findings →
  Compare Alternatives → Generate Recommendation → Produce Structured Report

Owns the entire research lifecycle autonomously.  Human intervention is
limited to providing the initial research request.
"""

from __future__ import annotations

import json
from typing import Any, Callable

from core.base_claw import BaseClaw


class ResearchClaw(BaseClaw):
    name = "research"
    description = (
        "Autonomous research agent that gathers context, analyses findings, "
        "compares alternatives, and produces a structured recommendation report."
    )

    def define_steps(self) -> list[tuple[str, Callable]]:
        return [
            ("gather_context", self.step_gather_context),
            ("analyze_findings", self.step_analyze_findings),
            ("compare_alternatives", self.step_compare_alternatives),
            ("generate_recommendation", self.step_generate_recommendation),
            ("produce_report", self.step_produce_report),
        ]

    # ------------------------------------------------------------------
    # Step 1: Gather Context
    # ------------------------------------------------------------------

    def step_gather_context(self, ctx: dict[str, Any]) -> dict:
        topic = ctx["input"]["topic"]
        scope = ctx["input"].get("scope", "general")
        constraints = ctx["input"].get("constraints", "none")

        prompt = f"""You are a senior research analyst.  Break down the
following research topic into 4-6 key aspects that need investigation.
For each aspect, provide:
- aspect_name: short title
- description: what to investigate
- importance: high / medium / low
- key_questions: list of 2-3 questions to answer

Research topic: {topic}
Scope: {scope}
Constraints: {constraints}

Respond with ONLY valid JSON (no markdown fences):
{{"aspects": [...]}}"""

        data = self.ask_gemini_json(prompt)
        self.logger.info(f"Identified {len(data.get('aspects', []))} research aspects")
        return data

    # ------------------------------------------------------------------
    # Step 2: Analyze Findings
    # ------------------------------------------------------------------

    def step_analyze_findings(self, ctx: dict[str, Any]) -> dict:
        topic = ctx["input"]["topic"]
        aspects = json.dumps(ctx["gather_context"]["aspects"], indent=2)

        prompt = f"""You are a senior research analyst.  Given the research
aspects below, provide a detailed analysis for each aspect.

Topic: {topic}
Aspects:
{aspects}

For each aspect, produce:
- aspect_name: matching the aspect above
- findings: 3-5 key findings (strings)
- evidence_strength: strong / moderate / weak
- confidence: 0.0 to 1.0

Respond with ONLY valid JSON (no markdown fences):
{{"analyses": [...]}}"""

        data = self.ask_gemini_json(prompt)
        self.logger.info(f"Completed analysis for {len(data.get('analyses', []))} aspects")
        return data

    # ------------------------------------------------------------------
    # Step 3: Compare Alternatives
    # ------------------------------------------------------------------

    def step_compare_alternatives(self, ctx: dict[str, Any]) -> dict:
        topic = ctx["input"]["topic"]
        analyses = json.dumps(ctx["analyze_findings"]["analyses"], indent=2)

        prompt = f"""You are a senior research analyst.  Based on the
analysis below, identify 3-5 alternative approaches, solutions, or
strategies related to the research topic.

Topic: {topic}
Analysis:
{analyses}

For each alternative produce:
- name: short title
- description: 1-2 sentences
- pros: list of 2-3 strings
- cons: list of 2-3 strings
- feasibility: high / medium / low
- risk_level: low / medium / high

Respond with ONLY valid JSON (no markdown fences):
{{"alternatives": [...]}}"""

        data = self.ask_gemini_json(prompt)
        self.logger.info(
            f"Compared {len(data.get('alternatives', []))} alternatives"
        )
        return data

    # ------------------------------------------------------------------
    # Step 4: Generate Recommendation
    # ------------------------------------------------------------------

    def step_generate_recommendation(self, ctx: dict[str, Any]) -> dict:
        topic = ctx["input"]["topic"]
        alternatives = json.dumps(
            ctx["compare_alternatives"]["alternatives"], indent=2
        )

        prompt = f"""You are a senior research analyst.  Given the
alternatives below, produce a clear recommendation.

Topic: {topic}
Alternatives:
{alternatives}

Provide:
- recommended_alternative: name of the best option
- rationale: 3-5 sentences explaining why
- implementation_steps: list of 3-5 concrete next steps
- risks: list of 1-3 residual risks
- confidence: 0.0 to 1.0
- escalation_recommended: true if confidence < 0.6 or risk is high

Respond with ONLY valid JSON (no markdown fences):
{{"recommended_alternative": "...", "rationale": "...",
  "implementation_steps": [...], "risks": [...],
  "confidence": 0.0, "escalation_recommended": false}}"""

        data = self.ask_gemini_json(prompt)
        self.logger.info(
            f"Recommendation: {data.get('recommended_alternative')} "
            f"(confidence {data.get('confidence')})"
        )
        if data.get("escalation_recommended"):
            self.logger.escalation(
                "NOTIFY",
                "Low confidence or high risk — human review recommended",
            )
        return data

    # ------------------------------------------------------------------
    # Step 5: Produce Structured Report
    # ------------------------------------------------------------------

    def step_produce_report(self, ctx: dict[str, Any]) -> dict:
        topic = ctx["input"]["topic"]
        recommendation = ctx["generate_recommendation"]

        prompt = f"""You are a senior research analyst.  Write a concise
executive summary (4-6 sentences) for the following research outcome.

Topic: {topic}
Recommended approach: {recommendation.get('recommended_alternative')}
Rationale: {recommendation.get('rationale')}

Respond with ONLY valid JSON (no markdown fences):
{{"executive_summary": "..."}}"""

        data = self.ask_gemini_json(prompt)
        return {
            "executive_summary": data.get("executive_summary", ""),
            "topic": topic,
            "recommendation": recommendation.get("recommended_alternative"),
            "confidence": recommendation.get("confidence"),
            "implementation_steps": recommendation.get("implementation_steps"),
        }

    # ------------------------------------------------------------------
    # Final result assembly
    # ------------------------------------------------------------------

    def _build_final_result(self, context, step_results):
        completed = {
            sr.step_name: sr.data for sr in step_results
            if sr.status.value == "completed"
        }
        rec = completed.get("generate_recommendation", {})
        report = completed.get("produce_report", {})
        return {
            "topic": context["input"]["topic"],
            "executive_summary": report.get("executive_summary", ""),
            "recommendation": rec.get("recommended_alternative", ""),
            "rationale": rec.get("rationale", ""),
            "confidence": rec.get("confidence", 0),
            "implementation_steps": rec.get("implementation_steps", []),
            "risks": rec.get("risks", []),
            "escalation_recommended": rec.get("escalation_recommended", False),
            "aspects_investigated": len(
                completed.get("gather_context", {}).get("aspects", [])
            ),
            "alternatives_compared": len(
                completed.get("compare_alternatives", {}).get("alternatives", [])
            ),
        }
