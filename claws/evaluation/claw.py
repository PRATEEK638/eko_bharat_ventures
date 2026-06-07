"""
Model Evaluation Claw

Workflow:
  Load Predictions → Load Ground Truth → Calculate Metrics →
  Detect Failure Cases → Analyze Errors → Generate Recommendations

Combines deterministic metric calculation (sklearn) with AI-powered
error analysis and recommendation generation (Gemini).
"""

from __future__ import annotations

import json
from collections import Counter
from typing import Any, Callable

from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
)

from core.base_claw import BaseClaw


class ModelEvaluationClaw(BaseClaw):
    name = "evaluation"
    description = (
        "Autonomous model-evaluation agent that loads predictions and "
        "ground truth, computes classification metrics, detects failure "
        "patterns, and produces actionable improvement recommendations."
    )

    def define_steps(self) -> list[tuple[str, Callable]]:
        return [
            ("load_predictions", self.step_load_predictions),
            ("load_ground_truth", self.step_load_ground_truth),
            ("calculate_metrics", self.step_calculate_metrics),
            ("detect_failures", self.step_detect_failures),
            ("analyze_errors", self.step_analyze_errors),
            ("generate_recommendations", self.step_generate_recommendations),
        ]

    # ------------------------------------------------------------------
    # Step 1: Load Predictions
    # ------------------------------------------------------------------

    def step_load_predictions(self, ctx: dict[str, Any]) -> dict:
        predictions = ctx["input"].get("predictions", [])

        if not predictions:
            pred_path = ctx["input"].get("predictions_file")
            if pred_path:
                with open(pred_path, "r", encoding="utf-8") as fh:
                    predictions = json.load(fh)

        if not predictions:
            raise ValueError(
                "No predictions provided.  Supply 'predictions' (list) "
                "or 'predictions_file' (path to JSON list)."
            )

        self.logger.info(f"Loaded {len(predictions)} predictions")
        return {
            "predictions": predictions,
            "count": len(predictions),
            "label_distribution": dict(Counter(predictions)),
        }

    # ------------------------------------------------------------------
    # Step 2: Load Ground Truth
    # ------------------------------------------------------------------

    def step_load_ground_truth(self, ctx: dict[str, Any]) -> dict:
        ground_truth = ctx["input"].get("ground_truth", [])

        if not ground_truth:
            gt_path = ctx["input"].get("ground_truth_file")
            if gt_path:
                with open(gt_path, "r", encoding="utf-8") as fh:
                    ground_truth = json.load(fh)

        if not ground_truth:
            raise ValueError(
                "No ground truth provided.  Supply 'ground_truth' (list) "
                "or 'ground_truth_file' (path to JSON list)."
            )

        pred_count = ctx["load_predictions"]["count"]
        if len(ground_truth) != pred_count:
            raise ValueError(
                f"Mismatch: {pred_count} predictions vs "
                f"{len(ground_truth)} ground-truth labels."
            )

        self.logger.info(f"Loaded {len(ground_truth)} ground-truth labels")
        return {
            "ground_truth": ground_truth,
            "count": len(ground_truth),
            "label_distribution": dict(Counter(ground_truth)),
        }

    # ------------------------------------------------------------------
    # Step 3: Calculate Metrics
    # ------------------------------------------------------------------

    def step_calculate_metrics(self, ctx: dict[str, Any]) -> dict:
        y_true = ctx["load_ground_truth"]["ground_truth"]
        y_pred = ctx["load_predictions"]["predictions"]

        labels = sorted(set(y_true) | set(y_pred))

        # Use 'weighted' average for all cases — it handles both binary
        # and multiclass, and avoids pos_label issues with string labels.
        average = "weighted"

        accuracy = accuracy_score(y_true, y_pred)
        precision = precision_score(
            y_true, y_pred, average=average, zero_division=0
        )
        recall = recall_score(
            y_true, y_pred, average=average, zero_division=0
        )
        f1 = f1_score(y_true, y_pred, average=average, zero_division=0)

        cm = confusion_matrix(y_true, y_pred, labels=labels)
        report = classification_report(
            y_true, y_pred, labels=labels, zero_division=0, output_dict=True
        )

        metrics = {
            "accuracy": round(accuracy, 4),
            "precision": round(precision, 4),
            "recall": round(recall, 4),
            "f1_score": round(f1, 4),
            "support": len(y_true),
            "num_classes": len(labels),
            "labels": labels,
            "confusion_matrix": cm.tolist(),
            "per_class_report": {
                k: v for k, v in report.items()
                if k not in ("accuracy", "macro avg", "weighted avg")
            },
            "macro_avg": report.get("macro avg"),
            "weighted_avg": report.get("weighted avg"),
        }
        self.logger.info(
            f"Metrics — acc={accuracy:.4f} prec={precision:.4f} "
            f"rec={recall:.4f} f1={f1:.4f}"
        )
        return metrics

    # ------------------------------------------------------------------
    # Step 4: Detect Failure Cases
    # ------------------------------------------------------------------

    def step_detect_failures(self, ctx: dict[str, Any]) -> dict:
        y_true = ctx["load_ground_truth"]["ground_truth"]
        y_pred = ctx["load_predictions"]["predictions"]
        texts = ctx["input"].get("texts", [])

        failures = []
        for i, (true, pred) in enumerate(zip(y_true, y_pred)):
            if true != pred:
                entry = {
                    "index": i,
                    "true_label": true,
                    "predicted_label": pred,
                }
                if texts and i < len(texts):
                    entry["text"] = texts[i][:200]
                failures.append(entry)

        # Confusion pairs: which label pairs are most confused?
        confusion_pairs: dict[str, int] = {}
        for f in failures:
            pair = f"{f['true_label']} → {f['predicted_label']}"
            confusion_pairs[pair] = confusion_pairs.get(pair, 0) + 1

        top_confusions = sorted(
            confusion_pairs.items(), key=lambda x: x[1], reverse=True
        )[:10]

        self.logger.info(
            f"Detected {len(failures)} failures out of {len(y_true)} samples"
        )
        return {
            "total_failures": len(failures),
            "failure_rate": round(len(failures) / max(len(y_true), 1), 4),
            "top_confusion_pairs": [
                {"pair": p, "count": c} for p, c in top_confusions
            ],
            "sample_failures": failures[:20],
        }

    # ------------------------------------------------------------------
    # Step 5: Analyze Errors (Gemini)
    # ------------------------------------------------------------------

    def step_analyze_errors(self, ctx: dict[str, Any]) -> dict:
        metrics = ctx["calculate_metrics"]
        failures = ctx["detect_failures"]

        prompt = f"""You are a machine-learning evaluation specialist.
Analyze the following model evaluation results and identify error patterns.

Metrics:
  Accuracy:  {metrics['accuracy']}
  Precision: {metrics['precision']}
  Recall:    {metrics['recall']}
  F1 Score:  {metrics['f1_score']}
  Classes:   {metrics['labels']}

Failure summary:
  Total failures: {failures['total_failures']} / {metrics['support']}
  Failure rate:   {failures['failure_rate']}
  Top confusion pairs: {json.dumps(failures['top_confusion_pairs'])}

Sample failures (up to 10):
{json.dumps(failures['sample_failures'][:10], indent=2)}

Provide:
- error_patterns: list of 2-4 identified patterns (each a string)
- root_causes: list of 2-3 likely root causes
- class_imbalance_detected: true / false
- hardest_classes: list of class labels that are hardest to classify
- model_strength: one sentence describing what the model does well
- model_weakness: one sentence describing the primary weakness

Respond with ONLY valid JSON (no markdown fences)."""

        data = self.ask_gemini_json(prompt)
        self.logger.info(
            f"Error analysis: {len(data.get('error_patterns', []))} patterns, "
            f"{len(data.get('root_causes', []))} root causes"
        )
        return data

    # ------------------------------------------------------------------
    # Step 6: Generate Recommendations (Gemini)
    # ------------------------------------------------------------------

    def step_generate_recommendations(self, ctx: dict[str, Any]) -> dict:
        metrics = ctx["calculate_metrics"]
        error_analysis = ctx["analyze_errors"]

        prompt = f"""You are a machine-learning evaluation specialist.
Based on the error analysis below, produce actionable recommendations
to improve model performance.

Current metrics:
  Accuracy:  {metrics['accuracy']}
  F1 Score:  {metrics['f1_score']}

Error patterns: {json.dumps(error_analysis.get('error_patterns', []))}
Root causes: {json.dumps(error_analysis.get('root_causes', []))}
Hardest classes: {json.dumps(error_analysis.get('hardest_classes', []))}
Class imbalance: {error_analysis.get('class_imbalance_detected')}

Provide:
- recommendations: list of 3-5 objects, each with:
    - title: short title
    - description: 1-2 sentences
    - priority: high / medium / low
    - expected_impact: estimated improvement description
    - effort: low / medium / high
- target_metrics: realistic improved metrics to aim for
    (accuracy, precision, recall, f1)
- escalation_recommended: true if f1 < 0.5 or accuracy < 0.5

Respond with ONLY valid JSON (no markdown fences)."""

        data = self.ask_gemini_json(prompt)
        self.logger.info(
            f"Generated {len(data.get('recommendations', []))} recommendations"
        )
        if data.get("escalation_recommended"):
            self.logger.escalation(
                "REVIEW",
                "Model performance is critically low — human review required",
            )
        return data

    # ------------------------------------------------------------------
    # Final result assembly
    # ------------------------------------------------------------------

    def _build_final_result(self, context, step_results):
        completed = {
            sr.step_name: sr.data for sr in step_results
            if sr.status.value == "completed"
        }
        metrics = completed.get("calculate_metrics", {})
        failures = completed.get("detect_failures", {})
        analysis = completed.get("analyze_errors", {})
        recs = completed.get("generate_recommendations", {})

        return {
            "accuracy": metrics.get("accuracy"),
            "precision": metrics.get("precision"),
            "recall": metrics.get("recall"),
            "f1_score": metrics.get("f1_score"),
            "support": metrics.get("support"),
            "num_classes": metrics.get("num_classes"),
            "failure_rate": failures.get("failure_rate"),
            "top_confusion_pairs": failures.get("top_confusion_pairs", []),
            "error_patterns": analysis.get("error_patterns", []),
            "root_causes": analysis.get("root_causes", []),
            "recommendations": recs.get("recommendations", []),
            "target_metrics": recs.get("target_metrics"),
            "escalation_recommended": recs.get(
                "escalation_recommended", False
            ),
        }
