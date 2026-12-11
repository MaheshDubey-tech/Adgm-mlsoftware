export type PageId =
  | 'studio-overview'
  | 'studio-ml'
  | 'studio-perf'
  | 'studio-sims'
  | 'studio-signal'
  | 'studio-vv'
  | 'studio-literature'
  | 'studio-reports'
  | 'studio-architecture'
  | 'sensors'
  | 'aero';

export interface ModelVersion {
  id: number;
  version_tag: string;
  domain: 'sensor' | 'aerodynamic';
  model_family: string;
  dataset_id: number;
  dataset_name: string;
  target_column: string;
  selected_features: string[];
  train_size: number;
  test_size: number;
  total_dataset_size: number;
  training_time_ms: number;
  random_seed: number;
  is_active: boolean;
  accuracy: number | null;
  precision_weighted: number | null;
  recall_weighted: number | null;
  f1_weighted: number | null;
  confusion_matrix: number[][] | null;
  class_labels: string[] | null;
  mae: number | null;
  rmse: number | null;
  r2: number | null;
  evaluation_details: {
    per_class_metrics?: { label: string; precision: number; recall: number; f1: number; support: number }[];
    feature_importances?: { feature: string; importance: number }[];
    loss_history?: number[];
    sample_predictions?: { actual: number; predicted: number; error: number; abs_error: number }[];
    mean_residual?: number;
    max_abs_error?: number;
    class_distribution?: Record<string, number>;
    flow_regime_distribution?: Record<string, number>;
    body_distribution?: Record<string, number>;
    test_split?: number;
  };
  notes: string;
  created_at: string | null;
}

export interface DatasetInfo {
  id: number;
  name: string;
  domain: 'sensor' | 'aerodynamic';
  source_type: string;
  description: string;
  row_count: number;
  approved_count: number;
  synthetic_count: number;
  experimental_count: number;
  validation_summary: Record<string, unknown>;
  created_at: string | null;
}

export interface ActivityLogItem {
  id: number;
  category: string;
  severity: 'INFO' | 'SUCCESS' | 'WARNING' | 'ERROR';
  title: string;
  details: string;
  created_at: string | null;
}

export interface OverviewResponse {
  system_status: string;
  training_status: string;
  active_models: {
    sensor: ModelVersion | null;
    aerodynamic: ModelVersion | null;
  };
  counts: {
    total_datasets: number;
    total_models: number;
    sensor_observations: number;
    aero_observations: number;
    total_records: number;
    pending_approval: number;
  };
  sensor_health: {
    avg_snr_db: number;
    avg_stability_index: number;
    breakdown: Record<string, number>;
  };
  recent_experiments: ModelVersion[];
  activity_logs: ActivityLogItem[];
}

export interface SensorObservation {
  id: number;
  dataset_id: number;
  timestamp_ms: number;
  channel_id: string;
  signal_amplitude: number;
  noise_floor_db: number;
  snr_db: number;
  frequency_drift_hz: number;
  sampling_jitter_ms: number;
  harmonic_distortion: number;
  packet_integrity: number;
  temperature_c: number;
  signal_to_noise_ratio_linear: number;
  stability_index: number;
  condition_label: string | null;
  predicted_label: string | null;
  prediction_confidence: number | null;
  source_origin: string;
  is_approved_for_training: boolean;
  is_valid: boolean;
  validation_notes: string;
  created_at: string | null;
}

export interface AeroObservation {
  id: number;
  dataset_id: number;
  experiment_id: string;
  test_body_type: string;
  air_density_kg_m3: number;
  air_velocity_m_s: number;
  temperature_k: number;
  pressure_pa: number;
  reference_area_m2: number;
  characteristic_length_m: number;
  angle_of_attack_deg: number;
  reynolds_number: number;
  mach_number: number;
  dynamic_pressure_pa: number;
  flow_regime: string;
  drag_coefficient: number;
  drag_force_n: number;
  predicted_cd: number | null;
  predicted_drag_force_n: number | null;
  source_origin: string;
  is_approved_for_training: boolean;
  created_at: string | null;
}
