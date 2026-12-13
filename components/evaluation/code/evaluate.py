import argparse
import json
import logging
import os
import shutil
import sys
from glob import glob

import joblib
import matplotlib
import mlflow
import pandas as pd
from sklearn.metrics import (
    ConfusionMatrixDisplay,
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)

from quality_gate import check_quality_gate

matplotlib.use("Agg")


def main():
    """Evaluates the model on the test set, logs everything to MLflow and passes the model on only if the gate passes."""

    parser = argparse.ArgumentParser()
    parser.add_argument("--model_folder", type=str, dest="model_folder", help="Folder with model.joblib and metadata.json")
    parser.add_argument("--testing_folder", type=str, dest="testing_folder", help="Folder with test.csv")
    parser.add_argument("--approved_model", type=str, dest="approved_model", help="Folder the model is copied to when the gate passes")
    parser.add_argument("--evaluation_output", type=str, dest="evaluation_output", help="Folder for metrics.json, the confusion matrix and the report")
    parser.add_argument("--min_f1", type=float, dest="min_f1", default=0.9, help="Minimum test F1 to pass the gate")
    parser.add_argument("--baseline_f1", type=float, dest="baseline_f1", default=0.0, help="Test F1 of the current production model, 0 if there is none")
    parser.add_argument("--tolerance", type=float, dest="tolerance", default=0.01, help="How far below the production F1 a new model may be")
    parser.add_argument("--threshold", type=float, dest="threshold", default=0.5, help="Probability from which an email counts as phishing")
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    logger = logging.getLogger("evaluation")

    print(" ".join(f"{k}={v}" for k, v in vars(args).items()))

    model = joblib.load(os.path.join(args.model_folder, "model.joblib"))
    files = sorted(glob(os.path.join(args.testing_folder, "*.csv")))
    testing = pd.concat([pd.read_csv(file) for file in files], ignore_index=True)
    texts = testing["text"].fillna("").astype(str)
    labels = testing["label"].astype(int)
    logger.info("Evaluating on %d emails", len(testing))

    phishing_column = list(model.classes_).index(1)
    probabilities = model.predict_proba(texts)[:, phishing_column]
    predictions = (probabilities >= args.threshold).astype(int)

    metrics = {
        "test_accuracy": accuracy_score(labels, predictions),
        "test_precision": precision_score(labels, predictions, zero_division=0),
        "test_recall": recall_score(labels, predictions, zero_division=0),
        "test_f1": f1_score(labels, predictions, zero_division=0),
        "test_roc_auc": roc_auc_score(labels, probabilities),
    }
    metrics = {name: float(value) for name, value in metrics.items()}
    mlflow.log_metrics(metrics)
    logger.info("Metrics: %s", metrics)

    os.makedirs(args.evaluation_output, exist_ok=True)

    report = classification_report(labels, predictions, target_names=["safe", "phishing"], zero_division=0)
    print(report)
    with open(os.path.join(args.evaluation_output, "classification_report.txt"), "w") as f:
        f.write(report)
    mlflow.log_text(report, "classification_report.txt")

    matrix = confusion_matrix(labels, predictions)
    print(matrix)
    display = ConfusionMatrixDisplay(matrix, display_labels=["safe", "phishing"])
    display.plot(cmap="Blues", values_format="d")
    display.figure_.savefig(os.path.join(args.evaluation_output, "confusion_matrix.png"), bbox_inches="tight")
    mlflow.log_figure(display.figure_, "confusion_matrix.png")

    gate = check_quality_gate(metrics["test_f1"], args.min_f1, args.baseline_f1, args.tolerance)
    mlflow.log_metric("quality_gate_passed", int(gate.passed))

    summary = {
        **metrics,
        "testing_rows": len(testing),
        "threshold": args.threshold,
        "min_f1": args.min_f1,
        "baseline_f1": args.baseline_f1,
        "tolerance": args.tolerance,
        "gate_passed": gate.passed,
        "gate_reason": gate.reason,
    }
    with open(os.path.join(args.evaluation_output, "metrics.json"), "w") as f:
        json.dump(summary, f, indent=2)

    if not gate.passed:
        logger.error("Quality gate failed: %s", gate.reason)
        sys.exit(1)

    logger.info("Quality gate passed: %s", gate.reason)
    shutil.copytree(args.model_folder, args.approved_model, dirs_exist_ok=True)
    logger.info("Copied the model to %s for registration", args.approved_model)


if __name__ == "__main__":
    main()
