import os
import platform
import time
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

import joblib
import numpy as np
import psutil

from ml_benchmarks.trainer import build_benchmark_mlp


def get_host_hardware_info() -> Dict[str, Any]:
    """Collect host computer hardware specifications (distinct from embedded MCU targets)."""
    mem = psutil.virtual_memory()
    return {
        "environment_label": "Host Computer (Local Python Runtime — NOT an Embedded MCU)",
        "os": f"{platform.system()} {platform.release()}",
        "machine": platform.machine(),
        "processor": platform.processor() or platform.machine(),
        "physical_cores": psutil.cpu_count(logical=False) or 1,
        "logical_cores": psutil.cpu_count(logical=True) or 1,
        "total_ram_gb": round(mem.total / (1024 ** 3), 2),
        "python_version": platform.python_version(),
    }


def profile_model_latency(
    model_file_path: str,
    iterations: int = 200,
    stop_requested: Optional[Callable[[], bool]] = None,
    progress_callback: Optional[Callable[[int, int], None]] = None,
) -> Dict[str, Any]:
    """Measure local host-CPU single-sample inference latency, memory, and model size."""
    model_path = Path(model_file_path)
    if not model_path.exists():
        raise FileNotFoundError(f"Model artifact not found: {model_file_path}")

    prep_path = Path(str(model_path) + ".prep.joblib")
    if not prep_path.exists():
        raise FileNotFoundError(f"Preprocessing sample not found: {prep_path}")

    prep_data = joblib.load(prep_path)
    sample_x = np.asarray(prep_data["sample_X"], dtype=np.float32)
    if sample_x.ndim == 1:
        sample_x = sample_x.reshape(1, -1)

    model_size_kb = round(model_path.stat().st_size / 1024.0, 2)
    is_torch = model_path.suffix == ".pt"

    if is_torch:
        import torch

        ckpt = torch.load(model_path, map_location="cpu", weights_only=True)
        model = build_benchmark_mlp(ckpt["input_dim"], ckpt["num_classes"])
        model.load_state_dict(ckpt["state_dict"])
        model.eval()
        tensor_x = torch.tensor(sample_x, dtype=torch.float32)

        # Warmup
        with torch.no_grad():
            for _ in range(10):
                _ = model(tensor_x)
    else:
        bundle = joblib.load(model_path)
        estimator = bundle["estimator"]
        # Warmup
        for _ in range(10):
            _ = estimator.predict(sample_x)

    proc = psutil.Process(os.getpid())
    latencies_ms: List[float] = []

    for i in range(iterations):
        if stop_requested and stop_requested():
            break
        t0 = time.perf_counter()
        if is_torch:
            with torch.no_grad():
                _ = model(tensor_x)
        else:
            _ = estimator.predict(sample_x)
        latencies_ms.append((time.perf_counter() - t0) * 1000.0)
        if progress_callback and (i % max(1, iterations // 20) == 0 or i == iterations - 1):
            progress_callback(i + 1, iterations)

    if not latencies_ms:
        raise RuntimeError("Benchmark stopped before completing any iterations.")

    arr = np.array(latencies_ms, dtype=float)
    mean_ms = float(np.mean(arr))
    median_ms = float(np.median(arr))
    p95_ms = float(np.percentile(arr, 95))
    std_ms = float(np.std(arr))
    cv_pct = (std_ms / max(1e-9, mean_ms)) * 100.0
    throughput_sps = 1000.0 / max(1e-6, mean_ms)
    rss_mb = proc.memory_info().rss / (1024.0 ** 2)

    return {
        "execution_environment": "Host Computer CPU (Local Python Benchmark)",
        "iterations_completed": len(latencies_ms),
        "latencies_ms": [round(float(x), 4) for x in latencies_ms],
        "mean_latency_ms": round(mean_ms, 4),
        "median_latency_ms": round(median_ms, 4),
        "p95_latency_ms": round(p95_ms, 4),
        "std_latency_ms": round(std_ms, 4),
        "cv_percent": round(cv_pct, 2),
        "throughput_sps": round(throughput_sps, 1),
        "process_memory_mb": round(rss_mb, 2),
        "model_size_kb": model_size_kb,
        "hardware_info": get_host_hardware_info(),
    }
