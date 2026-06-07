# NLP Support Classification Claw

## Purpose

The Support Classification Claw owns the full support-ticket triage workflow.  It receives a raw customer issue, classifies it, retrieves relevant knowledge, drafts a response, assesses risk, and makes an autonomous escalation decision — reducing the need for a human agent to handle routine tickets.

## Workflow

```
Issue Intake
  → 1. Issue Intake
  → 2. Classification
  → 3. Knowledge Retrieval
  → 4. Suggested Response
  → 5. Risk Assessment
  → 6. Escalation Decision
```

### Step Details

| # | Step | What it does | AI / Deterministic |
|---|------|--------------|-------------------|
| 1 | Issue Intake | Parses raw text, detects language, sentiment, urgency signals | Gemini |
| 2 | Classification | Assigns category, subcategory, priority, and tags | Gemini |
| 3 | Knowledge Retrieval | Retrieves relevant knowledge-base articles with relevance scores | Gemini |
| 4 | Suggested Response | Drafts a professional customer-facing response | Gemini |
| 5 | Risk Assessment | Evaluates risk level, churn probability, SLA breach, financial and reputation impact | Gemini |
| 6 | Escalation Decision | Rule-based decision combining risk, priority, and category signals | Deterministic |

## Inputs

```json
{
  "issue_text": "string — raw customer message",
  "channel": "string — email / chat / phone / social (optional)",
  "customer_id": "string — customer identifier (optional)"
}
```

## Outputs

- **Structured JSON** (`outputs/support/result_<timestamp>.json`)
- **Markdown Report** (`outputs/support/report_<timestamp>.md`)
- **Execution Log** (`outputs/support/log_<timestamp>.jsonl`)

### Final Result Fields

| Field | Type | Description |
|-------|------|-------------|
| `category` | string | Issue category |
| `subcategory` | string | More specific classification |
| `priority` | string | critical / high / medium / low |
| `tags` | list | Relevant tags |
| `suggested_response` | string | Draft response for the customer |
| `risk_level` | string | low / medium / high / critical |
| `churn_probability` | float | 0.0–1.0 |
| `escalate` | bool | Whether to escalate |
| `escalation_level` | string | none / notify / review / immediate |
| `escalation_reasons` | list | Why escalation was triggered |
| `recommended_team` | string | Team to route the ticket to |

## Escalation Logic

Escalation is deterministic and triggered when any of these conditions hold:
- Risk level is high or critical
- Priority is critical
- Category is security
- Churn probability exceeds 0.7
- SLA breach risk is detected

Escalation level is graded: **immediate** (critical risk or priority) → **review** (high risk) → **notify** (other triggers).

## Example

```bash
python main.py support
python main.py support examples/support_input.json
```

## Design Philosophy

This claw combines AI-powered understanding (classification, knowledge retrieval, response drafting) with deterministic business rules (escalation).  The six-step pipeline ensures every ticket is processed consistently while the escalation logic enforces organisational policy without relying on human judgment for routine decisions.
