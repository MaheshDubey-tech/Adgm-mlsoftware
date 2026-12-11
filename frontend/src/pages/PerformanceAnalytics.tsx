import React, { useEffect, useState } from 'react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { api } from '../api/client';
import { ConfusionMatrix } from '../components/ConfusionMatrix';
import { StatusBadge } from '../components/StatusBadge';

export const PerformanceAnalytics: React.FC = () => {
  const [data, setData] = useState<Awaited<ReturnType<typeof api.getPerformanceAnalytics>> | null>(null);
  const [selectedSensorIdx, setSelectedSensorIdx] = useState(0);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api
      .getPerformanceAnalytics()
      .then((res) => setData(res))
      .finally(() => setLoading(false));
  }, []);

  if (loading) {
    return <div className="p-8 text-slate-400 font-mono text-sm">Loading Performance Analytics...</div>;
  }

  if (!data) {
    return <div className="p-8 text-rose-300">Unable to load performance analytics.</div>;
  }

  const chosenSensorModel = data.sensor_models_full[selectedSensorIdx];

  return (
    <div className="space-y-6">
      <div>
        <div className="text-xs font-mono uppercase tracking-widest text-cyan-400">
          Stored Model Benchmarks &amp; Dataset Distributions
        </div>
        <h2 className="text-2xl font-bold text-white mt-0.5">Performance Analytics</h2>
      </div>

      {/* Classification Accuracy & Precision/Recall History */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        <div className="aero-card rounded-xl p-5">
          <h3 className="text-sm font-semibold text-white mb-1">Sensor Classification Accuracy &amp; F1 History (%)</h3>
          <p className="text-xs text-slate-400 mb-4">Held-out test metrics across stored model versions</p>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={data.sensor_history}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1E2D4A" />
                <XAxis dataKey="label" tick={{ fill: '#94A3B8', fontSize: 10 }} />
                <YAxis domain={[50, 100]} tick={{ fill: '#94A3B8', fontSize: 10 }} />
                <Tooltip contentStyle={{ backgroundColor: '#0B1220', borderColor: '#1E2D4A', fontSize: '12px' }} />
                <Legend wrapperStyle={{ fontSize: '11px' }} />
                <Line type="monotone" dataKey="accuracy" name="Accuracy (%)" stroke="#10B981" strokeWidth={2.5} />
                <Line type="monotone" dataKey="precision" name="Precision (%)" stroke="#00D4FF" strokeWidth={2} />
                <Line type="monotone" dataKey="recall" name="Recall (%)" stroke="#3B82F6" strokeWidth={2} />
                <Line type="monotone" dataKey="f1" name="F1 Score (%)" stroke="#F59E0B" strokeWidth={2} />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Regression R² / MAE / RMSE */}
        <div className="aero-card rounded-xl p-5">
          <h3 className="text-sm font-semibold text-white mb-1">Aerodynamic Regression Performance (MAE &amp; RMSE)</h3>
          <p className="text-xs text-slate-400 mb-4">Lower error indicates stronger drag prediction fidelity</p>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data.aero_history}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1E2D4A" />
                <XAxis dataKey="label" tick={{ fill: '#94A3B8', fontSize: 10 }} />
                <YAxis tick={{ fill: '#94A3B8', fontSize: 10 }} />
                <Tooltip contentStyle={{ backgroundColor: '#0B1220', borderColor: '#1E2D4A', fontSize: '12px' }} />
                <Legend wrapperStyle={{ fontSize: '11px' }} />
                <Bar dataKey="mae" name="MAE" fill="#00D4FF" radius={[4, 4, 0, 0]} />
                <Bar dataKey="rmse" name="RMSE" fill="#F59E0B" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Confusion Matrix Inspector + Model Comparison Table */}
      <div className="grid grid-cols-1 xl:grid-cols-2 gap-5">
        <div className="aero-card rounded-xl p-5 space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <h3 className="text-sm font-semibold text-white">Confusion Matrix Inspector</h3>
              <p className="text-xs text-slate-400">Select any trained Sensor Intelligence version</p>
            </div>
            <select
              className="aero-input text-xs font-mono"
              value={selectedSensorIdx}
              onChange={(e) => setSelectedSensorIdx(Number(e.target.value))}
            >
              {data.sensor_models_full.map((m, idx) => (
                <option key={m.id} value={idx}>
                  {m.version_tag} — {m.model_family} ({((m.accuracy || 0) * 100).toFixed(1)}%)
                </option>
              ))}
            </select>
          </div>

          {chosenSensorModel?.confusion_matrix && chosenSensorModel.class_labels ? (
            <ConfusionMatrix
              matrix={chosenSensorModel.confusion_matrix}
              labels={chosenSensorModel.class_labels}
              title={`${chosenSensorModel.version_tag} (${chosenSensorModel.model_family})`}
            />
          ) : (
            <p className="text-xs text-slate-400">No confusion matrix stored.</p>
          )}
        </div>

        {/* Model Comparison Summary */}
        <div className="aero-card rounded-xl p-5">
          <h3 className="text-sm font-semibold text-white mb-3">All Trained Models Comparison</h3>
          <div className="overflow-x-auto max-h-72">
            <table className="w-full text-xs">
              <thead>
                <tr className="text-left text-slate-400 border-b border-[#1E2D4A] font-mono">
                  <th className="pb-2">Domain</th>
                  <th className="pb-2">Ver</th>
                  <th className="pb-2">Family</th>
                  <th className="pb-2">Metrics</th>
                  <th className="pb-2">Size</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#1E2D4A]/60">
                {[...data.sensor_models_full, ...data.aero_models_full].map((m) => (
                  <tr key={m.id}>
                    <td className="py-2 capitalize text-slate-300">{m.domain}</td>
                    <td className="py-2 font-mono text-cyan-300">{m.version_tag}</td>
                    <td className="py-2 text-slate-200">{m.model_family}</td>
                    <td className="py-2 font-mono text-emerald-300">
                      {m.domain === 'sensor'
                        ? `Acc ${((m.accuracy || 0) * 100).toFixed(1)}% / F1 ${((m.f1_weighted || 0) * 100).toFixed(1)}%`
                        : `R² ${m.r2?.toFixed(4)} / MAE ${m.mae?.toFixed(4)}`}
                    </td>
                    <td className="py-2 font-mono text-slate-400">
                      {m.total_dataset_size} <StatusBadge status={m.is_active ? 'ACTIVE' : 'ARCHIVED'} />
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>

      {/* Training Data Distributions */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        <div className="aero-card rounded-xl p-5">
          <h3 className="text-sm font-semibold text-white mb-1">Sensor Training-Data Distribution</h3>
          <p className="text-xs text-slate-400 mb-4">Synthetic vs Experimental/Manual records by condition class</p>
          <div className="h-60">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data.distributions.sensor_classes}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1E2D4A" />
                <XAxis dataKey="label" tick={{ fill: '#94A3B8', fontSize: 10 }} />
                <YAxis tick={{ fill: '#94A3B8', fontSize: 10 }} />
                <Tooltip contentStyle={{ backgroundColor: '#0B1220', borderColor: '#1E2D4A', fontSize: '12px' }} />
                <Legend wrapperStyle={{ fontSize: '11px' }} />
                <Bar dataKey="synthetic" stackId="a" name="Synthetic" fill="#00D4FF" />
                <Bar dataKey="experimental" stackId="a" name="Experimental / Manual" fill="#10B981" />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="aero-card rounded-xl p-5">
          <h3 className="text-sm font-semibold text-white mb-1">Aerodynamic Flow-Regime Distribution</h3>
          <p className="text-xs text-slate-400 mb-4">Stored observations across Laminar, Transitional &amp; Turbulent regimes</p>
          <div className="h-60">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data.distributions.aero_regimes}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1E2D4A" />
                <XAxis dataKey="regime" tick={{ fill: '#94A3B8', fontSize: 10 }} />
                <YAxis tick={{ fill: '#94A3B8', fontSize: 10 }} />
                <Tooltip contentStyle={{ backgroundColor: '#0B1220', borderColor: '#1E2D4A', fontSize: '12px' }} />
                <Legend wrapperStyle={{ fontSize: '11px' }} />
                <Bar dataKey="synthetic" stackId="a" name="Synthetic" fill="#3B82F6" />
                <Bar dataKey="experimental" stackId="a" name="Experimental / Manual" fill="#F59E0B" />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>
    </div>
  );
};
