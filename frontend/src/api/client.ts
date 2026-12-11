const API_BASE = '/api';

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, options);
  if (!res.ok) {
    let detail = `Request failed (${res.status})`;
    try {
      const err = await res.json();
      detail = err.detail || JSON.stringify(err);
    } catch {
      // ignore parse failure
    }
    throw new Error(detail);
  }
  return res.json() as Promise<T>;
}

export const api = {
  getOverview: () => request<import('../types').OverviewResponse>('/overview'),

  // Sensor Intelligence
  getSensorObservations: (params?: { dataset_id?: number; condition_label?: string; limit?: number }) => {
    const qs = new URLSearchParams();
    if (params?.dataset_id) qs.set('dataset_id', String(params.dataset_id));
    if (params?.condition_label) qs.set('condition_label', params.condition_label);
    if (params?.limit) qs.set('limit', String(params.limit));
    return request<{
      total_matching: number;
      observations: import('../types').SensorObservation[];
      summary: {
        avg_snr_db: number;
        avg_jitter_ms: number;
        avg_packet_integrity: number;
        avg_stability_index: number;
        normal_count: number;
        interference_count: number;
        anomaly_count: number;
      };
    }>(`/sensors/observations?${qs.toString()}`);
  },

  analyzeSensorObservation: (payload: Record<string, unknown>) =>
    request<{
      observation: import('../types').SensorObservation;
      prediction: {
        predicted_label: string;
        confidence: number;
        probabilities: Record<string, number>;
        model_version: string;
        model_family: string;
      } | null;
      validation: Record<string, unknown>;
    }>('/sensors/analyze', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    }),

  generateSensorDataset: (payload: Record<string, unknown>) =>
    request<{
      dataset_id: number;
      dataset_name: string;
      inserted_rows: number;
      class_distribution: Record<string, number>;
    }>('/sensors/generate', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    }),

  uploadSensorCsv: async (file: File, datasetName?: string, datasetId?: number, approveForTraining = true) => {
    const form = new FormData();
    form.append('file', file);
    if (datasetName) form.append('dataset_name', datasetName);
    if (datasetId) form.append('dataset_id', String(datasetId));
    form.append('approve_for_training', String(approveForTraining));
    return request<{
      dataset_id: number;
      dataset_name: string;
      validation_summary: Record<string, unknown>;
      inserted_rows: number;
    }>('/sensors/upload-csv', { method: 'POST', body: form });
  },

  approveObservations: (domain: 'sensor' | 'aerodynamic', observationIds: number[], approve = true) =>
    request<{ updated_count: number }>(`/${domain === 'sensor' ? 'sensors' : 'aero'}/approve`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ domain, observation_ids: observationIds, approve }),
    }),

  // Aerodynamic Research
  getAeroConfig: () =>
    request<{
      test_bodies: string[];
      body_configs: Record<string, Record<string, number>>;
      features: string[];
      safety_scope: string;
    }>('/aero/config'),

  getAeroObservations: (params?: { dataset_id?: number; test_body_type?: string; limit?: number }) => {
    const qs = new URLSearchParams();
    if (params?.dataset_id) qs.set('dataset_id', String(params.dataset_id));
    if (params?.test_body_type) qs.set('test_body_type', params.test_body_type);
    if (params?.limit) qs.set('limit', String(params.limit));
    return request<{
      total_matching: number;
      observations: import('../types').AeroObservation[];
      active_model: { id: number; version_tag: string; model_family: string; r2: number; mae: number } | null;
    }>(`/aero/observations?${qs.toString()}`);
  },

  analyzeAeroCondition: (payload: Record<string, unknown>) =>
    request<{
      experiment_id: string;
      test_body_type: string;
      physics: {
        reynolds_number: number;
        mach_number: number;
        dynamic_pressure_pa: number;
        dynamic_viscosity_pa_s: number;
        flow_regime: string;
        reference_cd: number;
        reference_drag_force_n: number;
      };
      ml_estimate: {
        model_version: string;
        model_family: string;
        predicted_cd: number;
        predicted_drag_force_n: number;
      } | null;
      error_analysis: {
        reference_source: string;
        reference_cd: number;
        ml_estimated_cd: number;
        abs_cd_error: number;
        pct_cd_error: number;
        reference_drag_force_n: number;
        ml_estimated_drag_force_n: number;
        abs_force_error_n: number;
      } | null;
      velocity_sweep: {
        velocity_m_s: number;
        reynolds_k: number;
        flow_regime: string;
        reference_cd: number;
        reference_drag_n: number;
        ml_cd?: number;
        ml_drag_n?: number;
        dynamic_pressure_pa: number;
      }[];
      saved_observation: import('../types').AeroObservation | null;
    }>('/aero/analyze', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    }),

  generateAeroDataset: (payload: Record<string, unknown>) =>
    request<{
      dataset_id: number;
      dataset_name: string;
      inserted_rows: number;
      flow_regime_distribution: Record<string, number>;
    }>('/aero/generate', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    }),

  uploadAeroCsv: async (file: File, datasetName?: string, datasetId?: number) => {
    const form = new FormData();
    form.append('file', file);
    if (datasetName) form.append('dataset_name', datasetName);
    if (datasetId) form.append('dataset_id', String(datasetId));
    return request<{
      dataset_id: number;
      dataset_name: string;
      validation_summary: Record<string, unknown>;
      inserted_rows: number;
    }>('/aero/upload-csv', { method: 'POST', body: form });
  },

  // Machine Learning Lab
  getMlOptions: () =>
    request<{
      datasets: import('../types').DatasetInfo[];
      sensor: { features: string[]; model_families: Record<string, string>; targets: string[] };
      aerodynamic: { features: string[]; model_families: Record<string, string>; targets: string[] };
    }>('/ml/options'),

  getModels: (domain?: string) =>
    request<{ models: import('../types').ModelVersion[] }>(
      `/ml/models${domain ? `?domain=${domain}` : ''}`
    ),

  trainModel: (payload: Record<string, unknown>) =>
    request<{
      model: import('../types').ModelVersion;
      comparison_with_previous: Record<string, unknown> | null;
    }>('/ml/train', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    }),

  activateModel: (modelId: number) =>
    request<{ model: import('../types').ModelVersion }>(`/ml/models/${modelId}/activate`, {
      method: 'POST',
    }),

  compareModels: (modelAId: number, modelBId: number) =>
    request<{
      model_a: import('../types').ModelVersion;
      model_b: import('../types').ModelVersion;
      delta: Record<string, unknown> | null;
    }>(`/ml/compare?model_a_id=${modelAId}&model_b_id=${modelBId}`),

  // Performance Analytics
  getPerformanceAnalytics: () =>
    request<{
      sensor_history: {
        id: number;
        version: string;
        label: string;
        model_family: string;
        accuracy: number;
        precision: number;
        recall: number;
        f1: number;
        dataset_size: number;
        training_time_ms: number;
        is_active: boolean;
      }[];
      aero_history: {
        id: number;
        version: string;
        label: string;
        model_family: string;
        target: string;
        mae: number;
        rmse: number;
        r2: number;
        r2_raw: number;
        dataset_size: number;
        training_time_ms: number;
        is_active: boolean;
      }[];
      sensor_models_full: import('../types').ModelVersion[];
      aero_models_full: import('../types').ModelVersion[];
      distributions: {
        sensor_classes: { label: string; synthetic: number; experimental: number; total: number }[];
        aero_regimes: { regime: string; synthetic: number; experimental: number; total: number }[];
        aero_bodies: { body: string; count: number; avg_cd: number }[];
      };
    }>('/analytics/performance'),

  // Reports
  getReportPreview: () =>
    request<{
      provenance: {
        sensor_synthetic: number;
        sensor_experimental: number;
        aero_synthetic: number;
        aero_experimental: number;
      };
      dataset_count: number;
      sensor_models: import('../types').ModelVersion[];
      aero_models: import('../types').ModelVersion[];
      existing_reports: { filename: string; size_kb: number; download_url: string }[];
    }>('/reports/preview'),

  generateReport: (payload: Record<string, unknown>) =>
    request<{
      filename: string;
      generated_at: string;
      download_url: string;
      synthetic_sensor_count: number;
      experimental_sensor_count: number;
      synthetic_aero_count: number;
      experimental_aero_count: number;
    }>('/reports/generate', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    }),

  // ---------------- ADGM Research Studio Endpoints ----------------
  studioOverview: () =>
    request<{
      scope_notice: string;
      evidence_levels: string[];
      evidence_descriptions: Record<string, string>;
      counts: Record<string, number>;
      evidence_breakdown: { level: string; count: number }[];
      experiments: {
        id: number;
        experiment_code: string;
        module: string;
        title: string;
        evidence_level: string;
        notes: string;
        created_at: string;
      }[];
      latest_ml: Record<string, unknown>[];
      latest_sims: Record<string, unknown>[];
    }>('/studio/overview'),

  studioCreateExperiment: (payload: Record<string, unknown>) =>
    request('/studio/experiments', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    }),

  studioDeleteExperiment: (id: number) =>
    request(`/studio/experiments/${id}`, { method: 'DELETE' }),

  studioMlDatasets: (choice?: string) =>
    request<{
      available_datasets: string[];
      supported_models: string[];
      meta: { name: string; provenance: string; is_synthetic: boolean; description: string };
      inspection: {
        row_count: number;
        column_count: number;
        total_missing: number;
        missing_table: { column: string; missing_count: number; missing_pct: number; dtype: string }[];
        class_distribution: { name: string; count: number }[];
        numeric_features: string[];
        preview_rows: Record<string, unknown>[];
      };
      history: Record<string, unknown>[];
    }>(`/studio/ml/datasets${choice ? `?choice=${encodeURIComponent(choice)}` : ''}`),

  studioRunMl: (payload: Record<string, unknown>) =>
    request<{
      results: {
        experiment_code: string;
        model_name: string;
        accuracy: number;
        precision_w: number;
        recall_w: number;
        f1_w: number;
        train_time_ms: number;
        inference_time_ms: number;
        train_size: number;
        test_size: number;
        confusion_matrix: number[][];
        class_labels: string[];
        model_file_path: string;
        loss_curve: { epoch: number; loss: number }[];
      }[];
      history: Record<string, unknown>[];
    }>('/studio/ml/run', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    }),

  studioUploadCsvMl: async (file: File, targetColumn: string, modelName: string, isSynthetic: boolean) => {
    const form = new FormData();
    form.append('file', file);
    form.append('target_column', targetColumn);
    form.append('model_name', modelName);
    form.append('is_synthetic', String(isSynthetic));
    return request<{ experiment_code: string; result: Record<string, unknown> }>('/studio/ml/upload-csv', {
      method: 'POST',
      body: form,
    });
  },

  studioPerfInfo: () =>
    request<{
      hardware: Record<string, string | number>;
      available_models: Record<string, unknown>[];
      history: Record<string, unknown>[];
    }>('/studio/perf/info'),

  studioRunPerf: (payload: Record<string, unknown>) =>
    request<{
      result: {
        execution_environment: string;
        iterations_completed: number;
        mean_latency_ms: number;
        median_latency_ms: number;
        p95_latency_ms: number;
        cv_percent: number;
        throughput_sps: number;
        process_memory_mb: number;
        model_size_kb: number;
        trace: { iter: number; latency_ms: number }[];
      };
      history: Record<string, unknown>[];
    }>('/studio/perf/run', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    }),

  studioSimPresets: () =>
    request<{
      beam_materials: Record<string, number>;
      thermal_materials: Record<string, { alpha_mm2_s: number; k_w_mk: number }>;
    }>('/studio/sim/presets'),

  studioRunCantilever: (payload: Record<string, unknown>) =>
    request<{
      saved_code: string | null;
      metrics: {
        tip_deflection_analytical_mm: number;
        tip_deflection_numerical_mm: number;
        max_abs_error_mm: number;
        rmse_mm: number;
        rel_tip_error_pct: number;
        max_bending_stress_mpa: number;
      };
      equations: string[];
      assumptions: string[];
      profile: { x_m: number; analytical_mm: number; numerical_mm: number; abs_error_mm: number }[];
    }>('/studio/sim/cantilever', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    }),

  studioRunHeat: (payload: Record<string, unknown>) =>
    request<{
      saved_code: string | null;
      fourier_number: number;
      stability_ok: boolean;
      stability_note: string;
      max_abs_error_c: number;
      rmse_c: number;
      final_midpoint_temp_c: number;
      equations: string[];
      spatial: { x_m: number; analytical_c: number; numerical_c: number }[];
      temporal: { t_s: number; q1_c: number; mid_num_c: number; mid_ana_c: number; q3_c: number }[];
    }>('/studio/sim/heat', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    }),

  studioRunSignal: (payload: Record<string, unknown>) =>
    request<{
      waveforms: string[];
      filters: string[];
      metrics: {
        snr_input_db: number;
        snr_output_db: number;
        snr_improvement_db: number;
        rmse_noisy: number;
        rmse_reconstructed: number;
        correlation_noisy: number;
        correlation_reconstructed: number;
      };
      time_series: { t_s: number; clean: number; noisy: number; reconstructed: number }[];
      spectrum: { freq_hz: number; clean_db: number; noisy_db: number; filtered_db: number }[];
      comparison: Record<string, unknown>[];
    }>('/studio/signal/run', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    }),

  studioListVV: () =>
    request<{ records: Record<string, unknown>[]; evidence_levels: string[] }>('/studio/vv'),

  studioSaveVV: (payload: Record<string, unknown>) =>
    request<{ records: Record<string, unknown>[] }>('/studio/vv', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    }),

  studioDeleteVV: (expId: string) =>
    request<{ records: Record<string, unknown>[] }>(`/studio/vv/${encodeURIComponent(expId)}`, {
      method: 'DELETE',
    }),

  studioRunSensitivity: (payload: Record<string, unknown>) =>
    request<{
      mc_mean_mm: number;
      mc_std_mm: number;
      mc_ci95_low_mm: number;
      mc_ci95_high_mm: number;
      sweep: { length_m: number; analytical_mm: number; numerical_mm: number }[];
      mc_histogram: { bin: string; count: number }[];
      heat_sweep: { alpha_mm2_s: number; midpoint_c: number }[];
    }>('/studio/vv/sensitivity', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    }),

  studioListLiterature: () =>
    request<{ references: Record<string, unknown>[] }>('/studio/literature'),

  studioAddLiterature: (payload: Record<string, unknown>) =>
    request<{ references: Record<string, unknown>[] }>('/studio/literature', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    }),

  studioDeleteLiterature: (id: number) =>
    request<{ references: Record<string, unknown>[] }>(`/studio/literature/${id}`, {
      method: 'DELETE',
    }),

  studioReportsHistory: () =>
    request<{ history: Record<string, unknown>[] }>('/studio/reports/history'),

  studioGeneratePdf: (payload: Record<string, unknown>) =>
    request<{
      filename: string;
      generated_at: string;
      download_url: string;
      history: Record<string, unknown>[];
    }>('/studio/reports/pdf', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    }),
};
