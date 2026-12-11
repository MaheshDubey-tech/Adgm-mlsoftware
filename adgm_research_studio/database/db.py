import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from core.config import DB_PATH, EVIDENCE_LEVELS


def _utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")


def get_connection(db_path: Path = DB_PATH) -> sqlite3.Connection:
    conn = sqlite3.connect(str(db_path), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def init_db(db_path: Path = DB_PATH) -> None:
    """Create SQLite schema for ADGM Research Studio and seed honest baseline metadata."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = get_connection(db_path)
    cur = conn.cursor()

    cur.executescript(
        """
        CREATE TABLE IF NOT EXISTS datasets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE,
            provenance TEXT NOT NULL,
            is_synthetic INTEGER NOT NULL DEFAULT 1,
            row_count INTEGER NOT NULL,
            feature_count INTEGER NOT NULL,
            target_column TEXT,
            file_path TEXT,
            description TEXT,
            created_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS experiments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            experiment_code TEXT NOT NULL UNIQUE,
            module TEXT NOT NULL,
            title TEXT NOT NULL,
            evidence_level TEXT NOT NULL,
            parameters_json TEXT NOT NULL,
            results_json TEXT NOT NULL,
            notes TEXT DEFAULT '',
            created_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS ml_benchmarks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            experiment_code TEXT NOT NULL,
            dataset_name TEXT NOT NULL,
            dataset_provenance TEXT NOT NULL,
            model_name TEXT NOT NULL,
            accuracy REAL NOT NULL,
            precision_w REAL NOT NULL,
            recall_w REAL NOT NULL,
            f1_w REAL NOT NULL,
            train_time_ms REAL NOT NULL,
            inference_time_ms REAL NOT NULL,
            train_size INTEGER NOT NULL,
            test_size INTEGER NOT NULL,
            confusion_matrix_json TEXT NOT NULL,
            class_labels_json TEXT NOT NULL,
            model_file_path TEXT NOT NULL,
            evidence_level TEXT NOT NULL,
            created_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS embedded_benchmarks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            model_name TEXT NOT NULL,
            dataset_name TEXT NOT NULL,
            execution_environment TEXT NOT NULL,
            iterations INTEGER NOT NULL,
            mean_latency_ms REAL NOT NULL,
            median_latency_ms REAL NOT NULL,
            p95_latency_ms REAL NOT NULL,
            throughput_sps REAL NOT NULL,
            cv_percent REAL NOT NULL,
            process_memory_mb REAL NOT NULL,
            model_size_kb REAL NOT NULL,
            hardware_info_json TEXT NOT NULL,
            evidence_level TEXT NOT NULL,
            created_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS simulation_runs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            study_name TEXT NOT NULL,
            experiment_code TEXT NOT NULL,
            parameters_json TEXT NOT NULL,
            max_abs_error REAL NOT NULL,
            rmse REAL NOT NULL,
            summary_json TEXT NOT NULL,
            evidence_level TEXT NOT NULL,
            created_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS vv_records (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            experiment_id TEXT NOT NULL UNIQUE,
            research_objective TEXT NOT NULL,
            mathematical_model TEXT NOT NULL,
            input_parameters TEXT NOT NULL,
            reference_source TEXT NOT NULL,
            expected_result TEXT NOT NULL,
            actual_result TEXT NOT NULL,
            absolute_error REAL,
            relative_error_pct REAL,
            uncertainty TEXT NOT NULL,
            validation_status TEXT NOT NULL,
            limitations TEXT NOT NULL,
            created_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS literature_refs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            authors TEXT NOT NULL,
            pub_year INTEGER NOT NULL,
            venue TEXT NOT NULL,
            doi_or_url TEXT NOT NULL,
            methodology TEXT NOT NULL,
            findings TEXT NOT NULL,
            limitations TEXT NOT NULL,
            relevance TEXT NOT NULL,
            created_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS report_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            author TEXT NOT NULL,
            format TEXT NOT NULL,
            file_path TEXT NOT NULL,
            created_at TEXT NOT NULL
        );
        """
    )

    # Seed honest Proposed research objectives if experiments table is empty
    cur.execute("SELECT COUNT(*) FROM experiments")
    if cur.fetchone()[0] == 0:
        proposed_items = [
            (
                "ADGM-PROP-001",
                "Independent ML Benchmark",
                "Evaluate compact neural and tree classifiers on benign multi-feature telemetry proxy datasets",
                "Proposed",
                json.dumps({"scope": "Benign public/synthetic classification benchmark"}),
                json.dumps({"status": "Awaiting benchmark execution"}),
                "Planned objective from ADGM specification; not yet experimentally validated on target hardware.",
                _utc_now(),
            ),
            (
                "ADGM-PROP-002",
                "Embedded Feasibility",
                "Profile host CPU latency & memory footprint prior to target MCU quantization study",
                "Proposed",
                json.dumps({"target": "Host CPU proxy baseline; MCU hardware TBD"}),
                json.dumps({"status": "Pending physical hardware testbench"}),
                "Host computer benchmarks must not be extrapolated directly to STM32H7 without on-device profiling.",
                _utc_now(),
            ),
        ]
        cur.executemany(
            """
            INSERT INTO experiments (experiment_code, module, title, evidence_level, parameters_json, results_json, notes, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            proposed_items,
        )

    # Seed verified foundational methodology references (zero fabricated performance metrics)
    cur.execute("SELECT COUNT(*) FROM literature_refs")
    if cur.fetchone()[0] == 0:
        verified_refs = [
            (
                "A practical method for numerical evaluation of solutions of partial differential equations of the heat-conduction type",
                "J. Crank, P. Nicolson",
                1947,
                "Mathematical Proceedings of the Cambridge Philosophical Society",
                "https://doi.org/10.1017/S0305004100023197",
                "Implicit finite-difference time integration averaging spatial derivatives at n and n+1.",
                "Unconditionally stable second-order accurate scheme in space and time for 1D diffusion PDEs.",
                "Requires tridiagonal linear system solve at each time step; accuracy degrades for sharp discontinuities.",
                "Governs the numerical solver in Study 2 (1D Transient Heat Conduction) of Engineering Simulation Lab.",
                _utc_now(),
            ),
            (
                "Smoothing and Differentiation of Data by Simplified Least Squares Procedures",
                "A. Savitzky, M. J. E. Golay",
                1964,
                "Analytical Chemistry",
                "https://doi.org/10.1021/ac60214a047",
                "Local polynomial least-squares regression over a sliding window for noise suppression.",
                "Preserves higher-order signal moments and peak shapes better than simple moving-average filters.",
                "Sensitive to window length and polynomial order selection near signal boundaries.",
                "Used as a comparative denoising filter in the Signal Quality Research module.",
                _utc_now(),
            ),
            (
                "Scikit-learn: Machine Learning in Python",
                "F. Pedregosa et al.",
                2011,
                "Journal of Machine Learning Research (JMLR)",
                "https://jmlr.org/papers/v12/pedregosa11a.html",
                "Unified Python API for supervised classification, preprocessing pipelines, and cross-validation.",
                "Provides standardized implementations of Logistic Regression, Random Forest, and SVM.",
                "Designed primarily for CPU-scale tabular computation rather than bare-metal MCU deployment.",
                "Powers baseline supervised classifiers in the Independent ML Benchmark Lab.",
                _utc_now(),
            ),
        ]
        cur.executemany(
            """
            INSERT INTO literature_refs (title, authors, pub_year, venue, doi_or_url, methodology, findings, limitations, relevance, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            verified_refs,
        )

    conn.commit()
    conn.close()


def register_dataset(
    name: str,
    provenance: str,
    is_synthetic: bool,
    row_count: int,
    feature_count: int,
    target_column: str,
    file_path: str,
    description: str,
    db_path: Path = DB_PATH,
) -> int:
    conn = get_connection(db_path)
    cur = conn.cursor()
    cur.execute(
        """
        INSERT OR REPLACE INTO datasets
        (name, provenance, is_synthetic, row_count, feature_count, target_column, file_path, description, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (name, provenance, int(is_synthetic), row_count, feature_count, target_column, file_path, description, _utc_now()),
    )
    conn.commit()
    ds_id = cur.lastrowid or 0
    conn.close()
    return ds_id


def save_experiment(
    experiment_code: str,
    module: str,
    title: str,
    evidence_level: str,
    parameters: Dict[str, Any],
    results: Dict[str, Any],
    notes: str = "",
    db_path: Path = DB_PATH,
) -> None:
    if evidence_level not in EVIDENCE_LEVELS:
        raise ValueError(f"Invalid evidence level: {evidence_level}")
    conn = get_connection(db_path)
    cur = conn.cursor()
    cur.execute(
        """
        INSERT OR REPLACE INTO experiments
        (experiment_code, module, title, evidence_level, parameters_json, results_json, notes, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (experiment_code, module, title, evidence_level, json.dumps(parameters), json.dumps(results), notes, _utc_now()),
    )
    conn.commit()
    conn.close()


def delete_experiment(experiment_id: int, db_path: Path = DB_PATH) -> None:
    conn = get_connection(db_path)
    conn.execute("DELETE FROM experiments WHERE id = ?", (experiment_id,))
    conn.commit()
    conn.close()


def save_ml_benchmark(record: Dict[str, Any], db_path: Path = DB_PATH) -> int:
    conn = get_connection(db_path)
    cur = conn.cursor()
    cur.execute(
        """
        INSERT INTO ml_benchmarks (
            experiment_code, dataset_name, dataset_provenance, model_name,
            accuracy, precision_w, recall_w, f1_w, train_time_ms, inference_time_ms,
            train_size, test_size, confusion_matrix_json, class_labels_json,
            model_file_path, evidence_level, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            record["experiment_code"],
            record["dataset_name"],
            record["dataset_provenance"],
            record["model_name"],
            record["accuracy"],
            record["precision_w"],
            record["recall_w"],
            record["f1_w"],
            record["train_time_ms"],
            record["inference_time_ms"],
            record["train_size"],
            record["test_size"],
            json.dumps(record["confusion_matrix"]),
            json.dumps(record["class_labels"]),
            record["model_file_path"],
            record["evidence_level"],
            _utc_now(),
        ),
    )
    conn.commit()
    row_id = cur.lastrowid or 0
    conn.close()
    return row_id


def save_embedded_benchmark(record: Dict[str, Any], db_path: Path = DB_PATH) -> int:
    conn = get_connection(db_path)
    cur = conn.cursor()
    cur.execute(
        """
        INSERT INTO embedded_benchmarks (
            model_name, dataset_name, execution_environment, iterations,
            mean_latency_ms, median_latency_ms, p95_latency_ms, throughput_sps,
            cv_percent, process_memory_mb, model_size_kb, hardware_info_json,
            evidence_level, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            record["model_name"],
            record["dataset_name"],
            record["execution_environment"],
            record["iterations"],
            record["mean_latency_ms"],
            record["median_latency_ms"],
            record["p95_latency_ms"],
            record["throughput_sps"],
            record["cv_percent"],
            record["process_memory_mb"],
            record["model_size_kb"],
            json.dumps(record["hardware_info"]),
            record["evidence_level"],
            _utc_now(),
        ),
    )
    conn.commit()
    row_id = cur.lastrowid or 0
    conn.close()
    return row_id


def save_simulation_run(record: Dict[str, Any], db_path: Path = DB_PATH) -> int:
    conn = get_connection(db_path)
    cur = conn.cursor()
    cur.execute(
        """
        INSERT INTO simulation_runs (
            study_name, experiment_code, parameters_json, max_abs_error, rmse,
            summary_json, evidence_level, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            record["study_name"],
            record["experiment_code"],
            json.dumps(record["parameters"]),
            record["max_abs_error"],
            record["rmse"],
            json.dumps(record["summary"]),
            record["evidence_level"],
            _utc_now(),
        ),
    )
    conn.commit()
    row_id = cur.lastrowid or 0
    conn.close()
    return row_id


def upsert_vv_record(record: Dict[str, Any], db_path: Path = DB_PATH) -> None:
    if record["validation_status"] not in EVIDENCE_LEVELS:
        raise ValueError(f"Invalid validation_status: {record['validation_status']}")
    conn = get_connection(db_path)
    conn.execute(
        """
        INSERT OR REPLACE INTO vv_records (
            experiment_id, research_objective, mathematical_model, input_parameters,
            reference_source, expected_result, actual_result, absolute_error,
            relative_error_pct, uncertainty, validation_status, limitations, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            record["experiment_id"],
            record["research_objective"],
            record["mathematical_model"],
            record["input_parameters"],
            record["reference_source"],
            record["expected_result"],
            record["actual_result"],
            record.get("absolute_error"),
            record.get("relative_error_pct"),
            record["uncertainty"],
            record["validation_status"],
            record["limitations"],
            _utc_now(),
        ),
    )
    conn.commit()
    conn.close()


def delete_vv_record(experiment_id: str, db_path: Path = DB_PATH) -> None:
    conn = get_connection(db_path)
    conn.execute("DELETE FROM vv_records WHERE experiment_id = ?", (experiment_id,))
    conn.commit()
    conn.close()


def add_literature_ref(ref: Dict[str, Any], db_path: Path = DB_PATH) -> int:
    conn = get_connection(db_path)
    cur = conn.cursor()
    cur.execute(
        """
        INSERT INTO literature_refs (
            title, authors, pub_year, venue, doi_or_url,
            methodology, findings, limitations, relevance, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            ref["title"],
            ref["authors"],
            int(ref["pub_year"]),
            ref["venue"],
            ref["doi_or_url"],
            ref["methodology"],
            ref["findings"],
            ref["limitations"],
            ref["relevance"],
            _utc_now(),
        ),
    )
    conn.commit()
    row_id = cur.lastrowid or 0
    conn.close()
    return row_id


def delete_literature_ref(ref_id: int, db_path: Path = DB_PATH) -> None:
    conn = get_connection(db_path)
    conn.execute("DELETE FROM literature_refs WHERE id = ?", (ref_id,))
    conn.commit()
    conn.close()


def log_report(title: str, author: str, fmt: str, file_path: str, db_path: Path = DB_PATH) -> None:
    conn = get_connection(db_path)
    conn.execute(
        "INSERT INTO report_history (title, author, format, file_path, created_at) VALUES (?, ?, ?, ?, ?)",
        (title, author, fmt, file_path, _utc_now()),
    )
    conn.commit()
    conn.close()


def fetch_all(table: str, order_by: str = "id DESC", db_path: Path = DB_PATH) -> List[Dict[str, Any]]:
    allowed = {
        "datasets",
        "experiments",
        "ml_benchmarks",
        "embedded_benchmarks",
        "simulation_runs",
        "vv_records",
        "literature_refs",
        "report_history",
    }
    if table not in allowed:
        raise ValueError(f"Unsupported table: {table}")
    conn = get_connection(db_path)
    rows = conn.execute(f"SELECT * FROM {table} ORDER BY {order_by}").fetchall()
    conn.close()
    return [dict(r) for r in rows]
