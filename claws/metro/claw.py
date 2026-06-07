"""
Metro / Public Service Support Claw

Workflow:
  Complaint Intake → Intent Detection → Context Retrieval →
  Department Routing → Severity Assessment →
  Action Recommendation → Escalation

Autonomously processes public-service complaints (metro, municipal
services, utilities) from intake to action plan and escalation decision.
"""

from __future__ import annotations

import json
from typing import Any, Callable

from core.base_claw import BaseClaw


class MetroSupportClaw(BaseClaw):
    name = "metro"
    description = (
        "Autonomous public-service complaint handler that detects intent, "
        "routes to the correct department, assesses severity, recommends "
        "actions, and escalates when necessary."
    )

    # Known departments for deterministic routing validation
    DEPARTMENTS = [
        "operations",
        "maintenance",
        "safety_security",
        "customer_service",
        "fare_ticketing",
        "accessibility",
        "cleanliness_sanitation",
        "infrastructure",
        "administration",
        "emergency",
    ]

    def define_steps(self) -> list[tuple[str, Callable]]:
        return [
            ("complaint_intake", self.step_complaint_intake),
            ("intent_detection", self.step_intent_detection),
            ("context_retrieval", self.step_context_retrieval),
            ("department_routing", self.step_department_routing),
            ("severity_assessment", self.step_severity_assessment),
            ("action_recommendation", self.step_action_recommendation),
            ("escalation", self.step_escalation),
        ]

    # ------------------------------------------------------------------
    # Step 1: Complaint Intake
    # ------------------------------------------------------------------

    def step_complaint_intake(self, ctx: dict[str, Any]) -> dict:
        raw = ctx["input"]["complaint_text"]
        location = ctx["input"].get("location", "unknown")
        service = ctx["input"].get("service_type", "metro")
        timestamp = ctx["input"].get("timestamp", "not provided")

        prompt = f"""You are a public-service complaint intake system.
Parse the complaint and extract structured fields.

Complaint: \"\"\"{raw}\"\"\"
Location: {location}
Service: {service}
Timestamp: {timestamp}

Extract:
- cleaned_complaint: the complaint rephrased clearly
- language: detected language code
- complaint_type: one of [service_delay, safety_concern, cleanliness,
  overcrowding, fare_issue, staff_behaviour, accessibility,
  infrastructure_damage, noise, other]
- affected_service: specific service/line/route mentioned
- time_of_incident: extracted from text or "unknown"
- repeat_complaint: true if text suggests this is recurring, else false

Respond with ONLY valid JSON (no markdown fences)."""

        data = self.ask_gemini_json(prompt)
        self.logger.info(
            f"Intake: type={data.get('complaint_type')}, "
            f"service={data.get('affected_service')}"
        )
        return data

    # ------------------------------------------------------------------
    # Step 2: Intent Detection
    # ------------------------------------------------------------------

    def step_intent_detection(self, ctx: dict[str, Any]) -> dict:
        intake = ctx["complaint_intake"]
        cleaned = intake.get("cleaned_complaint", ctx["input"]["complaint_text"])

        prompt = f"""You are an intent detection engine for public-service
complaints.

Complaint: \"\"\"{cleaned}\"\"\"
Type: {intake.get('complaint_type')}

Determine the citizen's intent:
- primary_intent: one of [report_problem, request_refund,
  request_information, file_safety_report, demand_action,
  provide_feedback, request_accessibility_support]
- secondary_intent: optional second intent or null
- emotional_state: calm / frustrated / angry / distressed / fearful
- expects_response: true / false
- expects_action: true / false

Respond with ONLY valid JSON (no markdown fences)."""

        data = self.ask_gemini_json(prompt)
        self.logger.info(
            f"Intent: {data.get('primary_intent')}, "
            f"emotional_state={data.get('emotional_state')}"
        )
        return data

    # ------------------------------------------------------------------
    # Step 3: Context Retrieval
    # ------------------------------------------------------------------

    def step_context_retrieval(self, ctx: dict[str, Any]) -> dict:
        intake = ctx["complaint_intake"]
        intent = ctx["intent_detection"]

        prompt = f"""You are a context-retrieval system for a metro/public
service authority.  Given the complaint details, provide relevant
operational context that would help resolve it.

Complaint type: {intake.get('complaint_type')}
Affected service: {intake.get('affected_service')}
Intent: {intent.get('primary_intent')}
Repeat complaint: {intake.get('repeat_complaint')}

Provide:
- relevant_policies: list of 1-3 applicable policy names
- standard_resolution_time: e.g. "24 hours", "7 business days"
- similar_recent_issues: estimated count of similar complaints (integer)
- known_outages: list of 0-2 relevant current outages or issues
- regulatory_requirements: list of 0-2 applicable regulations

Respond with ONLY valid JSON (no markdown fences)."""

        data = self.ask_gemini_json(prompt)
        self.logger.info(
            f"Context retrieved — {len(data.get('relevant_policies', []))} policies, "
            f"resolution time: {data.get('standard_resolution_time')}"
        )
        return data

    # ------------------------------------------------------------------
    # Step 4: Department Routing
    # ------------------------------------------------------------------

    def step_department_routing(self, ctx: dict[str, Any]) -> dict:
        intake = ctx["complaint_intake"]
        intent = ctx["intent_detection"]

        # Deterministic routing table
        type_to_dept = {
            "service_delay": "operations",
            "safety_concern": "safety_security",
            "cleanliness": "cleanliness_sanitation",
            "overcrowding": "operations",
            "fare_issue": "fare_ticketing",
            "staff_behaviour": "customer_service",
            "accessibility": "accessibility",
            "infrastructure_damage": "infrastructure",
            "noise": "maintenance",
            "other": "customer_service",
        }

        complaint_type = intake.get("complaint_type", "other")
        primary_dept = type_to_dept.get(complaint_type, "customer_service")

        # Safety overrides
        if intent.get("primary_intent") == "file_safety_report":
            primary_dept = "safety_security"

        # Emergency override
        emotional = intent.get("emotional_state", "calm")
        if emotional in ("distressed", "fearful"):
            secondary_dept = "emergency"
        else:
            secondary_dept = None

        result = {
            "primary_department": primary_dept,
            "secondary_department": secondary_dept,
            "routing_reason": (
                f"Complaint type '{complaint_type}' routed to {primary_dept}"
            ),
            "requires_multi_department": secondary_dept is not None,
        }
        self.logger.info(f"Routed to {primary_dept}")
        return result

    # ------------------------------------------------------------------
    # Step 5: Severity Assessment
    # ------------------------------------------------------------------

    def step_severity_assessment(self, ctx: dict[str, Any]) -> dict:
        intake = ctx["complaint_intake"]
        intent = ctx["intent_detection"]
        context = ctx["context_retrieval"]

        prompt = f"""You are a severity assessment engine for public-service
complaints.

Complaint type: {intake.get('complaint_type')}
Emotional state: {intent.get('emotional_state')}
Repeat complaint: {intake.get('repeat_complaint')}
Similar recent issues: {context.get('similar_recent_issues', 0)}
Primary intent: {intent.get('primary_intent')}

Assess severity:
- severity: low / medium / high / critical
- severity_score: 1-10
- public_safety_risk: true / false
- service_impact: isolated / limited / widespread
- media_risk: low / medium / high
- severity_factors: list of 1-3 factors

Respond with ONLY valid JSON (no markdown fences)."""

        data = self.ask_gemini_json(prompt)
        self.logger.info(
            f"Severity: {data.get('severity')} (score {data.get('severity_score')})"
        )
        return data

    # ------------------------------------------------------------------
    # Step 6: Action Recommendation
    # ------------------------------------------------------------------

    def step_action_recommendation(self, ctx: dict[str, Any]) -> dict:
        intake = ctx["complaint_intake"]
        severity = ctx["severity_assessment"]
        routing = ctx["department_routing"]
        context = ctx["context_retrieval"]

        prompt = f"""You are an action-planning engine for a metro/public
service authority.

Complaint type: {intake.get('complaint_type')}
Department: {routing.get('primary_department')}
Severity: {severity.get('severity')}
Standard resolution time: {context.get('standard_resolution_time')}

Produce an action plan:
- immediate_actions: list of 1-3 actions to take now
- follow_up_actions: list of 1-3 actions for later
- citizen_response: a professional response message to the citizen
- estimated_resolution: time estimate for resolution
- requires_field_inspection: true / false
- compensation_applicable: true / false

Respond with ONLY valid JSON (no markdown fences)."""

        data = self.ask_gemini_json(prompt)
        self.logger.info(
            f"Action plan: {len(data.get('immediate_actions', []))} immediate, "
            f"{len(data.get('follow_up_actions', []))} follow-up"
        )
        return data

    # ------------------------------------------------------------------
    # Step 7: Escalation
    # ------------------------------------------------------------------

    def step_escalation(self, ctx: dict[str, Any]) -> dict:
        severity = ctx["severity_assessment"]
        intent = ctx["intent_detection"]
        intake = ctx["complaint_intake"]

        escalate = False
        reasons = []

        if severity.get("severity") in ("critical", "high"):
            escalate = True
            reasons.append(f"Severity is {severity.get('severity')}")

        if severity.get("public_safety_risk"):
            escalate = True
            reasons.append("Public safety risk identified")

        if severity.get("media_risk") in ("medium", "high"):
            escalate = True
            reasons.append(f"Media risk is {severity.get('media_risk')}")

        if intake.get("repeat_complaint"):
            reasons.append("Repeat complaint — systemic issue possible")
            if severity.get("severity") in ("medium", "high", "critical"):
                escalate = True

        score = severity.get("severity_score", 0)
        if isinstance(score, (int, float)) and score >= 8:
            escalate = True
            reasons.append(f"Severity score {score}/10")

        level = "none"
        if escalate:
            if severity.get("public_safety_risk") or severity.get("severity") == "critical":
                level = "immediate"
            elif severity.get("severity") == "high":
                level = "review"
            else:
                level = "notify"
            self.logger.escalation(level, "; ".join(reasons))

        return {
            "escalate": escalate,
            "escalation_level": level,
            "reasons": reasons,
            "notify_authorities": severity.get("public_safety_risk", False),
        }

    # ------------------------------------------------------------------
    # Final result assembly
    # ------------------------------------------------------------------

    def _build_final_result(self, context, step_results):
        completed = {
            sr.step_name: sr.data for sr in step_results
            if sr.status.value == "completed"
        }
        routing = completed.get("department_routing", {})
        severity = completed.get("severity_assessment", {})
        action = completed.get("action_recommendation", {})
        esc = completed.get("escalation", {})

        return {
            "department": routing.get("primary_department"),
            "severity": severity.get("severity"),
            "severity_score": severity.get("severity_score"),
            "action_plan": {
                "immediate": action.get("immediate_actions", []),
                "follow_up": action.get("follow_up_actions", []),
            },
            "citizen_response": action.get("citizen_response", ""),
            "estimated_resolution": action.get("estimated_resolution"),
            "escalate": esc.get("escalate", False),
            "escalation_level": esc.get("escalation_level", "none"),
            "escalation_reasons": esc.get("reasons", []),
            "escalation_recommended": esc.get("escalate", False),
        }
