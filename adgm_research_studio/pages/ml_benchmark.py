import json
import time
import pandas as pd
import plotly.express as px
import streamlit as st

from core.styles import evidence_badge_html
from database.db import fetch_all, register_dataset, save_ml_benchmark
from ml_benchmarks.datasets import inspect_dataframe, load_benign_dataset
from ml_benchmarks.trainer import SUPPORTED_MODELS, train_and_evaluate_classifier


def render_ml_benchmark_page() -> None:
    st.subheader("B. Independent ML Benchmark Lab")
    st.info(
        "Independent Research Notice: This module evaluates supervised classifiers on benign public "
        "or locally generated calibration datasets. It does NOT implement ADGM operational sensing, "
        "radar detection, or targeting functionality."
    )

    col_src, col_cfg = st.columns([1.2, 1.0])
    with col_src:
        source_mode = st.radio(
            "Dataset Source",
            ["Built-in Benign Benchmark Dataset", "Upload Custom CSV Dataset"],
            horizontal=True,
        )

    df = None
    target_col = "target_class"
    dataset_meta = None

    if source_mode == "Built-in Benign Benchmark Dataset":
        ds_choice = st.selectbox(
            "Select Benign Dataset",
            [
                "Wine Recognition (UCI Public)",
                "Breast Cancer Diagnostic (UCI Public)",
                "Iris Botanical (UCI Public)",
                "Synthetic Environmental Calibration (Demo)",
            ],
        )
        df, target_col, dataset_meta = load_benign_dataset(ds_choice)
        register_dataset(
            name=dataset_meta["name"],
            provenance=dataset_meta["provenance"],
            is_synthetic=dataset_meta["is_synthetic"],
            row_count=len(df),
            feature_count=len(df.columns) - 1,
            target_column=target_col,
            file_path=dataset_meta.get("file_path", "sklearn.datasets"),
            description=dataset_meta["description"],
        )
    else:
        uploaded = st.file_uploader("Upload benign tabular CSV", type=["csv"])
        if uploaded is not None:
            df = pd.read_csv(uploaded)
            target_col = st.selectbox("Select Target Label Column", list(df.columns), index=len(df.columns) - 1)
            is_synth = st.checkbox("Mark uploaded dataset as synthetic", value=False)
            dataset_meta = {
                "name": uploaded.name,
                "provenance": "User-uploaded CSV file",
                "is_synthetic": is_synth,
                "target_column": target_col,
                "description": f"Uploaded CSV ({len(df)} rows)",
            }
            register_dataset(
                name=dataset_meta["name"],
                provenance=dataset_meta["provenance"],
                is_synthetic=is_synth,
                row_count=len(df),
                feature_count=len(df.columns) - 1,
                target_column=target_col,
                file_path=uploaded.name,
                description=dataset_meta["description"],
            )

    if df is None:
        st.warning("Upload a CSV dataset or select a built-in dataset to continue.")
        return

    st.markdown(
        f"**Provenance:** `{dataset_meta['provenance']}` &nbsp;|&nbsp; "
        f"**Synthetic:** `{'YES (Synthetic Demo)' if dataset_meta['is_synthetic'] else 'NO (Public/Uploaded)'}`"
    )

    # Dataset Inspection, Missing Values, Class Distribution
    info = inspect_dataframe(df, target_col)
    with st.expander("Dataset Inspection, Missing-Value Analysis & Class Distribution", expanded=True):
        ic1, ic2, ic3 = st.columns(3)
        ic1.metric("Rows", info["row_count"])
        ic2.metric("Numeric Features", len(info["numeric_features"]))
        ic3.metric("Total Missing Cells", info["total_missing"])

        t1, t2 = st.columns([1.2, 1.0])
        with t1:
            st.markdown("**Data Preview & Missing Value Audit**")
            st.dataframe(df.head(8), width="stretch")
            st.dataframe(info["missing_table"], width="stretch", hide_index=True)
        with t2:
            st.markdown("**Class Distribution**")
            cls_df = pd.DataFrame(
                {"Class": list(info["class_distribution"].keys()), "Count": list(info["class_distribution"].values())}
            )
            fig_cls = px.bar(cls_df, x="Class", y="Count", color="Class")
            fig_cls.update_layout(
                template="plotly_white",
                paper_bgcolor="#FFFFFF",
                plot_bgcolor="#FAF8F4",
                height=300,
                showlegend=False,
                margin=dict(l=20, r=20, t=25, b=20),
            )
            st.plotly_chart(fig_cls, width="stretch")

    st.markdown("---")
    st.markdown("#### Train & Evaluate Classifier")

    fc1, fc2, fc3, fc4 = st.columns([1.4, 1.0, 0.8, 0.8])
    selected_features = fc1.multiselect(
        "Select Features",
        info["numeric_features"],
        default=info["numeric_features"],
    )
    selected_model = fc2.selectbox("Model Architecture", SUPPORTED_MODELS)
    test_split = fc3.slider("Test Split", min_value=0.15, max_value=0.40, value=0.25, step=0.05)
    seed = fc4.number_input("Random Seed", min_value=0, max_value=9999, value=42)

    epochs = 80
    if "PyTorch" in selected_model:
        epochs = st.slider("Neural Network Training Epochs", min_value=20, max_value=200, value=80, step=10)

    b1, b2 = st.columns([1, 1])
    run_single = b1.button("Train Selected Model", type="primary", width="stretch")
    run_all = b2.button("Run Full 4-Model Comparison Suite", width="stretch")

    models_to_run = SUPPORTED_MODELS if run_all else ([selected_model] if run_single else [])

    if models_to_run:
        latest_results = []
        for m_name in models_to_run:
            with st.spinner(f"Training {m_name} with StandardScaler + Median Imputer..."):
                res = train_and_evaluate_classifier(
                    df=df,
                    feature_cols=selected_features,
                    target_col=target_col,
                    model_name=m_name,
                    test_size=test_split,
                    random_state=int(seed),
                    epochs=epochs,
                )
                exp_code = f"MLB-{int(time.time()) % 100000}-{m_name[:3].upper()}"
                save_ml_benchmark(
                    {
                        "experiment_code": exp_code,
                        "dataset_name": dataset_meta["name"],
                        "dataset_provenance": dataset_meta["provenance"],
                        "model_name": m_name,
                        "accuracy": res["accuracy"],
                        "precision_w": res["precision_w"],
                        "recall_w": res["recall_w"],
                        "f1_w": res["f1_w"],
                        "train_time_ms": res["train_time_ms"],
                        "inference_time_ms": res["inference_time_ms"],
                        "train_size": res["train_size"],
                        "test_size": res["test_size"],
                        "confusion_matrix": res["confusion_matrix"],
                        "class_labels": res["class_labels"],
                        "model_file_path": res["model_file_path"],
                        "evidence_level": "Measured",
                    }
                )
                latest_results.append(res)

        st.success(f"Completed and saved {len(latest_results)} benchmark run(s) to SQLite [Evidence: Measured].")
        last = latest_results[-1]

        m1, m2, m3, m4, m5, m6 = st.columns(6)
        m1.metric("Accuracy", f"{last['accuracy']*100:.2f}%")
        m2.metric("Precision (W)", f"{last['precision_w']*100:.2f}%")
        m3.metric("Recall (W)", f"{last['recall_w']*100:.2f}%")
        m4.metric("F1 Score (W)", f"{last['f1_w']*100:.2f}%")
        m5.metric("Train Time", f"{last['train_time_ms']:.2f} ms")
        m6.metric("Test Inf. Time", f"{last['inference_time_ms']:.3f} ms")

        cm_col, loss_col = st.columns(2)
        with cm_col:
            cm_fig = px.imshow(
                last["confusion_matrix"],
                x=last["class_labels"],
                y=last["class_labels"],
                text_auto=True,
                color_continuous_scale=[[0.0, "#FAF8F4"], [0.5, "#C9C0B0"], [1.0, "#111111"]],
                labels=dict(x="Predicted Class", y="True Class", color="Count"),
            )
            cm_fig.update_layout(
                title=f"Confusion Matrix — {last['model_name']} (Test N={last['test_size']})",
                template="plotly_white",
                paper_bgcolor="#FFFFFF",
                font=dict(color="#111111"),
                height=340,
            )
            st.plotly_chart(cm_fig, width="stretch")
        with loss_col:
            if last["loss_curve"]:
                loss_df = pd.DataFrame({"Epoch": range(1, len(last["loss_curve"]) + 1), "Cross-Entropy Loss": last["loss_curve"]})
                lfig = px.line(loss_df, x="Epoch", y="Cross-Entropy Loss", title="PyTorch MLP Training Convergence")
                lfig.update_layout(template="plotly_white", paper_bgcolor="#FFFFFF", plot_bgcolor="#FAF8F4", height=340)
                st.plotly_chart(lfig, width="stretch")
            else:
                st.markdown("**Evaluation Partition Details**")
                st.write(f"- Train Samples: `{last['train_size']}`")
                st.write(f"- Held-Out Test Samples: `{last['test_size']}`")
                st.write(f"- Artifact Path: `{last['model_file_path']}`")
                st.markdown(f"Evidence Status: {evidence_badge_html('Measured')}", unsafe_allow_html=True)

    st.markdown("---")
    st.markdown("#### Stored Model Comparison History")
    hist = fetch_all("ml_benchmarks")
    if hist:
        hdf = pd.DataFrame(hist)[
            [
                "experiment_code",
                "dataset_name",
                "model_name",
                "accuracy",
                "precision_w",
                "recall_w",
                "f1_w",
                "train_time_ms",
                "inference_time_ms",
                "evidence_level",
                "created_at",
            ]
        ]
        st.dataframe(hdf, width="stretch", hide_index=True)

        cmp_fig = px.bar(
            hdf.head(12),
            x="model_name",
            y="accuracy",
            color="dataset_name",
            barmode="group",
            title="Held-Out Accuracy Comparison Across Recorded Runs",
        )
        cmp_fig.update_layout(
            template="plotly_white",
            paper_bgcolor="#FFFFFF",
            plot_bgcolor="#FAF8F4",
            yaxis=dict(range=[0, 1.05]),
            height=300,
        )
        st.plotly_chart(cmp_fig, width="stretch")
    else:
        st.info("Train a model above to populate the comparison table.")
