import time
from pathlib import Path
from typing import Any, Dict, List

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score, precision_score, recall_score
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder, StandardScaler
from sklearn.svm import SVC

from core.config import MODELS_DIR


SUPPORTED_MODELS = [
    "Logistic Regression",
    "Random Forest",
    "Support Vector Machine",
    "Small Neural Network (PyTorch MLP)",
]


def build_benchmark_mlp(input_dim: int, num_classes: int):
    import torch.nn as nn

    class SmallBenchmarkMLP(nn.Module):
        """Compact feed-forward neural network for tabular classification benchmarks."""

        def __init__(self, in_dim: int, n_cls: int):
            super().__init__()
            self.net = nn.Sequential(
                nn.Linear(in_dim, 32),
                nn.ReLU(),
                nn.Linear(32, 16),
                nn.ReLU(),
                nn.Linear(16, n_cls),
            )

        def forward(self, x):
            return self.net(x)

    return SmallBenchmarkMLP(input_dim, num_classes)


def train_and_evaluate_classifier(
    df: pd.DataFrame,
    feature_cols: List[str],
    target_col: str,
    model_name: str,
    test_size: float = 0.25,
    random_state: int = 42,
    epochs: int = 80,
) -> Dict[str, Any]:
    """Train a selected independent ML classifier and evaluate on held-out test split."""
    if model_name not in SUPPORTED_MODELS:
        raise ValueError(f"Unsupported model: {model_name}")
    if not feature_cols:
        raise ValueError("Select at least one numeric feature column.")

    clean_df = df.dropna(subset=[target_col]).copy()
    if len(clean_df) < 20:
        raise ValueError("Dataset must contain at least 20 valid labeled rows.")

    X = clean_df[feature_cols].apply(pd.to_numeric, errors="coerce").values
    le = LabelEncoder()
    y = le.fit_transform(clean_df[target_col].astype(str).values)
    class_labels = [str(c) for c in le.classes_]

    unique, counts = np.unique(y, return_counts=True)
    stratify = y if len(unique) >= 2 and np.min(counts) >= 2 else None

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=test_size, random_state=random_state, stratify=stratify
    )

    imputer = SimpleImputer(strategy="median")
    scaler = StandardScaler()
    X_train_proc = scaler.fit_transform(imputer.fit_transform(X_train))
    X_test_proc = scaler.transform(imputer.transform(X_test))

    t0 = time.perf_counter()
    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    safe_tag = model_name.lower().replace(" ", "_").replace("(", "").replace(")", "")
    ts_tag = int(time.time() * 1000) % 10_000_000

    if model_name == "Small Neural Network (PyTorch MLP)":
        import torch
        import torch.nn as nn

        torch.manual_seed(random_state)
        np.random.seed(random_state)
        model = build_benchmark_mlp(X_train_proc.shape[1], len(class_labels))
        optimizer = torch.optim.Adam(model.parameters(), lr=0.01, weight_decay=1e-4)
        criterion = nn.CrossEntropyLoss()
        X_t = torch.tensor(X_train_proc, dtype=torch.float32)
        y_t = torch.tensor(y_train, dtype=torch.long)

        loss_curve = []
        model.train()
        for _ in range(epochs):
            optimizer.zero_grad()
            out = model(X_t)
            loss = criterion(out, y_t)
            loss.backward()
            optimizer.step()
            loss_curve.append(float(loss.item()))
        train_time_ms = round((time.perf_counter() - t0) * 1000.0, 2)

        model.eval()
        t_inf0 = time.perf_counter()
        with torch.no_grad():
            logits = model(torch.tensor(X_test_proc, dtype=torch.float32))
            y_pred = torch.argmax(logits, dim=1).numpy()
        inference_time_ms = round((time.perf_counter() - t_inf0) * 1000.0, 3)

        model_file = MODELS_DIR / f"{safe_tag}_{ts_tag}.pt"
        torch.save(
            {
                "model_type": "pytorch_mlp",
                "state_dict": model.state_dict(),
                "input_dim": X_train_proc.shape[1],
                "num_classes": len(class_labels),
                "feature_cols": feature_cols,
                "class_labels": class_labels,
            },
            model_file,
        )
    else:
        if model_name == "Logistic Regression":
            clf = LogisticRegression(max_iter=1500, random_state=random_state)
        elif model_name == "Random Forest":
            clf = RandomForestClassifier(n_estimators=120, max_depth=10, random_state=random_state)
        else:
            clf = SVC(kernel="rbf", C=1.0, probability=True, random_state=random_state)

        clf.fit(X_train_proc, y_train)
        train_time_ms = round((time.perf_counter() - t0) * 1000.0, 2)

        t_inf0 = time.perf_counter()
        y_pred = clf.predict(X_test_proc)
        inference_time_ms = round((time.perf_counter() - t_inf0) * 1000.0, 3)

        loss_curve = []
        model_file = MODELS_DIR / f"{safe_tag}_{ts_tag}.joblib"
        joblib.dump(
            {
                "model_type": "sklearn",
                "estimator": clf,
                "feature_cols": feature_cols,
                "class_labels": class_labels,
            },
            model_file,
        )

    # Save preprocessing bundle alongside model for embedded latency profiling
    prep_file = Path(str(model_file) + ".prep.joblib")
    joblib.dump({"imputer": imputer, "scaler": scaler, "sample_X": X_test_proc[:1]}, prep_file)

    acc = float(accuracy_score(y_test, y_pred))
    prec = float(precision_score(y_test, y_pred, average="weighted", zero_division=0))
    rec = float(recall_score(y_test, y_pred, average="weighted", zero_division=0))
    f1 = float(f1_score(y_test, y_pred, average="weighted", zero_division=0))
    cm = confusion_matrix(y_test, y_pred, labels=list(range(len(class_labels)))).tolist()

    return {
        "model_name": model_name,
        "accuracy": round(acc, 4),
        "precision_w": round(prec, 4),
        "recall_w": round(rec, 4),
        "f1_w": round(f1, 4),
        "train_time_ms": train_time_ms,
        "inference_time_ms": inference_time_ms,
        "train_size": int(len(X_train)),
        "test_size": int(len(X_test)),
        "confusion_matrix": cm,
        "class_labels": class_labels,
        "model_file_path": str(model_file),
        "loss_curve": loss_curve,
        "X_test_sample": X_test_proc,
    }
