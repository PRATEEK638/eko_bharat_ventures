# Eko Claws — Autonomous Workflow Agents

A production-quality Python repository implementing four autonomous workflow-owning agents ("Claws") inspired by the OpenClaw / NemoClaw philosophy.  Each Claw owns a complete workflow from input to final output with minimal human intervention.

## What are Claws?

A Claw is **not** a chatbot.  It is an autonomous workflow agent that:

- **Owns a bounded workflow** end-to-end
- **Executes steps sequentially** with shared context
- **Uses tools** (Gemini API, scikit-learn) to perform work
- **Produces structured outputs** (JSON, Markdown reports, JSONL logs)
- **Handles exceptions** gracefully with logging
- **Escalates** when risk thresholds are crossed
- **Persists** every execution result to disk

## Implemented Claws

| Claw | Steps | Description |
|------|-------|-------------|
| **Research** | 5 | Topic → context → analysis → alternatives → recommendation → report |
| **Support** | 6 | Issue → classification → knowledge → response → risk → escalation |
| **Metro** | 7 | Complaint → intent → context → routing → severity → action → escalation |
| **Evaluation** | 6 | Predictions → ground truth → metrics → failures → error analysis → recommendations |

Each Claw has its own `CLAW.md` with detailed documentation: see `claws/<name>/CLAW.md`.

## Quick Start

### 1. Prerequisites

- Python 3.11+ (tested with 3.11.9)
- A free OpenRouter API key from [openrouter.ai](https://openrouter.ai) (no credit card needed)

> **Note:** The project also supports Gemini and Groq as alternative providers — see `.env.example`.

### 2. Setup

```bash
git clone <repo_url>
cd eko-claws

pip install -r requirements.txt

cp .env.example .env
# Edit .env and paste your OPENROUTER_API_KEY (starts with sk-or-v1-)
```

### 3. Run a Claw

```bash
# Run with the bundled example input
python main.py research
python main.py support
python main.py metro
python main.py evaluation

# Run with a custom input file
python main.py research my_input.json

# List available claws
python main.py --list
```

### 4. View Outputs

Every execution produces three files in `outputs/<claw_name>/`:

| File | Format | Content |
|------|--------|---------|
| `result_<ts>.json` | JSON | Complete structured output with all step data |
| `report_<ts>.md` | Markdown | Human-readable execution report |
| `log_<ts>.jsonl` | JSONL | Structured event log for every step |

## Repository Structure

```
eko-claws/
├── main.py                 # CLI entry point
├── config.py               # Environment + Gemini setup
├── requirements.txt        # Python dependencies
├── .env.example            # Template for API key
├── core/
│   ├── base_claw.py        # Workflow execution engine
│   ├── logger.py           # Structured logging
│   └── types.py            # Shared types and enums
├── claws/
│   ├── research/
│   │   ├── claw.py         # AI Research Claw
│   │   └── CLAW.md         # Documentation
│   ├── support/
│   │   ├── claw.py         # NLP Support Classification Claw
│   │   └── CLAW.md
│   ├── metro/
│   │   ├── claw.py         # Metro / Public Service Support Claw
│   │   └── CLAW.md
│   └── evaluation/
│       ├── claw.py         # Model Evaluation Claw
│       └── CLAW.md
├── examples/               # Example input files
│   ├── research_input.json
│   ├── support_input.json
│   ├── metro_input.json
│   └── evaluation_input.json
└── outputs/                # Generated outputs (gitignored contents)
```

## Architecture

### BaseClaw Engine

All Claws inherit from `BaseClaw`, which provides:

- **Step registration** — each Claw defines an ordered list of `(name, handler)` tuples
- **Sequential execution** — steps run in order, each receiving the accumulated context from all prior steps
- **Exception handling** — failures are caught, logged, and trigger escalation; the workflow halts gracefully
- **Gemini helpers** — `ask_gemini(prompt)` and `ask_gemini_json(prompt)` with automatic retry
- **Persistence** — structured JSON output, Markdown report, and JSONL log saved after every run

### Escalation

Escalation is graded:

| Level | When |
|-------|------|
| `none` | Normal operation |
| `notify` | Elevated risk — flag for awareness |
| `review` | Human review recommended before action |
| `immediate` | Critical — requires immediate human attention |

Each Claw defines its own escalation rules (see individual CLAW.md files).

### Tool Usage

| Tool | Used by | Purpose |
|------|---------|---------|
| Gemini API / Groq API | All Claws | NLP understanding, analysis, generation |
| scikit-learn | Evaluation Claw | Deterministic metric calculation |
| Deterministic rules | Support, Metro | Routing tables, escalation thresholds |

## Design Philosophy

These Claws are built on the OpenClaw / NemoClaw philosophy:

1. **Bounded workflow ownership** — each Claw owns one complete workflow, not a fragment
2. **Autonomous execution** — the human provides input and reviews output; the Claw does everything in between
3. **Tool utilisation** — AI is a tool within the workflow, not the workflow itself
4. **Structured reporting** — every execution produces machine-readable JSON and human-readable reports
5. **Escalation of risk** — the Claw knows what it doesn't know and escalates accordingly
6. **Reproducibility** — deterministic steps produce identical results; AI steps are logged for audit

No OpenClaw or NemoClaw runtime is required.  The repository runs as a standalone Python project.
