import time
from pathlib import Path
from typing import Any, Dict, List, Tuple

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import GradientBoostingClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler

from .data_generator import SENSOR_ALL_FEATURES, SENSOR_CLASSES
from .evaluator import evaluate_classification

SENSOR_MODEL_FAMILIES = {
    "RandomForest": "Random Forest Classifier",
    "GradientBoosting": "Gradient Boosting Classifier",
    "PyTorchMLP": "PyTorch Neural Network (MLP)",
    "LogisticRegression": "Regularized Logistic Regression",
}


def _build_pytorch_sensor_net(input_dim: int, num_classes: int = 3):
    import torch.nn as nn

    class PyTorchSensorNet(nn.Module):
        """Multi-layer perceptron for aerospace sensor condition classification."""

        def __init__(self, in_dim: int, n_cls: int):
            super().__init__()
            self.net = nn.Sequential(
                nn.Linear(in_dim, 64),
                nn.ReLU(),
                nn.Dropout(0.15),
                nn.Linear(64, 32),
                nn.ReLU(),
                nn.Linear(32, n_cls),
            )

        def forward(self, x):
            return self.net(x)

    return PyTorchSensorNet(input_dim, num_classes)


def _train_pytorch_classifier(
    X_train: np.ndarray,
    y_train: np.ndarray,
    epochs: int,
    seed: int,
) -> Tuple[Any, List[float]]:
    import torch
    import torch.nn as nn

    torch.manual_seed(seed)
    np.random.seed(seed)
    model = _build_pytorch_sensor_net(input_dim=X_train.shape[1], num_classes=len(SENSOR_CLASSES))
    optimizer = torch.optim.Adam(model.parameters(), lr=0.008, weight_decay=1e-4)
    criterion = nn.CrossEntropyLoss()

    X_t = torch.tensor(X_train, dtype=torch.float32)
    y_t = torch.tensor(y_train, dtype=torch.long)

    loss_history: List[float] = []
    model.train()
    for epoch in range(epochs):
        optimizer.zero_grad()
        logits = model(X_t)
        loss = criterion(logits, y_t)
        loss.backward()
        optimizer.step()
        if epoch % max(1, epochs // 15) == 0 or epoch == epochs - 1:
            loss_history.append(round(float(loss.item()), 4))
    return model, loss_history


def train_sensor_model(
    df: pd.DataFrame,
    selected_features: List[str],
    model_family: str,
    artifact_dir: Path,
    version_tag: str,
    test_split: float = 0.2,
    random_seed: int = 42,
    epochs: int = 60,
) -> Dict[str, Any]:
    """Train and evaluate a Sensor Intelligence classifier on held-out test data."""
    valid_features = [f for f in selected_features if f in SENSOR_ALL_FEATURES]
    if not valid_features:
        raise ValueError("No valid sensor features selected.")
    if model_family not in SENSOR_MODEL_FAMILIES:
        raise ValueError(f"Unsupported sensor model family: {model_family}")

    labeled_df = df[df["condition_label"].isin(SENSOR_CLASSES)].copy()
    if len(labeled_df) < 20:
        raise ValueError(f"Need at least 20 labeled sensor rows to train, found {len(labeled_df)}.")

    label_to_idx = {lbl: i for i, lbl in enumerate(SENSOR_CLASSES)}
    X = labeled_df[valid_features].astype(float).values
    y = np.array([label_to_idx[lbl] for lbl in labeled_df["condition_label"]], dtype=int)

    # Check if stratification is possible
    unique, counts = np.unique(y, return_counts=True)
    stratify_arg = y if (len(unique) == len(SENSOR_CLASSES) and np.min(counts) >= 2) else None

    X_train, X_test, y_train, y_test = train_test_split(
        X,
        y,
        test_size=test_split,
        random_state=random_seed,
        stratify=stratify_arg,
    )

    scaler = StandardScaler()
    X_train_scaled = scaler.fit_transform(X_train)
    X_test_scaled = scaler.transform(X_test)

    t0 = time.perf_counter()
    loss_history: List[float] = []
    feature_importances: List[Dict[str, Any]] = []

    artifact_dir.mkdir(parents=True, exist_ok=True)
    scaler_path = artifact_dir / f"sensor_{version_tag}_{model_family}_scaler.joblib"

    if model_family == "PyTorchMLP":
        import torch

        pt_model, loss_history = _train_pytorch_classifier(X_train_scaled, y_train, epochs=epochs, seed=random_seed)
        pt_model.eval()
        with torch.no_grad():
            logits = pt_model(torch.tensor(X_test_scaled, dtype=torch.float32))
            probs = torch.softmax(logits, dim=1).numpy()
            y_pred = np.argmax(probs, axis=1)

        artifact_path = artifact_dir / f"sensor_{version_tag}_{model_family}.pt"
        torch.save(
            {
                "state_dict": pt_model.state_dict(),
                "input_dim": len(valid_features),
                "num_classes": len(SENSOR_CLASSES),
                "features": valid_features,
            },
            artifact_path,
        )
        # Estimate permutation-free gradient sensitivity for interpretability
        weights = np.abs(pt_model.net[0].weight.detach().numpy()).mean(axis=0)
        weights_norm = weights / (np.sum(weights) + 1e-9)
        feature_importances = [
            {"feature": f, "importance": round(float(w), 4)}
            for f, w in sorted(zip(valid_features, weights_norm), key=lambda x: -x[1])
        ]
    else:
        if model_family == "RandomForest":
            clf = RandomForestClassifier(n_estimators=140, max_depth=10, random_state=random_seed)
        elif model_family == "GradientBoosting":
            clf = GradientBoostingClassifier(n_estimators=100, learning_rate=0.08, max_depth=4, random_state=random_seed)
        else:
            clf = LogisticRegression(max_iter=1000, random_state=random_seed)

        clf.fit(X_train_scaled, y_train)
        y_pred = clf.predict(X_test_scaled)
        artifact_path = artifact_dir / f"sensor_{version_tag}_{model_family}.joblib"
        joblib.dump(clf, artifact_path)

        if hasattr(clf, "feature_importances_"):
            imp = clf.feature_importances_
        elif hasattr(clf, "coef_"):
            imp = np.mean(np.abs(clf.coef_), axis=0)
            imp = imp / (np.sum(imp) + 1e-9)
        else:
            imp = np.ones(len(valid_features)) / len(valid_features)
        feature_importances = [
            {"feature": f, "importance": round(float(w), 4)}
            for f, w in sorted(zip(valid_features, imp), key=lambda x: -x[1])
        ]

    joblib.dump(scaler, scaler_path)
    training_time_ms = round((time.perf_counter() - t0) * 1000.0, 2)

    metrics = evaluate_classification(y_test, y_pred, SENSOR_CLASSES)

    # Class distribution in training dataset
    class_counts = {lbl: int((labeled_df["condition_label"] == lbl).sum()) for lbl in SENSOR_CLASSES}

    return {
        "metrics": metrics,
        "train_size": int(len(X_train)),
        "test_size": int(len(X_test)),
        "total_dataset_size": int(len(labeled_df)),
        "training_time_ms": training_time_ms,
        "artifact_path": str(artifact_path),
        "scaler_path": str(scaler_path),
        "selected_features": valid_features,
        "evaluation_details": {
            "per_class_metrics": metrics["per_class_metrics"],
            "feature_importances": feature_importances,
            "loss_history": loss_history,
            "class_distribution": class_counts,
            "test_split": test_split,
        },
    }


def predict_sensor_rows(
    rows_df: pd.DataFrame,
    model_family: str,
    artifact_path: str,
    scaler_path: str,
    selected_features: List[str],
) -> List[Dict[str, Any]]:
    """Run inference using a persisted Sensor Intelligence model version."""
    scaler = joblib.load(scaler_path)
    X = rows_df[selected_features].astype(float).values
    X_scaled = scaler.transform(X)

    if model_family == "PyTorchMLP":
        import torch

        ckpt = torch.load(artifact_path, map_location="cpu", weights_only=True)
        model = _build_pytorch_sensor_net(input_dim=ckpt["input_dim"], num_classes=ckpt["num_classes"])
        model.load_state_dict(ckpt["state_dict"])
        model.eval()
        with torch.no_grad():
            logits = model(torch.tensor(X_scaled, dtype=torch.float32))
            probs = torch.softmax(logits, dim=1).numpy()
    else:
        clf = joblib.load(artifact_path)
        probs = clf.predict_proba(X_scaled)

    results: List[Dict[str, Any]] = []
    for prob_vec in probs:
        pred_idx = int(np.argmax(prob_vec))
        results.append(
            {
                "predicted_label": SENSOR_CLASSES[pred_idx],
                "confidence": round(float(prob_vec[pred_idx]), 4),
                "probabilities": {
                    SENSOR_CLASSES[i]: round(float(prob_vec[i]), 4)
                    for i in range(len(SENSOR_CLASSES))
                },
            }
        )
    return results
