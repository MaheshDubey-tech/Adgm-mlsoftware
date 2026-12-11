import time
from pathlib import Path
from typing import Any, Dict, List, Tuple

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import GradientBoostingRegressor, RandomForestRegressor
from sklearn.linear_model import Ridge
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler

from .data_generator import AERO_ALL_FEATURES, TEST_BODY_CONFIGS
from .evaluator import evaluate_regression

AERO_MODEL_FAMILIES = {
    "RandomForestRegressor": "Random Forest Regressor",
    "GradientBoostingRegressor": "Gradient Boosting Regressor",
    "PyTorchMLPRegressor": "PyTorch Neural Regressor",
    "RidgeRegressor": "Ridge Linear Regressor",
}


def _build_pytorch_aero_regressor(input_dim: int):
    import torch.nn as nn

    class PyTorchAeroRegressor(nn.Module):
        """Multi-layer perceptron for aerodynamic drag coefficient / force regression."""

        def __init__(self, in_dim: int):
            super().__init__()
            self.net = nn.Sequential(
                nn.Linear(in_dim, 64),
                nn.ReLU(),
                nn.Linear(64, 32),
                nn.ReLU(),
                nn.Linear(32, 1),
            )

        def forward(self, x):
            return self.net(x)

    return PyTorchAeroRegressor(input_dim)


def prepare_aero_feature_frame(df: pd.DataFrame) -> pd.DataFrame:
    """Ensure body_type_code and numeric feature columns exist for aero ML."""
    out = df.copy()
    if "body_type_code" not in out.columns:
        out["body_type_code"] = out["test_body_type"].apply(
            lambda b: TEST_BODY_CONFIGS.get(str(b), TEST_BODY_CONFIGS["NACA-0012 Airfoil"])["body_code"]
        )
    return out


def _train_pytorch_regressor(
    X_train: np.ndarray,
    y_train: np.ndarray,
    epochs: int,
    seed: int,
) -> Tuple[Any, List[float]]:
    import torch
    import torch.nn as nn

    torch.manual_seed(seed)
    np.random.seed(seed)
    model = _build_pytorch_aero_regressor(input_dim=X_train.shape[1])
    optimizer = torch.optim.Adam(model.parameters(), lr=0.01, weight_decay=1e-4)
    criterion = nn.MSELoss()

    X_t = torch.tensor(X_train, dtype=torch.float32)
    y_t = torch.tensor(y_train.reshape(-1, 1), dtype=torch.float32)

    loss_history: List[float] = []
    model.train()
    for epoch in range(epochs):
        optimizer.zero_grad()
        preds = model(X_t)
        loss = criterion(preds, y_t)
        loss.backward()
        optimizer.step()
        if epoch % max(1, epochs // 15) == 0 or epoch == epochs - 1:
            loss_history.append(round(float(loss.item()), 5))
    return model, loss_history


def train_aero_model(
    df: pd.DataFrame,
    selected_features: List[str],
    model_family: str,
    target_column: str,
    artifact_dir: Path,
    version_tag: str,
    test_split: float = 0.2,
    random_seed: int = 42,
    epochs: int = 80,
) -> Dict[str, Any]:
    """Train and evaluate an Aerodynamic Research regression model on held-out test data."""
    if target_column not in ("drag_coefficient", "drag_force_n"):
        raise ValueError("Target column must be 'drag_coefficient' or 'drag_force_n'.")
    if model_family not in AERO_MODEL_FAMILIES:
        raise ValueError(f"Unsupported aerodynamic model family: {model_family}")

    prepared = prepare_aero_feature_frame(df)
    valid_features = [f for f in selected_features if f in AERO_ALL_FEATURES]
    if not valid_features:
        raise ValueError("No valid aerodynamic features selected.")
    if len(prepared) < 20:
        raise ValueError(f"Need at least 20 aerodynamic observations to train, found {len(prepared)}.")

    X = prepared[valid_features].astype(float).values
    y = prepared[target_column].astype(float).values

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=test_split, random_state=random_seed
    )

    scaler = StandardScaler()
    X_train_scaled = scaler.fit_transform(X_train)
    X_test_scaled = scaler.transform(X_test)

    t0 = time.perf_counter()
    loss_history: List[float] = []
    feature_importances: List[Dict[str, Any]] = []

    artifact_dir.mkdir(parents=True, exist_ok=True)
    scaler_path = artifact_dir / f"aero_{version_tag}_{model_family}_scaler.joblib"

    if model_family == "PyTorchMLPRegressor":
        import torch

        pt_model, loss_history = _train_pytorch_regressor(X_train_scaled, y_train, epochs=epochs, seed=random_seed)
        pt_model.eval()
        with torch.no_grad():
            y_pred = pt_model(torch.tensor(X_test_scaled, dtype=torch.float32)).numpy().reshape(-1)
        artifact_path = artifact_dir / f"aero_{version_tag}_{model_family}.pt"
        torch.save(
            {
                "state_dict": pt_model.state_dict(),
                "input_dim": len(valid_features),
                "features": valid_features,
                "target_column": target_column,
            },
            artifact_path,
        )
        weights = np.abs(pt_model.net[0].weight.detach().numpy()).mean(axis=0)
        weights_norm = weights / (np.sum(weights) + 1e-9)
        feature_importances = [
            {"feature": f, "importance": round(float(w), 4)}
            for f, w in sorted(zip(valid_features, weights_norm), key=lambda x: -x[1])
        ]
    else:
        if model_family == "RandomForestRegressor":
            reg = RandomForestRegressor(n_estimators=160, max_depth=12, random_state=random_seed)
        elif model_family == "GradientBoostingRegressor":
            reg = GradientBoostingRegressor(n_estimators=140, learning_rate=0.07, max_depth=4, random_state=random_seed)
        else:
            reg = Ridge(alpha=1.0, random_state=random_seed)

        reg.fit(X_train_scaled, y_train)
        y_pred = reg.predict(X_test_scaled)
        artifact_path = artifact_dir / f"aero_{version_tag}_{model_family}.joblib"
        joblib.dump(reg, artifact_path)

        if hasattr(reg, "feature_importances_"):
            imp = reg.feature_importances_
        elif hasattr(reg, "coef_"):
            imp = np.abs(reg.coef_)
            imp = imp / (np.sum(imp) + 1e-9)
        else:
            imp = np.ones(len(valid_features)) / len(valid_features)

        feature_importances = [
            {"feature": f, "importance": round(float(w), 4)}
            for f, w in sorted(zip(valid_features, imp), key=lambda x: -x[1])
        ]

    joblib.dump(scaler, scaler_path)
    training_time_ms = round((time.perf_counter() - t0) * 1000.0, 2)

    metrics = evaluate_regression(y_test, y_pred)

    regime_counts = prepared["flow_regime"].value_counts().to_dict() if "flow_regime" in prepared.columns else {}
    body_counts = prepared["test_body_type"].value_counts().to_dict() if "test_body_type" in prepared.columns else {}

    return {
        "metrics": metrics,
        "train_size": int(len(X_train)),
        "test_size": int(len(X_test)),
        "total_dataset_size": int(len(prepared)),
        "training_time_ms": training_time_ms,
        "artifact_path": str(artifact_path),
        "scaler_path": str(scaler_path),
        "selected_features": valid_features,
        "evaluation_details": {
            "sample_predictions": metrics["sample_predictions"],
            "mean_residual": metrics["mean_residual"],
            "max_abs_error": metrics["max_abs_error"],
            "feature_importances": feature_importances,
            "loss_history": loss_history,
            "flow_regime_distribution": regime_counts,
            "body_distribution": body_counts,
            "test_split": test_split,
        },
    }


def predict_aero_rows(
    rows_df: pd.DataFrame,
    model_family: str,
    artifact_path: str,
    scaler_path: str,
    selected_features: List[str],
) -> List[float]:
    """Run regression inference using a persisted Aerodynamic model version."""
    prepared = prepare_aero_feature_frame(rows_df)
    scaler = joblib.load(scaler_path)
    X = prepared[selected_features].astype(float).values
    X_scaled = scaler.transform(X)

    if model_family == "PyTorchMLPRegressor":
        import torch

        ckpt = torch.load(artifact_path, map_location="cpu", weights_only=True)
        model = _build_pytorch_aero_regressor(input_dim=ckpt["input_dim"])
        model.load_state_dict(ckpt["state_dict"])
        model.eval()
        with torch.no_grad():
            preds = model(torch.tensor(X_scaled, dtype=torch.float32)).numpy().reshape(-1)
    else:
        reg = joblib.load(artifact_path)
        preds = reg.predict(X_scaled)

    return [round(max(0.001, float(p)), 5) for p in preds]
