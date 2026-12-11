import React, { useEffect, useState } from 'react';
import {
  AlertTriangle,
  CheckCircle2,
  Database,
  Play,
  Radio,
  Sparkles,
  Upload,
} from 'lucide-react';
import {
  Area,
  AreaChart,
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { api } from '../api/client';
import { DatasetInfo, SensorObservation } from '../types';
import { StatusBadge } from '../components/StatusBadge';
import { StatCard } from '../components/StatCard';

export const SensorAnalytics: React.FC = () => {
  const [datasets, setDatasets] = useState<DatasetInfo[]>([]);
  const [selectedDatasetId, setSelectedDatasetId] = useState<number | undefined>(undefined);
  const [filterLabel, setFilterLabel] = useState<string>('ALL');
  const [observations, setObservations] = useState<SensorObservation[]>([]);
  const [summary, setSummary] = useState({
    avg_snr_db: 0,
    avg_jitter_ms: 0,
    avg_packet_integrity: 0,
    avg_stability_index: 0,
    normal_count: 0,
    interference_count: 0,
    anomaly_count: 0,
  });

  // Manual observation entry state
  const [manual, setManual] = useState({
    channel_id: 'CH-01',
    signal_amplitude: 4.95,
    noise_floor_db: -84.0,
    snr_db: 33.5,
    frequency_drift_hz: 1.8,
    sampling_jitter_ms: 0.65,
    harmonic_distortion: 1.4,
    packet_integrity: 0.98,
    temperature_c: 29.0,
    condition_label: '',
    approve_for_training: false,
  });

  const [analysisResult, setAnalysisResult] = useState<{
    predicted_label: string;
    confidence: number;
    probabilities: Record<string, number>;
    model_version: string;
    model_family: string;
  } | null>(null);

  // Synthetic generator state
  const [synthCount, setSynthCount] = useState(180);
  const [synthSeed, setSynthSeed] = useState(101);
  const [synthName, setSynthName] = useState('');

  // CSV upload state
  const [csvFile, setCsvFile] = useState<File | null>(null);
  const [csvReport, setCsvReport] = useState<Record<string, unknown> | null>(null);

  const [selectedIds, setSelectedIds] = useState<number[]>([]);
  const [busy, setBusy] = useState(false);
  const [banner, setBanner] = useState<{ type: 'ok' | 'err'; text: string } | null>(null);

  const loadAll = async (dsId = selectedDatasetId, lbl = filterLabel) => {
    try {
      const opts = await api.getMlOptions();
      const sensorDs = opts.datasets.filter((d) => d.domain === 'sensor');
      setDatasets(sensorDs);
      const activeDs = dsId ?? sensorDs[0]?.id;
      if (!dsId && activeDs) setSelectedDatasetId(activeDs);

      const obsRes = await api.getSensorObservations({
        dataset_id: activeDs,
        condition_label: lbl,
        limit: 120,
      });
      setObservations(obsRes.observations);
      setSummary(obsRes.summary);
    } catch (err) {
      setBanner({ type: 'err', text: err instanceof Error ? err.message : 'Failed to load sensor data' });
    }
  };

  useEffect(() => {
    loadAll();
  }, []);

  const handleManualAnalyze = async (e: React.FormEvent) => {
    e.preventDefault();
    setBusy(true);
    setBanner(null);
    try {
      const res = await api.analyzeSensorObservation({
        ...manual,
        dataset_id: selectedDatasetId,
        condition_label: manual.condition_label || null,
      });
      setAnalysisResult(res.prediction);
      setBanner({
        type: 'ok',
        text: `Observation #${res.observation.id} validated & analyzed (${res.prediction?.predicted_label || 'Saved'}).`,
      });
      await loadAll(selectedDatasetId, filterLabel);
    } catch (err) {
      setBanner({ type: 'err', text: err instanceof Error ? err.message : 'Analysis failed' });
    } finally {
      setBusy(false);
    }
  };

  const applyPreset = (preset: 'normal' | 'interference' | 'anomaly') => {
    if (preset === 'normal') {
      setManual((m) => ({
        ...m,
        signal_amplitude: 5.05,
        noise_floor_db: -87.0,
        snr_db: 36.2,
        frequency_drift_hz: 1.1,
        sampling_jitter_ms: 0.48,
        harmonic_distortion: 1.1,
        packet_integrity: 0.99,
        temperature_c: 27.5,
      }));
    } else if (preset === 'interference') {
      setManual((m) => ({
        ...m,
        signal_amplitude: 4.7,
        noise_floor_db: -56.0,
        snr_db: 14.2,
        frequency_drift_hz: 19.5,
        sampling_jitter_ms: 2.3,
        harmonic_distortion: 10.4,
        packet_integrity: 0.85,
        temperature_c: 34.0,
      }));
    } else {
      setManual((m) => ({
        ...m,
        signal_amplitude: 10.9,
        noise_floor_db: -65.0,
        snr_db: 9.8,
        frequency_drift_hz: 58.0,
        sampling_jitter_ms: 11.4,
        harmonic_distortion: 18.2,
        packet_integrity: 0.62,
        temperature_c: 69.0,
      }));
    }
  };

  const handleGenerate = async () => {
    setBusy(true);
    setBanner(null);
    try {
      const res = await api.generateSensorDataset({
        count: synthCount,
        seed: synthSeed,
        dataset_name: synthName || undefined,
      });
      setSelectedDatasetId(res.dataset_id);
      setBanner({
        type: 'ok',
        text: `Generated synthetic dataset '${res.dataset_name}' with ${res.inserted_rows} validated rows.`,
      });
      await loadAll(res.dataset_id, 'ALL');
    } catch (err) {
      setBanner({ type: 'err', text: err instanceof Error ? err.message : 'Generation failed' });
    } finally {
      setBusy(false);
    }
  };

  const handleUploadCsv = async () => {
    if (!csvFile) return;
    setBusy(true);
    setBanner(null);
    try {
      const res = await api.uploadSensorCsv(csvFile);
      setCsvReport(res.validation_summary);
      setSelectedDatasetId(res.dataset_id);
      setBanner({
        type: 'ok',
        text: `Ingested CSV into '${res.dataset_name}' (${res.inserted_rows} cleaned rows).`,
      });
      await loadAll(res.dataset_id, 'ALL');
    } catch (err) {
      setBanner({ type: 'err', text: err instanceof Error ? err.message : 'CSV upload failed' });
    } finally {
      setBusy(false);
    }
  };

  const handleApproveSelected = async () => {
    if (!selectedIds.length) return;
    setBusy(true);
    try {
      const res = await api.approveObservations('sensor', selectedIds, true);
      setSelectedIds([]);
      setBanner({
        type: 'ok',
        text: `Approved ${res.updated_count} observation(s) into the controlled ML training pool.`,
      });
      await loadAll(selectedDatasetId, filterLabel);
    } catch (err) {
      setBanner({ type: 'err', text: err instanceof Error ? err.message : 'Approval failed' });
    } finally {
      setBusy(false);
    }
  };

  const chartData = observations.slice(-50).map((o, idx) => ({
    idx: idx + 1,
    snr_db: o.snr_db,
    stability: o.stability_index,
    jitter: o.sampling_jitter_ms,
    distortion: o.harmonic_distortion,
  }));

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <div className="text-xs font-mono uppercase tracking-widest text-[#57524A]">
            Module 1A • Telemetry Ingestion &amp; Diagnostics
          </div>
          <h2 className="text-2xl font-bold text-[#111111] mt-0.5">Sensor Data Analytics</h2>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <select
            value={selectedDatasetId || ''}
            onChange={(e) => {
              const id = Number(e.target.value);
              setSelectedDatasetId(id);
              loadAll(id, filterLabel);
            }}
            className="aero-input text-xs font-mono"
          >
            {datasets.map((d) => (
              <option key={d.id} value={d.id}>
                {d.name} ({d.row_count} rows)
              </option>
            ))}
          </select>
          <select
            value={filterLabel}
            onChange={(e) => {
              setFilterLabel(e.target.value);
              loadAll(selectedDatasetId, e.target.value);
            }}
            className="aero-input text-xs font-mono"
          >
            <option value="ALL">All Conditions</option>
            <option value="Normal">Normal</option>
            <option value="Signal Interference">Signal Interference</option>
            <option value="Sensor Anomaly">Sensor Anomaly</option>
          </select>
        </div>
      </div>

      {banner && (
        <div
          className={`p-3 rounded-lg border text-xs font-mono flex items-center gap-2 ${
            banner.type === 'ok'
              ? 'bg-emerald-500/10 border-emerald-500/40 text-emerald-200'
              : 'bg-rose-500/10 border-rose-500/40 text-rose-200'
          }`}
        >
          {banner.type === 'ok' ? <CheckCircle2 className="w-4 h-4" /> : <AlertTriangle className="w-4 h-4" />}
          <span>{banner.text}</span>
        </div>
      )}

      {/* KPI Row */}
      <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
        <StatCard label="Mean SNR" value={`${summary.avg_snr_db} dB`} sublabel="Signal-to-noise ratio" accent="cyan" icon={<Radio className="w-4 h-4" />} />
        <StatCard label="Mean Stability Index" value={`${summary.avg_stability_index} / 100`} sublabel={`Packet integrity ${(summary.avg_packet_integrity * 100).toFixed(1)}%`} accent="emerald" />
        <StatCard label="Signal Interference" value={summary.interference_count} sublabel="In current filtered view" accent="amber" />
        <StatCard label="Sensor Anomalies" value={summary.anomaly_count} sublabel={`Avg jitter ${summary.avg_jitter_ms} ms`} accent="rose" />
      </div>

      {/* Manual Entry + Synthetic Generator + CSV Upload */}
      <div className="grid grid-cols-1 xl:grid-cols-3 gap-5">
        {/* Manual Sensor Entry */}
        <form onSubmit={handleManualAnalyze} className="xl:col-span-2 aero-card rounded-xl p-5 space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <h3 className="text-sm font-semibold text-[#111111]">Manual Sensor Observation &amp; Live ML Classification</h3>
              <p className="text-xs text-[#57524A]">Validates bounds, extracts SNR/stability features, and classifies via active model.</p>
            </div>
            <div className="flex items-center gap-1.5">
              <button type="button" onClick={() => applyPreset('normal')} className="px-2 py-1 text-[11px] font-mono rounded bg-emerald-500/15 text-[#111111] border border-emerald-500/30">
                Normal Preset
              </button>
              <button type="button" onClick={() => applyPreset('interference')} className="px-2 py-1 text-[11px] font-mono rounded bg-amber-500/15 text-[#4A463F] border border-amber-500/30">
                Interference
              </button>
              <button type="button" onClick={() => applyPreset('anomaly')} className="px-2 py-1 text-[11px] font-mono rounded bg-rose-500/15 text-[#111111] border border-rose-500/30">
                Anomaly
              </button>
            </div>
          </div>

          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs">
            <label className="space-y-1">
              <span className="text-[#57524A] font-mono">Channel</span>
              <input className="aero-input w-full" value={manual.channel_id} onChange={(e) => setManual({ ...manual, channel_id: e.target.value })} />
            </label>
            <label className="space-y-1">
              <span className="text-[#57524A] font-mono">Amplitude (V)</span>
              <input type="number" step="0.01" className="aero-input w-full" value={manual.signal_amplitude} onChange={(e) => setManual({ ...manual, signal_amplitude: Number(e.target.value) })} />
            </label>
            <label className="space-y-1">
              <span className="text-[#57524A] font-mono">Noise Floor (dB)</span>
              <input type="number" step="0.1" className="aero-input w-full" value={manual.noise_floor_db} onChange={(e) => setManual({ ...manual, noise_floor_db: Number(e.target.value) })} />
            </label>
            <label className="space-y-1">
              <span className="text-[#57524A] font-mono">SNR (dB)</span>
              <input type="number" step="0.1" className="aero-input w-full" value={manual.snr_db} onChange={(e) => setManual({ ...manual, snr_db: Number(e.target.value) })} />
            </label>
            <label className="space-y-1">
              <span className="text-[#57524A] font-mono">Freq Drift (Hz)</span>
              <input type="number" step="0.1" className="aero-input w-full" value={manual.frequency_drift_hz} onChange={(e) => setManual({ ...manual, frequency_drift_hz: Number(e.target.value) })} />
            </label>
            <label className="space-y-1">
              <span className="text-[#57524A] font-mono">Jitter (ms)</span>
              <input type="number" step="0.01" className="aero-input w-full" value={manual.sampling_jitter_ms} onChange={(e) => setManual({ ...manual, sampling_jitter_ms: Number(e.target.value) })} />
            </label>
            <label className="space-y-1">
              <span className="text-[#57524A] font-mono">Harmonic Dist (%)</span>
              <input type="number" step="0.1" className="aero-input w-full" value={manual.harmonic_distortion} onChange={(e) => setManual({ ...manual, harmonic_distortion: Number(e.target.value) })} />
            </label>
            <label className="space-y-1">
              <span className="text-[#57524A] font-mono">Packet Integrity (0-1)</span>
              <input type="number" step="0.01" min="0" max="1" className="aero-input w-full" value={manual.packet_integrity} onChange={(e) => setManual({ ...manual, packet_integrity: Number(e.target.value) })} />
            </label>
          </div>

          <div className="flex flex-wrap items-center justify-between gap-3 pt-1">
            <div className="flex items-center gap-3">
              <select
                className="aero-input text-xs"
                value={manual.condition_label}
                onChange={(e) => setManual({ ...manual, condition_label: e.target.value })}
              >
                <option value="">Unlabeled (Predict Only)</option>
                <option value="Normal">Ground Truth: Normal</option>
                <option value="Signal Interference">Ground Truth: Signal Interference</option>
                <option value="Sensor Anomaly">Ground Truth: Sensor Anomaly</option>
              </select>
              <label className="inline-flex items-center gap-2 text-xs text-[#3D3932]">
                <input
                  type="checkbox"
                  checked={manual.approve_for_training}
                  onChange={(e) => setManual({ ...manual, approve_for_training: e.target.checked })}
                />
                Approve for Training
              </label>
            </div>
            <button
              disabled={busy}
              type="submit"
              className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-gradient-to-r from-cyan-500 to-blue-600 hover:from-cyan-400 hover:to-blue-500 text-slate-950 font-semibold text-xs transition disabled:opacity-50"
            >
              <Play className="w-3.5 h-3.5" />
              Validate &amp; Classify Observation
            </button>
          </div>

          {analysisResult && (
            <div className="rounded-lg bg-[#FAF8F4] border border-cyan-500/35 p-3.5 flex flex-wrap items-center justify-between gap-4">
              <div>
                <div className="text-[11px] font-mono text-[#57524A]">
                  PREDICTION ({analysisResult.model_family} {analysisResult.model_version})
                </div>
                <div className="mt-1 flex items-center gap-2">
                  <StatusBadge status={analysisResult.predicted_label} />
                  <span className="font-mono text-sm font-bold text-[#111111]">
                    {(analysisResult.confidence * 100).toFixed(1)}% confidence
                  </span>
                </div>
              </div>
              <div className="flex flex-wrap gap-3 text-xs font-mono">
                {Object.entries(analysisResult.probabilities).map(([k, v]) => (
                  <div key={k} className="px-2.5 py-1 rounded bg-[#0B1424] border border-[#DDD6C7]">
                    <span className="text-[#57524A]">{k}: </span>
                    <span className="text-[#111111]">{(v * 100).toFixed(1)}%</span>
                  </div>
                ))}
              </div>
            </div>
          )}
        </form>

        {/* Synthetic + CSV Ingestion Stack */}
        <div className="space-y-4">
          <div className="aero-card rounded-xl p-4 space-y-3">
            <div className="flex items-center gap-2 text-sm font-semibold text-[#111111]">
              <Sparkles className="w-4 h-4 text-[#111111]" />
              Synthetic Telemetry Generator
            </div>
            <div className="grid grid-cols-2 gap-2 text-xs">
              <label className="space-y-1">
                <span className="text-[#57524A] font-mono">Row Count</span>
                <input type="number" min={30} max={2000} className="aero-input w-full" value={synthCount} onChange={(e) => setSynthCount(Number(e.target.value))} />
              </label>
              <label className="space-y-1">
                <span className="text-[#57524A] font-mono">Random Seed</span>
                <input type="number" className="aero-input w-full" value={synthSeed} onChange={(e) => setSynthSeed(Number(e.target.value))} />
              </label>
            </div>
            <input
              placeholder="Optional dataset name..."
              className="aero-input w-full text-xs"
              value={synthName}
              onChange={(e) => setSynthName(e.target.value)}
            />
            <button
              disabled={busy}
              onClick={handleGenerate}
              className="w-full py-2 rounded-lg bg-cyan-500/15 hover:bg-cyan-500/25 border border-cyan-500/40 text-xs font-mono text-cyan-200 transition"
            >
              Generate Reproducible Dataset
            </button>
          </div>

          <div className="aero-card rounded-xl p-4 space-y-3">
            <div className="flex items-center gap-2 text-sm font-semibold text-[#111111]">
              <Upload className="w-4 h-4 text-[#111111]" />
              CSV Telemetry Upload &amp; Validation
            </div>
            <input
              type="file"
              accept=".csv"
              onChange={(e) => setCsvFile(e.target.files?.[0] || null)}
              className="block w-full text-xs text-[#3D3932] file:mr-3 file:py-1.5 file:px-3 file:rounded-md file:border-0 file:bg-blue-500/20 file:text-blue-200 file:font-mono"
            />
            <button
              disabled={busy || !csvFile}
              onClick={handleUploadCsv}
              className="w-full py-2 rounded-lg bg-blue-500/15 hover:bg-blue-500/25 border border-blue-500/40 text-xs font-mono text-blue-200 transition disabled:opacity-40"
            >
              Ingest &amp; Clean CSV
            </button>
            {csvReport && (
              <div className="text-[11px] font-mono text-[#3D3932] bg-[#FAF8F4] p-2.5 rounded border border-[#DDD6C7]">
                Cleaned: {String(csvReport.cleaned_rows)} | Imputed: {String(csvReport.missing_values_imputed)} | Flagged: {String(csvReport.out_of_range_flagged)}
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Historical Observation Graphs */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        <div className="aero-card rounded-xl p-5">
          <h3 className="text-sm font-semibold text-[#111111] mb-1">Signal-to-Noise &amp; Stability Telemetry</h3>
          <p className="text-xs text-[#57524A] mb-4">Historical sequence across latest 50 observations</p>
          <div className="h-60">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={chartData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1E2D4A" />
                <XAxis dataKey="idx" tick={{ fill: '#94A3B8', fontSize: 10 }} />
                <YAxis tick={{ fill: '#94A3B8', fontSize: 10 }} />
                <Tooltip contentStyle={{ backgroundColor: '#0B1220', borderColor: '#1E2D4A', fontSize: '12px' }} />
                <Area type="monotone" dataKey="stability" name="Stability Index" stroke="#00D4FF" fill="#00D4FF" fillOpacity={0.18} />
                <Area type="monotone" dataKey="snr_db" name="SNR (dB)" stroke="#10B981" fill="#10B981" fillOpacity={0.12} />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="aero-card rounded-xl p-5">
          <h3 className="text-sm font-semibold text-[#111111] mb-1">Sampling Jitter &amp; Harmonic Distortion</h3>
          <p className="text-xs text-[#57524A] mb-4">Anomaly spikes indicate hardware fault or RF interference</p>
          <div className="h-60">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={chartData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1E2D4A" />
                <XAxis dataKey="idx" tick={{ fill: '#94A3B8', fontSize: 10 }} />
                <YAxis tick={{ fill: '#94A3B8', fontSize: 10 }} />
                <Tooltip contentStyle={{ backgroundColor: '#0B1220', borderColor: '#1E2D4A', fontSize: '12px' }} />
                <Line type="monotone" dataKey="jitter" name="Jitter (ms)" stroke="#F59E0B" dot={false} strokeWidth={2} />
                <Line type="monotone" dataKey="distortion" name="Harmonic Dist (%)" stroke="#EF4444" dot={false} strokeWidth={2} />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Observation Table with Controlled Approval */}
      <div className="aero-card rounded-xl p-5">
        <div className="flex flex-wrap items-center justify-between gap-3 mb-4">
          <div className="flex items-center gap-2">
            <Database className="w-4 h-4 text-[#111111]" />
            <h3 className="text-sm font-semibold text-[#111111]">Validated Observation Log &amp; Training Pool Approval</h3>
          </div>
          <button
            disabled={!selectedIds.length || busy}
            onClick={handleApproveSelected}
            className="px-3 py-1.5 rounded-lg bg-emerald-500/15 border border-emerald-500/40 text-[#111111] text-xs font-mono disabled:opacity-40"
          >
            Approve Selected ({selectedIds.length}) for Training
          </button>
        </div>

        <div className="overflow-x-auto max-h-80">
          <table className="w-full text-xs">
            <thead className="sticky top-0 bg-[#FFFFFF] z-10">
              <tr className="text-left text-[#57524A] border-b border-[#DDD6C7] font-mono">
                <th className="py-2 pr-2">Sel</th>
                <th className="py-2">ID</th>
                <th className="py-2">Channel</th>
                <th className="py-2">SNR (dB)</th>
                <th className="py-2">Jitter (ms)</th>
                <th className="py-2">Stability</th>
                <th className="py-2">Label / Pred</th>
                <th className="py-2">Origin</th>
                <th className="py-2">Approved</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#1E2D4A]/60">
              {observations.slice().reverse().slice(0, 40).map((o) => (
                <tr key={o.id} className="hover:bg-slate-800/30">
                  <td className="py-2 pr-2">
                    <input
                      type="checkbox"
                      checked={selectedIds.includes(o.id)}
                      onChange={(e) =>
                        setSelectedIds((prev) =>
                          e.target.checked ? [...prev, o.id] : prev.filter((x) => x !== o.id)
                        )
                      }
                    />
                  </td>
                  <td className="py-2 font-mono text-[#57524A]">#{o.id}</td>
                  <td className="py-2 font-mono text-[#111111]">{o.channel_id}</td>
                  <td className="py-2 font-mono text-[#111111]">{o.snr_db.toFixed(1)}</td>
                  <td className="py-2 font-mono text-[#3D3932]">{o.sampling_jitter_ms.toFixed(2)}</td>
                  <td className="py-2 font-mono text-[#111111]">{o.stability_index.toFixed(1)}</td>
                  <td className="py-2">
                    <StatusBadge status={o.condition_label || o.predicted_label || 'Unlabeled'} />
                  </td>
                  <td className="py-2">
                    <StatusBadge status={o.source_origin} />
                  </td>
                  <td className="py-2 font-mono text-xs">
                    {o.is_approved_for_training ? (
                      <span className="text-emerald-400">YES</span>
                    ) : (
                      <span className="text-amber-400">NO</span>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
