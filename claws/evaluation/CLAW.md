# Model Evaluation Claw

## Purpose

The Model Evaluation Claw automates the full post-training evaluation cycle for classification models.  It loads predictions and ground truth, computes standard metrics using scikit-learn, detects failure patterns, and uses Gemini to produce an AI-powered error analysis and actionable improvement recommendations.

## Workflow

```
Evaluation Request
  → 1. Load Predictions
  → 2. Load Ground Truth
  → 3. Calculate Metrics
  → 4. Detect Failure Cases
  → 5. Analyze Errors
  → 6. Generate Recommendations
```

### Step Details

| # | Step | What it does | AI / Deterministic |
|---|------|--------------|-------------------|
| 1 | Load Predictions | Loads predictions from inline data or a JSON file | Deterministic |
| 2 | Load Ground Truth | Loads ground truth, validates length match | Deterministic |
| 3 | Calculate Metrics | Computes accuracy, precision, recall, F1, confusion matrix, per-class report via scikit-learn | Deterministic |
| 4 | Detect Failures | Identifies all misclassifications and ranks confusion pairs | Deterministic |
| 5 | Analyze Errors | Uses Gemini to identify error patterns, root causes, and hardest classes | Gemini |
| 6 | Generate Recommendations | Uses Gemini to produce prioritised, actionable improvement recommendations | Gemini |

## Inputs

Predictions and ground truth can be provided inline or as file paths:

```json
{
  "predictions": ["spam", "ham", "spam", ...],
  "ground_truth": ["spam", "ham", "ham", ...],
  "texts": ["optional original texts for context", ...]
}
```

Or via file paths:

```json
{
  "predictions_file": "path/to/predictions.json",
  "ground_truth_file": "path/to/ground_truth.json"
}
```

The `texts` field is optional but improves error analysis when provided.

## Outputs

- **Structured JSON** (`outputs/evaluation/result_<timestamp>.json`)
- **Markdown Report** (`outputs/evaluation/report_<timestamp>.md`)
- **Execution Log** (`outputs/evaluation/log_<timestamp>.jsonl`)

### Final Result Fields

| Field | Type | Description |
|-------|------|-------------|
| `accuracy` | float | Overall accuracy |
| `precision` | float | Weighted precision |
| `recall` | float | Weighted recall |
| `f1_score` | float | Weighted F1 |
| `support` | int | Total samples evaluated |
| `num_classes` | int | Number of unique classes |
| `failure_rate` | float | Proportion of misclassifications |
| `top_confusion_pairs` | list | Most confused label pairs with counts |
| `error_patterns` | list | AI-identified error patterns |
| `root_causes` | list | Likely root causes of errors |
| `recommendations` | list | Prioritised improvement actions |
| `target_metrics` | dict | Realistic target metrics after improvements |
| `escalation_recommended` | bool | True if model performance is critically low |

## Escalation Logic

The claw escalates for human review when:
- F1 score is below 0.5
- Accuracy is below 0.5
- Any workflow step fails

## Example

```bash
python main.py evaluation
python main.py evaluation examples/evaluation_input.json
```

## Design Philosophy

Steps 1–4 are purely deterministic (data loading, scikit-learn metrics, failure detection) so they produce reproducible, verifiable numbers.  Steps 5–6 layer AI-powered analysis on top of those numbers, providing the kind of pattern recognition and recommendation generation that would otherwise require a human ML engineer.  This separation ensures the quantitative foundation is always trustworthy while the qualitative analysis adds actionable value.
