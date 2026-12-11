import React, { useEffect, useState } from 'react';
import {
  Activity,
  CheckCircle2,
  Cpu,
  Database,
  Radio,
  RefreshCw,
  TrendingUp,
  Wind,
} from 'lucide-react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { api } from '../api/client';
import { OverviewResponse, PageId } from '../types';
import { StatCard } from '../components/StatCard';
import { StatusBadge } from '../components/StatusBadge';

interface CommandOverviewProps {
  onNavigate: (page: PageId) => void;
}

export const CommandOverview: React.FC<CommandOverviewProps> = ({ onNavigate }) => {
  const [data, setData] = useState<OverviewResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await api.getOverview();
      setData(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load command overview');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  if (loading && !data) {
    return <div className="p-8 text-slate-400 font-mono text-sm">Loading ADGM Command Overview...</div>;
  }

  if (error || !data) {
    return (
      <div className="p-6 aero-card rounded-xl border-rose-500/40 text-rose-300">
        Error: {error || 'Unavailable'}
      </div>
    );
  }

  const sensorModel = data.active_models.sensor;
  const aeroModel = data.active_models.aerodynamic;

  const breakdownChartData = Object.entries(data.sensor_health.breakdown).map(([name, count]) => ({
    name,
    count,
  }));

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <div className="text-xs font-mono uppercase tracking-widest text-cyan-400">
            Command &amp; Telemetry Center
          </div>
          <h2 className="text-2xl font-bold text-white mt-0.5">Command Overview</h2>
        </div>
        <div className="flex items-center gap-3">
          <StatusBadge status={`TRAINING: ${data.training_status}`} />
          <button
            onClick={load}
            className="inline-flex items-center gap-2 px-3 py-1.5 rounded-lg bg-[#0F1B31] border border-[#1E2D4A] hover:border-cyan-400/50 text-xs font-mono text-slate-200 transition"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} />
            Refresh Telemetry
          </button>
        </div>
      </div>

      {/* Top KPI Grid */}
      <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
        <StatCard
          label="Active ML Models"
          value={data.counts.total_models}
          sublabel={`Sensor ${sensorModel?.version_tag || 'N/A'} | Aero ${aeroModel?.version_tag || 'N/A'}`}
          accent="cyan"
          icon={<Cpu className="w-4 h-4" />}
        />
        <StatCard
          label="Dataset Records"
          value={data.counts.total_records.toLocaleString()}
          sublabel={`${data.counts.sensor_observations} sensor • ${data.counts.aero_observations} aero (${data.counts.total_datasets} sets)`}
          accent="blue"
          icon={<Database className="w-4 h-4" />}
        />
        <StatCard
          label="Sensor Classifier Acc."
          value={sensorModel?.accuracy != null ? `${(sensorModel.accuracy * 100).toFixed(2)}%` : 'N/A'}
          sublabel={sensorModel ? `${sensorModel.model_family} (F1 ${((sensorModel.f1_weighted || 0) * 100).toFixed(1)}%)` : 'No model'}
          accent="emerald"
          icon={<Radio className="w-4 h-4" />}
        />
        <StatCard
          label="Aero Regression R²"
          value={aeroModel?.r2 != null ? aeroModel.r2.toFixed(4) : 'N/A'}
          sublabel={aeroModel ? `${aeroModel.model_family} (MAE ${aeroModel.mae?.toFixed(5)})` : 'No model'}
          accent="amber"
          icon={<Wind className="w-4 h-4" />}
        />
      </div>

      {/* Active Models + Sensor Health */}
      <div className="grid grid-cols-1 xl:grid-cols-3 gap-5">
        <div className="xl:col-span-2 grid grid-cols-1 md:grid-cols-2 gap-5">
          {/* Sensor Active Model */}
          <div className="aero-card rounded-xl p-5 flex flex-col justify-between">
            <div>
              <div className="flex items-center justify-between">
                <span className="text-xs font-mono uppercase tracking-wider text-cyan-300">
                  Active Sensor Intelligence Model
                </span>
                <StatusBadge status="ACTIVE" />
              </div>
              {sensorModel ? (
                <div className="mt-3 space-y-2.5">
                  <div className="flex items-baseline justify-between">
                    <span className="text-lg font-bold text-white">{sensorModel.model_family}</span>
                    <span className="font-mono text-sm text-cyan-300">{sensorModel.version_tag}</span>
                  </div>
                  <div className="text-xs text-slate-400">
                    Dataset: <span className="text-slate-200">{sensorModel.dataset_name}</span>
                  </div>
                  <div className="grid grid-cols-3 gap-2 pt-2">
                    <div className="bg-[#070D19] rounded-lg p-2.5 border border-[#1E2D4A]">
                      <div className="text-[10px] font-mono text-slate-400">ACCURACY</div>
                      <div className="text-sm font-mono font-bold text-emerald-300">
                        {((sensorModel.accuracy || 0) * 100).toFixed(2)}%
                      </div>
                    </div>
                    <div className="bg-[#070D19] rounded-lg p-2.5 border border-[#1E2D4A]">
                      <div className="text-[10px] font-mono text-slate-400">F1 SCORE</div>
                      <div className="text-sm font-mono font-bold text-cyan-300">
                        {((sensorModel.f1_weighted || 0) * 100).toFixed(2)}%
                      </div>
                    </div>
                    <div className="bg-[#070D19] rounded-lg p-2.5 border border-[#1E2D4A]">
                      <div className="text-[10px] font-mono text-slate-400">TRAIN TIME</div>
                      <div className="text-sm font-mono font-bold text-slate-200">
                        {sensorModel.training_time_ms.toFixed(0)} ms
                      </div>
                    </div>
                  </div>
                </div>
              ) : (
                <p className="mt-4 text-sm text-slate-400">No sensor model trained yet.</p>
              )}
            </div>
            <button
              onClick={() => onNavigate('sensors')}
              className="mt-4 w-full py-2 rounded-lg bg-cyan-500/10 hover:bg-cyan-500/20 border border-cyan-500/30 text-xs font-mono text-cyan-200 transition"
            >
              Open Sensor Data Analytics →
            </button>
          </div>

          {/* Aerodynamic Active Model */}
          <div className="aero-card rounded-xl p-5 flex flex-col justify-between">
            <div>
              <div className="flex items-center justify-between">
                <span className="text-xs font-mono uppercase tracking-wider text-blue-300">
                  Active Aerodynamic Research Model
                </span>
                <StatusBadge status="ACTIVE" />
              </div>
              {aeroModel ? (
                <div className="mt-3 space-y-2.5">
                  <div className="flex items-baseline justify-between">
                    <span className="text-lg font-bold text-white">{aeroModel.model_family}</span>
                    <span className="font-mono text-sm text-blue-300">{aeroModel.version_tag}</span>
                  </div>
                  <div className="text-xs text-slate-400">
                    Target: <span className="text-slate-200 font-mono">{aeroModel.target_column}</span> • {aeroModel.dataset_name}
                  </div>
                  <div className="grid grid-cols-3 gap-2 pt-2">
                    <div className="bg-[#070D19] rounded-lg p-2.5 border border-[#1E2D4A]">
                      <div className="text-[10px] font-mono text-slate-400">R² SCORE</div>
                      <div className="text-sm font-mono font-bold text-emerald-300">
                        {aeroModel.r2?.toFixed(4)}
                      </div>
                    </div>
                    <div className="bg-[#070D19] rounded-lg p-2.5 border border-[#1E2D4A]">
                      <div className="text-[10px] font-mono text-slate-400">MAE</div>
                      <div className="text-sm font-mono font-bold text-cyan-300">
                        {aeroModel.mae?.toFixed(5)}
                      </div>
                    </div>
                    <div className="bg-[#070D19] rounded-lg p-2.5 border border-[#1E2D4A]">
                      <div className="text-[10px] font-mono text-slate-400">RMSE</div>
                      <div className="text-sm font-mono font-bold text-slate-200">
                        {aeroModel.rmse?.toFixed(5)}
                      </div>
                    </div>
                  </div>
                </div>
              ) : (
                <p className="mt-4 text-sm text-slate-400">No aerodynamic model trained yet.</p>
              )}
            </div>
            <button
              onClick={() => onNavigate('aero')}
              className="mt-4 w-full py-2 rounded-lg bg-blue-500/10 hover:bg-blue-500/20 border border-blue-500/30 text-xs font-mono text-blue-200 transition"
            >
              Open Aerodynamic Research Lab →
            </button>
          </div>
        </div>

        {/* Sensor Status Breakdown */}
        <div className="aero-card rounded-xl p-5">
          <div className="flex items-center justify-between mb-3">
            <span className="text-xs font-mono uppercase tracking-wider text-slate-400">
              Sensor Condition Status
            </span>
            <span className="text-xs font-mono text-emerald-300">
              SNR {data.sensor_health.avg_snr_db} dB
            </span>
          </div>
          <div className="h-44">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={breakdownChartData} margin={{ top: 6, right: 8, left: -16, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1E2D4A" />
                <XAxis dataKey="name" tick={{ fill: '#94A3B8', fontSize: 10 }} />
                <YAxis tick={{ fill: '#94A3B8', fontSize: 10 }} />
                <Tooltip
                  contentStyle={{ backgroundColor: '#0B1220', borderColor: '#1E2D4A', color: '#F1F5F9', fontSize: '12px' }}
                />
                <Bar dataKey="count" fill="#00D4FF" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
          <div className="mt-3 flex items-center justify-between text-xs text-slate-400 border-t border-[#1E2D4A] pt-3">
            <span>Mean Stability Index</span>
            <span className="font-mono font-bold text-cyan-300">
              {data.sensor_health.avg_stability_index.toFixed(1)} / 100
            </span>
          </div>
        </div>
      </div>

      {/* Recent Experiments & System Activity */}
      <div className="grid grid-cols-1 xl:grid-cols-2 gap-5">
        {/* Recent Experiments */}
        <div className="aero-card rounded-xl p-5">
          <div className="flex items-center justify-between mb-4">
            <div className="flex items-center gap-2">
              <TrendingUp className="w-4 h-4 text-cyan-300" />
              <h3 className="text-sm font-semibold text-white">Recent ML Experiments</h3>
            </div>
            <button
              onClick={() => onNavigate('studio-ml')}
              className="text-xs font-mono text-cyan-300 hover:underline"
            >
              Train New Version →
            </button>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-xs">
              <thead>
                <tr className="text-left text-slate-400 border-b border-[#1E2D4A] font-mono">
                  <th className="pb-2">Version</th>
                  <th className="pb-2">Domain</th>
                  <th className="pb-2">Family</th>
                  <th className="pb-2">Held-Out Metric</th>
                  <th className="pb-2">Dataset</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#1E2D4A]/60">
                {data.recent_experiments.map((exp) => (
                  <tr key={exp.id} className="hover:bg-slate-800/30">
                    <td className="py-2.5 font-mono text-cyan-300">
                      {exp.version_tag} {exp.is_active && <span className="text-emerald-400">*</span>}
                    </td>
                    <td className="py-2.5 capitalize text-slate-300">{exp.domain}</td>
                    <td className="py-2.5 text-slate-200">{exp.model_family}</td>
                    <td className="py-2.5 font-mono text-emerald-300">
                      {exp.domain === 'sensor'
                        ? `Acc ${((exp.accuracy || 0) * 100).toFixed(2)}%`
                        : `R² ${exp.r2?.toFixed(4)}`}
                    </td>
                    <td className="py-2.5 text-slate-400">{exp.total_dataset_size} rows</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

        {/* System Activity */}
        <div className="aero-card rounded-xl p-5">
          <div className="flex items-center justify-between mb-4">
            <div className="flex items-center gap-2">
              <Activity className="w-4 h-4 text-emerald-400" />
              <h3 className="text-sm font-semibold text-white">System Activity Stream</h3>
            </div>
            <span className="text-[11px] font-mono text-slate-400">Persisted Audit Trail</span>
          </div>
          <div className="space-y-2.5 max-h-72 overflow-y-auto pr-1">
            {data.activity_logs.map((log) => (
              <div
                key={log.id}
                className="rounded-lg bg-[#070D19] border border-[#1E2D4A] p-3 flex items-start justify-between gap-3"
              >
                <div className="min-w-0">
                  <div className="flex items-center gap-2">
                    <CheckCircle2 className="w-3.5 h-3.5 text-cyan-400 shrink-0" />
                    <span className="text-xs font-semibold text-slate-100 truncate">{log.title}</span>
                  </div>
                  {log.details && (
                    <p className="mt-1 text-[11px] text-slate-400 font-mono truncate">{log.details}</p>
                  )}
                </div>
                <StatusBadge status={log.category} />
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
};
