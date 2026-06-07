"""
NLP Support Classification Claw

Workflow:
  Issue Intake → Classification → Knowledge Retrieval →
  Suggested Response → Risk Assessment → Escalation Decision

Autonomously triages, classifies, and responds to customer support issues.
"""

from __future__ import annotations

import json
from typing import Any, Callable

from core.base_claw import BaseClaw


class SupportClassificationClaw(BaseClaw):
    name = "support"
    description = (
        "Autonomous support-ticket classifier that categorises issues, "
        "retrieves relevant knowledge, drafts responses, assesses risk, "
        "and decides whether escalation is required."
    )

    def define_steps(self) -> list[tuple[str, Callable]]:
        return [
            ("issue_intake", self.step_issue_intake),
            ("classification", self.step_classification),
            ("knowledge_retrieval", self.step_knowledge_retrieval),
            ("suggested_response", self.step_suggested_response),
            ("risk_assessment", self.step_risk_assessment),
            ("escalation_decision", self.step_escalation_decision),
        ]

    # ------------------------------------------------------------------
    # Step 1: Issue Intake
    # ------------------------------------------------------------------

    def step_issue_intake(self, ctx: dict[str, Any]) -> dict:
        raw_text = ctx["input"]["issue_text"]
        channel = ctx["input"].get("channel", "unknown")
        customer_id = ctx["input"].get("customer_id", "anonymous")

        prompt = f"""You are a support-ticket intake system.  Parse the
customer issue below and extract structured fields.

Issue text: \"\"\"{raw_text}\"\"\"

Extract:
- cleaned_text: the issue rephrased clearly in one or two sentences
- language: detected language code (e.g. en, hi, es)
- sentiment: positive / neutral / negative / angry
- urgency_signals: list of 0-3 phrases indicating urgency
- customer_id: "{customer_id}"
- channel: "{channel}"

Respond with ONLY valid JSON (no markdown fences)."""

        data = self.ask_gemini_json(prompt)
        self.logger.info(
            f"Intake complete — sentiment={data.get('sentiment')}, "
            f"lang={data.get('language')}"
        )
        return data

    # ------------------------------------------------------------------
    # Step 2: Classification
    # ------------------------------------------------------------------

    def step_classification(self, ctx: dict[str, Any]) -> dict:
        intake = ctx["issue_intake"]
        cleaned = intake.get("cleaned_text", ctx["input"]["issue_text"])

        prompt = f"""You are a support-ticket classifier.

Issue: \"\"\"{cleaned}\"\"\"
Sentiment: {intake.get('sentiment', 'unknown')}
Urgency signals: {json.dumps(intake.get('urgency_signals', []))}

Classify into:
- category: one of [billing, technical, account, feature_request,
  complaint, general_inquiry, security, outage]
- subcategory: more specific label
- priority: critical / high / medium / low
- priority_reason: one sentence explaining priority choice
- tags: list of 2-4 relevant tags

Respond with ONLY valid JSON (no markdown fences)."""

        data = self.ask_gemini_json(prompt)
        self.logger.info(
            f"Classified as {data.get('category')}/{data.get('subcategory')} "
            f"priority={data.get('priority')}"
        )
        return data

    # ------------------------------------------------------------------
    # Step 3: Knowledge Retrieval
    # ------------------------------------------------------------------

    def step_knowledge_retrieval(self, ctx: dict[str, Any]) -> dict:
        classification = ctx["classification"]
        cleaned = ctx["issue_intake"].get(
            "cleaned_text", ctx["input"]["issue_text"]
        )

        prompt = f"""You are a knowledge-base retrieval system for customer
support.  Given the classified issue, provide relevant knowledge articles
that an agent would need.

Issue: \"\"\"{cleaned}\"\"\"
Category: {classification.get('category')}
Subcategory: {classification.get('subcategory')}

Produce 2-4 knowledge entries:
- title: article title
- summary: 1-2 sentence summary of the resolution approach
- relevance: 0.0 to 1.0
- resolution_type: one of [self_service, agent_action, engineering, policy]

Respond with ONLY valid JSON (no markdown fences):
{{"knowledge_articles": [...]}}"""

        data = self.ask_gemini_json(prompt)
        self.logger.info(
            f"Retrieved {len(data.get('knowledge_articles', []))} knowledge articles"
        )
        return data

    # ------------------------------------------------------------------
    # Step 4: Suggested Response
    # ------------------------------------------------------------------

    def step_suggested_response(self, ctx: dict[str, Any]) -> dict:
        cleaned = ctx["issue_intake"].get(
            "cleaned_text", ctx["input"]["issue_text"]
        )
        classification = ctx["classification"]
        articles = ctx["knowledge_retrieval"].get("knowledge_articles", [])

        prompt = f"""You are a customer support response generator.

Issue: \"\"\"{cleaned}\"\"\"
Category: {classification.get('category')}
Priority: {classification.get('priority')}
Knowledge articles: {json.dumps(articles, indent=2)}

Draft a professional, empathetic customer response that:
- Acknowledges the issue
- Provides a clear resolution path
- Sets expectations for next steps

Also provide:
- response_text: the full response to send
- tone: professional / empathetic / urgent / informational
- requires_follow_up: true/false
- follow_up_action: what the agent should do next (if any)

Respond with ONLY valid JSON (no markdown fences)."""

        data = self.ask_gemini_json(prompt)
        self.logger.info(
            f"Response drafted — tone={data.get('tone')}, "
            f"follow_up={data.get('requires_follow_up')}"
        )
        return data

    # ------------------------------------------------------------------
    # Step 5: Risk Assessment
    # ------------------------------------------------------------------

    def step_risk_assessment(self, ctx: dict[str, Any]) -> dict:
        classification = ctx["classification"]
        intake = ctx["issue_intake"]

        prompt = f"""You are a risk assessment engine for customer support.

Category: {classification.get('category')}
Priority: {classification.get('priority')}
Sentiment: {intake.get('sentiment')}
Urgency signals: {json.dumps(intake.get('urgency_signals', []))}

Assess:
- risk_level: low / medium / high / critical
- risk_factors: list of 1-3 factors contributing to risk
- churn_probability: 0.0 to 1.0 (likelihood customer will leave)
- financial_impact: none / low / medium / high
- reputation_impact: none / low / medium / high
- sla_breach_risk: true / false

Respond with ONLY valid JSON (no markdown fences)."""

        data = self.ask_gemini_json(prompt)
        self.logger.info(
            f"Risk level: {data.get('risk_level')}, "
            f"churn probability: {data.get('churn_probability')}"
        )
        return data

    # ------------------------------------------------------------------
    # Step 6: Escalation Decision
    # ------------------------------------------------------------------

    def step_escalation_decision(self, ctx: dict[str, Any]) -> dict:
        risk = ctx["risk_assessment"]
        classification = ctx["classification"]

        # Rule-based escalation logic (no API call needed for deterministic rules)
        escalate = False
        reasons = []

        if risk.get("risk_level") in ("critical", "high"):
            escalate = True
            reasons.append(f"Risk level is {risk.get('risk_level')}")

        if classification.get("priority") == "critical":
            escalate = True
            reasons.append("Priority is critical")

        if classification.get("category") == "security":
            escalate = True
            reasons.append("Security-related issue always escalated")

        churn = risk.get("churn_probability", 0)
        if isinstance(churn, (int, float)) and churn > 0.7:
            escalate = True
            reasons.append(f"High churn probability ({churn})")

        if risk.get("sla_breach_risk"):
            escalate = True
            reasons.append("SLA breach risk detected")

        level = "none"
        if escalate:
            if classification.get("priority") == "critical" or risk.get(
                "risk_level"
            ) == "critical":
                level = "immediate"
            elif risk.get("risk_level") == "high":
                level = "review"
            else:
                level = "notify"

        if escalate:
            self.logger.escalation(level, "; ".join(reasons))

        decision = {
            "escalate": escalate,
            "escalation_level": level,
            "reasons": reasons,
            "recommended_team": self._route_team(classification.get("category", "")),
        }
        self.logger.info(
            f"Escalation decision: escalate={escalate}, level={level}"
        )
        return decision

    @staticmethod
    def _route_team(category: str) -> str:
        routing = {
            "billing": "billing_team",
            "technical": "engineering_support",
            "account": "account_management",
            "feature_request": "product_team",
            "complaint": "customer_success",
            "general_inquiry": "tier1_support",
            "security": "security_team",
            "outage": "incident_response",
        }
        return routing.get(category, "tier1_support")

    # ------------------------------------------------------------------
    # Final result assembly
    # ------------------------------------------------------------------

    def _build_final_result(self, context, step_results):
        completed = {
            sr.step_name: sr.data for sr in step_results
            if sr.status.value == "completed"
        }
        classification = completed.get("classification", {})
        risk = completed.get("risk_assessment", {})
        escalation = completed.get("escalation_decision", {})
        response = completed.get("suggested_response", {})

        return {
            "category": classification.get("category"),
            "subcategory": classification.get("subcategory"),
            "priority": classification.get("priority"),
            "tags": classification.get("tags", []),
            "suggested_response": response.get("response_text", ""),
            "risk_level": risk.get("risk_level"),
            "churn_probability": risk.get("churn_probability"),
            "escalate": escalation.get("escalate", False),
            "escalation_level": escalation.get("escalation_level", "none"),
            "escalation_reasons": escalation.get("reasons", []),
            "recommended_team": escalation.get("recommended_team"),
            "escalation_recommended": escalation.get("escalate", False),
        }
