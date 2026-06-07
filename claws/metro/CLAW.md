# Metro / Public Service Support Claw

## Purpose

The Metro Support Claw autonomously processes public-service complaints (metro systems, municipal services, utilities).  It handles the full lifecycle from complaint intake through intent detection, department routing, severity assessment, and action planning — escalating to human authorities only when safety or severity thresholds are crossed.

## Workflow

```
Complaint Intake
  → 1. Complaint Intake
  → 2. Intent Detection
  → 3. Context Retrieval
  → 4. Department Routing
  → 5. Severity Assessment
  → 6. Action Recommendation
  → 7. Escalation
```

### Step Details

| # | Step | What it does | AI / Deterministic |
|---|------|--------------|-------------------|
| 1 | Complaint Intake | Parses complaint text, extracts type, affected service, recurrence | Gemini |
| 2 | Intent Detection | Identifies citizen intent and emotional state | Gemini |
| 3 | Context Retrieval | Retrieves relevant policies, resolution times, known outages | Gemini |
| 4 | Department Routing | Routes to the correct department using a deterministic routing table with safety and emergency overrides | Deterministic |
| 5 | Severity Assessment | Scores severity, evaluates public-safety risk, media risk, service impact | Gemini |
| 6 | Action Recommendation | Produces immediate + follow-up actions and a citizen response | Gemini |
| 7 | Escalation | Rule-based escalation decision based on severity, safety, and recurrence | Deterministic |

## Inputs

```json
{
  "complaint_text": "string — raw citizen complaint",
  "location": "string — where the issue occurred (optional)",
  "service_type": "string — metro / bus / water / electricity (optional)",
  "timestamp": "string — ISO timestamp of the complaint (optional)"
}
```

## Outputs

- **Structured JSON** (`outputs/metro/result_<timestamp>.json`)
- **Markdown Report** (`outputs/metro/report_<timestamp>.md`)
- **Execution Log** (`outputs/metro/log_<timestamp>.jsonl`)

### Final Result Fields

| Field | Type | Description |
|-------|------|-------------|
| `department` | string | Primary department to handle the complaint |
| `severity` | string | low / medium / high / critical |
| `severity_score` | int | 1–10 |
| `action_plan.immediate` | list | Actions to take now |
| `action_plan.follow_up` | list | Actions for later |
| `citizen_response` | string | Professional response to the citizen |
| `estimated_resolution` | string | Expected resolution time |
| `escalate` | bool | Whether to escalate |
| `escalation_level` | string | none / notify / review / immediate |
| `escalation_reasons` | list | Why escalation was triggered |

## Department Routing Table

| Complaint Type | Department |
|---------------|------------|
| service_delay | operations |
| safety_concern | safety_security |
| cleanliness | cleanliness_sanitation |
| overcrowding | operations |
| fare_issue | fare_ticketing |
| staff_behaviour | customer_service |
| accessibility | accessibility |
| infrastructure_damage | infrastructure |
| noise | maintenance |

Safety-related intents override to `safety_security`.  Distressed or fearful citizens trigger a secondary route to `emergency`.

## Escalation Logic

Escalation is deterministic:
- Severity is high or critical
- Public safety risk is identified → **immediate**
- Media risk is medium or high
- Repeat complaint with severity ≥ medium
- Severity score ≥ 8/10

## Example

```bash
python main.py metro
python main.py metro examples/metro_input.json
```

## Design Philosophy

This claw mirrors how a well-run public-service complaint desk operates: intake, understand intent, check context, route to the right department, assess severity, plan actions, and escalate when needed.  The deterministic routing and escalation layers ensure policy compliance, while AI handles the nuanced understanding of citizen language and context.
