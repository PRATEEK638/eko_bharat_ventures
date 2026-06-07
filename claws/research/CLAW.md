# AI Research Claw

## Purpose

The Research Claw owns the end-to-end lifecycle of a research request.  Given a topic, scope, and optional constraints it autonomously gathers context, analyses findings, compares alternatives, generates a recommendation, and produces a structured report — with no human intervention between steps.

## Workflow

```
Research Request
  → 1. Gather Context
  → 2. Analyze Findings
  → 3. Compare Alternatives
  → 4. Generate Recommendation
  → 5. Produce Structured Report
```

### Step Details

| # | Step | What it does | AI / Deterministic |
|---|------|--------------|-------------------|
| 1 | Gather Context | Breaks the topic into 4-6 investigable aspects with importance ratings and key questions | Gemini |
| 2 | Analyze Findings | Produces detailed findings for each aspect with evidence strength and confidence scores | Gemini |
| 3 | Compare Alternatives | Identifies 3-5 alternative approaches with pros, cons, feasibility, and risk | Gemini |
| 4 | Generate Recommendation | Selects the best alternative with rationale, implementation steps, and residual risks | Gemini |
| 5 | Produce Report | Writes an executive summary and assembles the final structured output | Gemini |

## Inputs

```json
{
  "topic": "string — the research question or topic",
  "scope": "string — optional scope constraint (default: general)",
  "constraints": "string — optional constraints (default: none)"
}
```

## Outputs

- **Structured JSON** (`outputs/research/result_<timestamp>.json`) — full workflow output including every step's data, timing, and the final result envelope.
- **Markdown Report** (`outputs/research/report_<timestamp>.md`) — human-readable execution report.
- **Execution Log** (`outputs/research/log_<timestamp>.jsonl`) — structured JSONL log of every event during the run.

### Final Result Fields

| Field | Type | Description |
|-------|------|-------------|
| `topic` | string | The research topic |
| `executive_summary` | string | 4-6 sentence summary |
| `recommendation` | string | Name of the recommended alternative |
| `rationale` | string | Why it was chosen |
| `confidence` | float | 0.0–1.0 confidence score |
| `implementation_steps` | list | Concrete next steps |
| `risks` | list | Residual risks |
| `escalation_recommended` | bool | True if human review is needed |
| `aspects_investigated` | int | Number of aspects examined |
| `alternatives_compared` | int | Number of alternatives evaluated |

## Escalation Logic

The claw escalates to human review when:
- Recommendation confidence is below 0.6
- Risk level of the recommended alternative is high
- Any workflow step fails

## Example

```bash
python main.py research
python main.py research examples/research_input.json
```

## Design Philosophy

This claw demonstrates **bounded workflow ownership**: it takes a research request and produces a complete deliverable.  Every intermediate artefact (aspects, findings, alternatives) feeds the next step through shared context.  The human only provides the initial request and reviews the final output.
