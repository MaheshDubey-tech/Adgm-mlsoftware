import React, { useEffect, useState } from 'react';
import { Bar, BarChart, CartesianGrid, Legend, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { api } from '../api/client';
import { StatCard } from '../components/StatCard';
import { StatusBadge } from '../components/StatusBadge';

export const StudioValidationCentre: React.FC = () => {
  const [records, setRecords] = useState<Record<string, unknown>[]>([]);
  const [levels, setLevels] = useState<string[]>(['Proposed', 'Simulated', 'Measured', 'Independently validated']);
  const [form, setForm] = useState({
    experiment_id: 'VV-STUDY-001',
    research_objective: 'Verify numerical solver accuracy across nominal load cases',
    mathematical_model: "EI * d²y/dx² = M(x)",
    input_parameters: 'L=1.2m, E=68.9GPa, P=250N',
    reference_source: 'Euler-Bernoulli Closed-Form Theory',
    expected_result: '15.320 mm',
    actual_result: '15.318 mm',
    absolute_error: 0.002,
    relative_error_pct: 0.013,
    uncertainty: '±0.05 mm',
    validation_status: 'Simulated',
    limitations: 'Linear-elastic small-deflection regime only.',
  });

  const [sensInp, setSensInp] = useState({
    length_m: 1.2,
    youngs_modulus_gpa: 68.9,
    tip_load_n: 250,
    modulus_uncertainty_pct: 3.0,
    load_uncertainty_pct: 2.5,
  });
  const [sensRes, setSensRes] = useState<Awaited<ReturnType<typeof api.studioRunSensitivity>> | null>(null);

  const load = () => {
    api.studioListVV().then((r) => {
      setRecords(r.records);
      setLevels(r.evidence_levels);
    });
  };

  useEffect(() => {
    load();
    api.studioRunSensitivity(sensInp).then(setSensRes);
  }, []);

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    const res = await api.studioSaveVV(form);
    setRecords(res.records);
  };

  const handleDelete = async (expId: string) => {
    const res = await api.studioDeleteVV(expId);
    setRecords(res.records);
  };

  const handleSensitivity = async () => {
    const res = await api.studioRunSensitivity(sensInp);
    setSensRes(res);
  };

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold font-serif">F. Verification and Validation (V&amp;V) Centre</h2>
        <p className="text-sm text-[#4A463F] mt-1">
          Evidence-based V&amp;V experiment registry, sensitivity sweeps, and Monte Carlo uncertainty propagation.
        </p>
      </div>

      <form onSubmit={handleSave} className="aero-card rounded-xl p-5 space-y-3 text-xs">
        <h3 className="text-base font-bold font-serif">+ Add or Update Verification &amp; Validation Record</h3>
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
          <label className="space-y-1"><span>Experiment ID</span><input className="aero-input w-full" value={form.experiment_id} onChange={(e) => setForm({ ...form, experiment_id: e.target.value })} required /></label>
          <label className="space-y-1"><span>Validation Status</span>
            <select className="aero-input w-full" value={form.validation_status} onChange={(e) => setForm({ ...form, validation_status: e.target.value })}>
              {levels.map((l) => <option key={l} value={l}>{l}</option>)}
            </select>
          </label>
          <label className="space-y-1"><span>Reference Source</span><input className="aero-input w-full" value={form.reference_source} onChange={(e) => setForm({ ...form, reference_source: e.target.value })} /></label>
          <label className="space-y-1 sm:col-span-2"><span>Research Objective</span><input className="aero-input w-full" value={form.research_objective} onChange={(e) => setForm({ ...form, research_objective: e.target.value })} /></label>
          <label className="space-y-1"><span>Mathematical Model</span><input className="aero-input w-full" value={form.mathematical_model} onChange={(e) => setForm({ ...form, mathematical_model: e.target.value })} /></label>
          <label className="space-y-1"><span>Expected Result</span><input className="aero-input w-full" value={form.expected_result} onChange={(e) => setForm({ ...form, expected_result: e.target.value })} /></label>
          <label className="space-y-1"><span>Actual Result</span><input className="aero-input w-full" value={form.actual_result} onChange={(e) => setForm({ ...form, actual_result: e.target.value })} /></label>
          <label className="space-y-1"><span>Absolute Error</span><input type="number" step="0.0001" className="aero-input w-full" value={form.absolute_error} onChange={(e) => setForm({ ...form, absolute_error: Number(e.target.value) })} /></label>
          <label className="space-y-1"><span>Relative Error (%)</span><input type="number" step="0.001" className="aero-input w-full" value={form.relative_error_pct} onChange={(e) => setForm({ ...form, relative_error_pct: Number(e.target.value) })} /></label>
          <label className="space-y-1"><span>Uncertainty</span><input className="aero-input w-full" value={form.uncertainty} onChange={(e) => setForm({ ...form, uncertainty: e.target.value })} /></label>
          <label className="space-y-1"><span>Limitations</span><input className="aero-input w-full" value={form.limitations} onChange={(e) => setForm({ ...form, limitations: e.target.value })} /></label>
        </div>
        <button type="submit" className="studio-btn-primary">Save V&amp;V Record</button>
      </form>

      {records.length > 0 && (
        <div className="aero-card rounded-xl p-5">
          <h3 className="text-base font-bold font-serif mb-3">Logged V&amp;V Records</h3>
          <div className="overflow-x-auto">
            <table className="w-full text-xs">
              <thead>
                <tr className="text-left text-[#57524A] border-b border-[#DDD6C7]">
                  <th className="pb-2">Exp ID</th>
                  <th className="pb-2">Objective</th>
                  <th className="pb-2">Expected</th>
                  <th className="pb-2">Actual</th>
                  <th className="pb-2">Rel Err (%)</th>
                  <th className="pb-2">Status</th>
                  <th className="pb-2">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#EFECE4]">
                {records.map((r) => (
                  <tr key={String(r.experiment_id)}>
                    <td className="py-2 font-mono font-semibold">{String(r.experiment_id)}</td>
                    <td className="py-2 text-[#4A463F]">{String(r.research_objective)}</td>
                    <td className="py-2 font-mono">{String(r.expected_result)}</td>
                    <td className="py-2 font-mono">{String(r.actual_result)}</td>
                    <td className="py-2 font-mono">{r.relative_error_pct != null ? String(r.relative_error_pct) : 'N/A'}</td>
                    <td className="py-2"><StatusBadge status={String(r.validation_status)} /></td>
                    <td className="py-2">
                      <button onClick={() => handleDelete(String(r.experiment_id))} className="underline text-[#4A463F]">Delete</button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {sensRes && (
        <div className="space-y-4">
          <div className="aero-card rounded-xl p-5 space-y-3 text-xs">
            <h3 className="text-base font-bold font-serif">Sensitivity Sweep &amp; Monte Carlo Uncertainty Quantification</h3>
            <div className="grid grid-cols-2 sm:grid-cols-5 gap-3">
              <label className="space-y-1"><span>Length L (m)</span><input type="number" step="0.1" className="aero-input w-full" value={sensInp.length_m} onChange={(e) => setSensInp({ ...sensInp, length_m: Number(e.target.value) })} /></label>
              <label className="space-y-1"><span>Modulus E (GPa)</span><input type="number" className="aero-input w-full" value={sensInp.youngs_modulus_gpa} onChange={(e) => setSensInp({ ...sensInp, youngs_modulus_gpa: Number(e.target.value) })} /></label>
              <label className="space-y-1"><span>Load P (N)</span><input type="number" className="aero-input w-full" value={sensInp.tip_load_n} onChange={(e) => setSensInp({ ...sensInp, tip_load_n: Number(e.target.value) })} /></label>
              <label className="space-y-1"><span>E Unc (%)</span><input type="number" step="0.5" className="aero-input w-full" value={sensInp.modulus_uncertainty_pct} onChange={(e) => setSensInp({ ...sensInp, modulus_uncertainty_pct: Number(e.target.value) })} /></label>
              <label className="space-y-1"><span>Load Unc (%)</span><input type="number" step="0.5" className="aero-input w-full" value={sensInp.load_uncertainty_pct} onChange={(e) => setSensInp({ ...sensInp, load_uncertainty_pct: Number(e.target.value) })} /></label>
            </div>
            <button onClick={handleSensitivity} className="studio-btn-secondary">Run Sensitivity &amp; Monte Carlo</button>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
            <StatCard label="MC Mean Deflection" value={`${sensRes.mc_mean_mm} mm`} />
            <StatCard label="Std Dev (1σ)" value={`±${sensRes.mc_std_mm} mm`} />
            <StatCard label="95% Confidence Interval" value={`[${sensRes.mc_ci95_low_mm}, ${sensRes.mc_ci95_high_mm}] mm`} />
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
            <div className="aero-card rounded-xl p-5">
              <h3 className="text-base font-bold font-serif mb-3">Sensitivity: Tip Deflection vs Length L</h3>
              <div className="h-56">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={sensRes.sweep}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#E5DEC9" />
                    <XAxis dataKey="length_m" tick={{ fill: '#111111', fontSize: 10 }} />
                    <YAxis tick={{ fill: '#111111', fontSize: 10 }} />
                    <Tooltip contentStyle={{ backgroundColor: '#FFFFFF', borderColor: '#DDD6C7' }} />
                    <Legend />
                    <Line type="monotone" dataKey="analytical_mm" name="Analytical" stroke="#111111" strokeWidth={2} />
                    <Line type="monotone" dataKey="numerical_mm" name="Numerical" stroke="#8E8577" strokeDasharray="4 4" />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            </div>

            <div className="aero-card rounded-xl p-5">
              <h3 className="text-base font-bold font-serif mb-3">Monte Carlo Uncertainty Histogram</h3>
              <div className="h-56">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={sensRes.mc_histogram}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#E5DEC9" />
                    <XAxis dataKey="bin" tick={{ fill: '#111111', fontSize: 9 }} />
                    <YAxis tick={{ fill: '#111111', fontSize: 10 }} />
                    <Tooltip contentStyle={{ backgroundColor: '#FFFFFF', borderColor: '#DDD6C7' }} />
                    <Bar dataKey="count" fill="#111111" />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
