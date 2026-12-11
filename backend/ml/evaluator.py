from typing import Any, Dict, List
import numpy as np
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    mean_absolute_error,
    mean_squared_error,
    precision_score,
    r2_score,
    recall_score,
)


def evaluate_classification(
    y_true: np.ndarray,
    y_pred: np.ndarray,
    class_labels: List[str],
) -> Dict[str, Any]:
    """Compute held-out classification evaluation metrics and confusion matrix."""
    acc = float(accuracy_score(y_true, y_pred))
    prec_w = float(precision_score(y_true, y_pred, average="weighted", zero_division=0))
    rec_w = float(recall_score(y_true, y_pred, average="weighted", zero_division=0))
    f1_w = float(f1_score(y_true, y_pred, average="weighted", zero_division=0))

    prec_per_class = precision_score(y_true, y_pred, labels=list(range(len(class_labels))), average=None, zero_division=0)
    rec_per_class = recall_score(y_true, y_pred, labels=list(range(len(class_labels))), average=None, zero_division=0)
    f1_per_class = f1_score(y_true, y_pred, labels=list(range(len(class_labels))), average=None, zero_division=0)

    cm = confusion_matrix(y_true, y_pred, labels=list(range(len(class_labels)))).tolist()

    per_class = [
        {
            "label": class_labels[i],
            "precision": round(float(prec_per_class[i]), 4),
            "recall": round(float(rec_per_class[i]), 4),
            "f1": round(float(f1_per_class[i]), 4),
            "support": int(np.sum(y_true == i)),
        }
        for i in range(len(class_labels))
    ]

    return {
        "accuracy": round(acc, 4),
        "precision_weighted": round(prec_w, 4),
        "recall_weighted": round(rec_w, 4),
        "f1_weighted": round(f1_w, 4),
        "confusion_matrix": cm,
        "class_labels": class_labels,
        "per_class_metrics": per_class,
    }


def evaluate_regression(
    y_true: np.ndarray,
    y_pred: np.ndarray,
) -> Dict[str, Any]:
    """Compute held-out regression evaluation metrics and sample residuals."""
    mae = float(mean_absolute_error(y_true, y_pred))
    rmse = float(np.sqrt(mean_squared_error(y_true, y_pred)))
    r2 = float(r2_score(y_true, y_pred)) if len(y_true) > 1 else 0.0

    residuals = (y_true - y_pred).tolist()
    sample_points = [
        {
            "actual": round(float(a), 5),
            "predicted": round(float(p), 5),
            "error": round(float(a - p), 5),
            "abs_error": round(abs(float(a - p)), 5),
        }
        for a, p in list(zip(y_true, y_pred))[:80]
    ]

    return {
        "mae": round(mae, 5),
        "rmse": round(rmse, 5),
        "r2": round(r2, 5),
        "mean_residual": round(float(np.mean(residuals)), 5) if residuals else 0.0,
        "max_abs_error": round(float(np.max(np.abs(residuals))), 5) if residuals else 0.0,
        "sample_predictions": sample_points,
    }
