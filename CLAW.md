# CLAW.md — Eko Claws: Autonomous Workflow Agents

## Project Summary

Eko Claws is a production-quality Python repository implementing four autonomous workflow-owning agents ("Claws") inspired by the OpenClaw/NemoClaw philosophy. Each Claw takes a structured JSON input, executes a multi-step pipeline autonomously, and produces structured outputs, Markdown reports, and execution logs — with no human intervention between steps.

**Technical Stack:** Python 3.11 · OpenRouter API (NVIDIA Nemotron, free tier) · scikit-learn · Standalone repository

**All four Claws executed successfully on June 7, 2026.**

---

## Execution Summary

| Claw | Status | Duration | Steps | Escalation | Key Result |
|------|--------|----------|-------|------------|------------|
| Research | ✅ completed | 329.91s | 5/5 | none | Confidence: 0.85 |
| Support | ✅ completed | 157.52s | 6/6 | immediate | Churn: 0.88, Priority: critical |
| Metro | ✅ completed | 70.48s | 7/7 | immediate | Severity: 8/10, Safety risk |
| Evaluation | ✅ completed | 54.97s | 6/6 | none | F1: 0.8748, Accuracy: 87.5% |

---

## Architecture

### Core Engine — BaseClaw

Every Claw inherits from `BaseClaw`, which provides:

- **Step Registration** — ordered list of `(step_name, handler)` tuples
- **Sequential Execution** — steps run in order; each reads shared context from prior steps
- **Shared Context** — dictionary growing as steps complete: `context["step_name"] = output`
- **Exception Handling** — failures caught, logged, escalated; partial results persisted
- **AI Helpers** — `ask_gemini(prompt)` routes to configured provider with retry
- **Persistence** — JSON result + Markdown report + JSONL log saved per execution

### Execution Flow

```
USER INPUT (JSON)
     │
     ▼
STEP REGISTRATION — Claw defines ordered steps
     │
     ▼
┌─────────────────────────────────────────────┐
│         SEQUENTIAL EXECUTION LOOP           │
│                                             │
│  for each (step_name, handler) in steps:    │
│    1. Log step_start                        │
│    2. result = handler(context)             │
│    3. context[step_name] = result           │
│    4. Log step_end with duration            │
│    5. On exception → log → escalate → halt  │
└─────────────────────────────────────────────┘
     │
     ▼
FINAL ASSEMBLY → PERSISTENCE
  ├── result_<timestamp>.json   (machine-readable)
  ├── report_<timestamp>.md     (human-readable)
  └── log_<timestamp>.jsonl     (audit trail)
```

### Color Legend

| Color | Tag | Meaning |
|-------|-----|---------|
| 🔵 Blue | AI | Step uses AI model (OpenRouter/Gemini/Groq) |
| 🟢 Green | RULES | Step uses deterministic business rules |
| 🟣 Purple | SKLEARN | Step uses scikit-learn library |
| ⚪ Gray | DET | Step uses pure computation (no AI) |

---

## Claw 1: AI Research

**Purpose:** Research topic → structured recommendation report

### Pipeline

```
 ┌───┬──────────────────────────────┬──────┬──────────────────────────────────┐
 │ # │ Step                         │ Type │ Output                           │
 ├───┼──────────────────────────────┼──────┼──────────────────────────────────┤
 │ 1 │ Gather Context               │ 🔵AI │ 6 research aspects              │
 │   │              ▼               │      │                                  │
 │ 2 │ Analyze Findings             │ 🔵AI │ Findings with confidence scores  │
 │   │              ▼               │      │                                  │
 │ 3 │ Compare Alternatives         │ 🔵AI │ 5 options with pros/cons         │
 │   │              ▼               │      │                                  │
 │ 4 │ Generate Recommendation      │ 🔵AI │ Best option + rationale          │
 │   │              ▼               │      │                                  │
 │ 5 │ Produce Report               │ 🔵AI │ Executive summary                │
 └───┴──────────────────────────────┴──────┴──────────────────────────────────┘
```

### Step Details

**Step 1 — Gather Context [AI]:** Breaks topic into 4-6 aspects with importance ratings and key questions. *Why:* too broad for one-shot analysis.

**Step 2 — Analyze Findings [AI]:** Produces findings per aspect with evidence strength and confidence (0.0-1.0). *Why:* raw aspects need investigation.

**Step 3 — Compare Alternatives [AI]:** Identifies 3-5 approaches with pros, cons, feasibility, risk. *Why:* compare options, not one path.

**Step 4 — Generate Recommendation [AI]:** Selects best option. Escalates if confidence < 0.6 or risk = high. *Why:* research needs a decision.

**Step 5 — Produce Report [AI]:** Writes executive summary and assembles output. *Why:* executives need summaries.

### Actual Execution Results

- **Recommendation:** Hybrid Rule-ML Edge Pipeline
- **Confidence:** 0.85
- **Aspects Investigated:** 6
- **Alternatives Compared:** 5
- **Duration:** 329.91 seconds
- **Escalation:** none
- **Summary:** On-device quantized model (3-8 MB) + rule engine for sub-20ms fraud detection on 5-year-old Android phones without internet dependency.

---

## Claw 2: NLP Support Classification

**Purpose:** Customer issue → classification → response → risk → escalation

### Pipeline

```
 ┌───┬──────────────────────────────┬────────┬──────────────────────────────────┐
 │ # │ Step                         │ Type   │ Output                           │
 ├───┼──────────────────────────────┼────────┼──────────────────────────────────┤
 │ 1 │ Issue Intake                 │ 🔵AI   │ Cleaned text, sentiment, urgency │
 │   │              ▼               │        │                                  │
 │ 2 │ Classification               │ 🔵AI   │ Category, priority, tags         │
 │   │              ▼               │        │                                  │
 │ 3 │ Knowledge Retrieval          │ 🔵AI   │ 4 relevant articles              │
 │   │              ▼               │        │                                  │
 │ 4 │ Suggested Response           │ 🔵AI   │ Draft reply, tone, follow-up     │
 │   │              ▼               │        │                                  │
 │ 5 │ Risk Assessment              │ 🔵AI   │ Risk level, churn, SLA breach    │
 │   │              ▼               │        │                                  │
 │ 6 │ Escalation Decision          │ 🟢RULES│ Escalate bool, level, team       │
 └───┴──────────────────────────────┴────────┴──────────────────────────────────┘
```

### Step Details

**Steps 1-5 [AI]:** Parse text → classify (billing/refund_delay/critical) → retrieve knowledge → draft response → assess risk (critical, churn 0.88).

**Step 6 — Escalation Decision [RULES]:** Deterministic rules — not AI. *Why:* policy must be predictable and auditable. Triggers: risk=critical, priority=critical, churn>0.7, SLA breach.

### Routing & Escalation

| Category | Team | | Trigger | Level |
|----------|------|-|---------|-------|
| billing | billing_team | | Risk/Priority = critical | IMMEDIATE |
| technical | engineering_support | | Risk = high | REVIEW |
| security | security_team | | Category = security | Always |
| outage | incident_response | | Churn > 0.7 | NOTIFY |

### Actual Execution Results

- **Category:** billing / refund_delay
- **Priority:** critical
- **Sentiment:** angry
- **Risk:** critical | Churn: 0.88 | SLA breach: true
- **Escalation:** IMMEDIATE — 4 triggers fired
- **Team:** billing_team
- **Duration:** 157.52 seconds

---

## Claw 3: Metro / Public Service Support

**Purpose:** Citizen complaint → routing → severity → action plan → escalation

### Pipeline

```
 ┌───┬──────────────────────────────┬────────┬──────────────────────────────────┐
 │ # │ Step                         │ Type   │ Output                           │
 ├───┼──────────────────────────────┼────────┼──────────────────────────────────┤
 │ 1 │ Complaint Intake             │ 🔵AI   │ Type, service, repeat flag       │
 │   │              ▼               │        │                                  │
 │ 2 │ Intent Detection             │ 🔵AI   │ Intent, emotional state          │
 │   │              ▼               │        │                                  │
 │ 3 │ Context Retrieval            │ 🔵AI   │ Policies, outages, regulations   │
 │   │              ▼               │        │                                  │
 │ 4 │ Department Routing           │ 🟢RULES│ Department + safety override     │
 │   │              ▼               │        │                                  │
 │ 5 │ Severity Assessment          │ 🔵AI   │ Score (1-10), safety/media risk  │
 │   │              ▼               │        │                                  │
 │ 6 │ Action Recommendation        │ 🔵AI   │ Immediate + follow-up actions    │
 │   │              ▼               │        │                                  │
 │ 7 │ Escalation                   │ 🟢RULES│ Escalate bool, level, authorities│
 └───┴──────────────────────────────┴────────┴──────────────────────────────────┘
```

### Department Routing Table (Deterministic)

| Complaint Type | Department | Override |
|---------------|------------|---------|
| service_delay | operations | |
| safety_concern | safety_security | |
| cleanliness | cleanliness_sanitation | |
| fare_issue | fare_ticketing | |
| accessibility | accessibility | |
| infrastructure_damage | infrastructure | |
| *Safety intent (any type)* | safety_security | OVERRIDE |
| *Distressed/fearful citizen* | +emergency | SECONDARY |

### Actual Execution Results

- **Department:** safety_security
- **Severity:** high (8/10)
- **Public Safety Risk:** true
- **Media Risk:** high
- **Repeat Complaint:** true (18 similar recent issues)
- **Escalation:** IMMEDIATE — 5 triggers: severity high, safety risk, media risk, repeat complaint, score 8/10
- **Immediate Actions:** Dispatch safety team within 2hrs, temp measures, notify management
- **Duration:** 70.48 seconds

---

## Claw 4: Model Evaluation

**Purpose:** Predictions + ground truth → metrics → failure analysis → recommendations

### Pipeline

```
 ┌───┬──────────────────────────────┬────────┬──────────────────────────────────┐
 │ # │ Step                         │ Type   │ Output                           │
 ├───┼──────────────────────────────┼────────┼──────────────────────────────────┤
 │ 1 │ Load Predictions             │ ⚪DET  │ 40 predictions, distribution     │
 │   │              ▼               │        │                                  │
 │ 2 │ Load Ground Truth            │ ⚪DET  │ 40 labels, length validated      │
 │   │              ▼               │        │                                  │
 │ 3 │ Calculate Metrics            │ 🟣SKLN │ Accuracy, Precision, Recall, F1  │
 │   │              ▼               │        │                                  │
 │ 4 │ Detect Failures              │ ⚪DET  │ 5 failures, confusion pairs      │
 │   │              ▼               │        │                                  │
 │ 5 │ Analyze Errors               │ 🔵AI   │ 4 patterns, 3 root causes        │
 │   │              ▼               │        │                                  │
 │ 6 │ Generate Recommendations     │ 🔵AI   │ 5 prioritized improvements       │
 └───┴──────────────────────────────┴────────┴──────────────────────────────────┘
```

**Design Note:** Steps 1-4 = deterministic (sklearn). Steps 5-6 = AI. Quantitative metrics are always reproducible; qualitative analysis adds actionable insights.

### Actual Execution Results

| Metric | Value |
|--------|-------|
| Accuracy | 0.8750 (87.5%) |
| Precision | 0.8756 |
| Recall | 0.8750 |
| F1 Score | 0.8748 |
| Failures | 5/40 (12.5%) |
| Top Confusion | spam→ham: 3, ham→spam: 2 |
| Target F1 | 0.91 |
| Duration | 54.97 seconds |

**Top Recommendations:** Clean noisy labels (high), establish annotation guidelines (high), incorporate contextual embeddings (high), active learning (medium), noise-robust training (medium).

**Key AI Insight:** The model actually outperforms its noisy ground truth — several "errors" are cases where the model correctly classified messages that were mislabeled in the test set.

---

## Cross-Cutting Concerns

### AI vs Deterministic Split

| What | Handled By | Why |
|------|-----------|-----|
| Text parsing, classification, sentiment | AI | Language too variable for rules |
| Department routing | Deterministic rules | Policy must be consistent |
| Escalation decisions | Deterministic rules | Must be predictable, auditable |
| Metric calculation | scikit-learn | Must be deterministic |

### Exception Handling

Every step wrapped in try/except. On failure: error logged → step FAILED → escalation REVIEW → workflow halts → partial results persisted.

### Escalation System

| Level | Meaning |
|-------|---------|
| NONE | Normal operation |
| NOTIFY | Flag for awareness |
| REVIEW | Human review needed |
| IMMEDIATE | Requires instant attention |

---

## Design Decisions

**Why OpenRouter instead of Gemini?** Google is issuing AQ. prefix tokens (June 2026) that don't work. OpenRouter provides free NVIDIA Nemotron models. Code retains full Gemini support — one .env change.

**Why shared BaseClaw?** Eliminates duplication of logging, persistence, exception handling across all four Claws.

**Why separate AI and deterministic steps?** AI for escalation = unpredictable. Rules for classification = fails on language. The split plays to each tool's strength.

---

## Running the Project

```bash
pip install -r requirements.txt
cp .env.example .env
# Paste OpenRouter API key (sk-or-v1-...)
python main.py research
python main.py support
python main.py metro
python main.py evaluation
```
