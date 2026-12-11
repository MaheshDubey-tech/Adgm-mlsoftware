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
};
