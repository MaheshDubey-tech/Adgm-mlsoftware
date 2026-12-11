import React, { useEffect, useState } from 'react';
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { api } from '../api/client';
import { StatCard } from '../components/StatCard';
import { StatusBadge } from '../components/StatusBadge';

export const StudioOverview: React.FC = () => {
  const [data, setData] = useState<Awaited<ReturnType<typeof api.studioOverview>> | null>(null);
  const [code, setCode] = useState('ADGM-EXP-003');
  const [mod, setMod] = useState('Independent ML Benchmark');
  const [level, setLevel] = useState('Proposed');
  const [title, setTitle] = useState('Controlled computational study');
  const [notes, setNotes] = useState('Defined parameter envelope and reference criteria.');
  const [msg, setMsg] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = () => {
    setError(null);
    api
      .studioOverview()
      .then(setData)
      .catch((err) => setError(err instanceof Error ? err.message : 'Unable to reach Studio API'));
  };

  useEffect(() => {
    load();
  }, []);

  const handleAdd = async (e: React.FormEvent) => {
    e.preventDefault();
    await api.studioCreateExperiment({ experiment_code: code, module: mod, title, evidence_level: level, notes });
    setMsg(`Saved ${code} [${level}]`);
    load();
  };

  const handleDelete = async (id: number) => {
    await api.studioDeleteExperiment(id);
    load();
  };

  if (error) {
    return (
      <div className="aero-card rounded-xl p-6 space-y-3">
        <div className="text-sm font-semibold text-[#111111]">Could not load Research Overview</div>
        <div className="text-xs font-mono text-[#4A463F]">{error}</div>
        <button onClick={load} className="studio-btn-primary">Retry</button>
      </div>
    );
  }

  if (!data) return <div className="aero-card rounded-xl p-6 text-sm text-[#4A463F]">Loading Research Overview...</div>;

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold font-serif text-[#111111]">A. Research Overview</h2>
        <p className="text-sm text-[#4A463F] mt-1">
          Research pathway command centre tracking module progress, measured benchmarks, simulated engineering studies, and evidence classification.
        </p>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
        <StatCard
          label="Completed Executions"
          value={data.counts.completed_executions}
          sublabel={`${data.counts.ml_runs} ML • ${data.counts.perf_runs} Perf • ${data.counts.sim_runs} Sims`}
        />
        <StatCard
          label="Pending Validation"
          value={data.counts.pending_validation}
          sublabel={`${data.counts.independently_validated} Independently validated`}
        />
        <StatCard label="Registered Datasets" value={data.counts.datasets} sublabel="Provenance tracked in SQLite" />
        <StatCard
          label="Latest ML Benchmark"
          value={
            data.latest_ml.length
              ? `${(Number(data.latest_ml[0].accuracy) * 100).toFixed(2)}%`
              : 'No runs yet'
          }
          sublabel={data.latest_ml.length ? String(data.latest_ml[0].model_name) : 'Run ML Benchmark Lab'}
        />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        <div className="aero-card rounded-xl p-5">
          <h3 className="text-base font-bold font-serif mb-3">Evidence Classification Standard</h3>
          <div className="space-y-2.5 text-sm">
            {data.evidence_levels.map((lvl) => (
              <div key={lvl} className="flex items-start gap-2.5">
                <StatusBadge status={lvl} />
                <span className="text-xs text-[#4A463F] leading-relaxed">{data.evidence_descriptions[lvl]}</span>
              </div>
            ))}
          </div>
          <p className="mt-3 text-[11px] text-[#57524A] border-t border-[#DDD6C7] pt-2">
            Governance Rule: A Proposed objective is never automatically promoted to Independently validated.
          </p>
        </div>

        <div className="aero-card rounded-xl p-5">
          <h3 className="text-base font-bold font-serif mb-3">Stored Records by Evidence Classification</h3>
          <div className="h-52">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data.evidence_breakdown}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E5DEC9" />
                <XAxis dataKey="level" tick={{ fill: '#111111', fontSize: 11 }} />
                <YAxis tick={{ fill: '#111111', fontSize: 11 }} allowDecimals={false} />
                <Tooltip contentStyle={{ backgroundColor: '#FFFFFF', borderColor: '#DDD6C7', color: '#111111', fontSize: '12px' }} />
                <Bar dataKey="count" fill="#111111" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Add Experiment Form */}
      <form onSubmit={handleAdd} className="aero-card rounded-xl p-5 space-y-4">
        <div className="flex items-center justify-between">
          <h3 className="text-base font-bold font-serif">+ Add New Experiment Objective or Research Note</h3>
          {msg && <span className="text-xs font-mono bg-[#EFECE4] px-2.5 py-1 rounded border border-[#C9C0B0]">{msg}</span>}
        </div>
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 text-xs">
          <label className="space-y-1">
            <span className="font-semibold text-[#4A463F]">Experiment Code</span>
            <input className="aero-input w-full" value={code} onChange={(e) => setCode(e.target.value)} required />
          </label>
          <label className="space-y-1">
            <span className="font-semibold text-[#4A463F]">Module</span>
            <select className="aero-input w-full" value={mod} onChange={(e) => setMod(e.target.value)}>
              <option>Independent ML Benchmark</option>
              <option>Embedded Feasibility</option>
              <option>Engineering Simulation</option>
              <option>Signal Quality</option>
              <option>V&V</option>
            </select>
          </label>
          <label className="space-y-1">
            <span className="font-semibold text-[#4A463F]">Initial Evidence Level</span>
            <select className="aero-input w-full" value={level} onChange={(e) => setLevel(e.target.value)}>
              <option>Proposed</option>
              <option>Simulated</option>
              <option>Measured</option>
            </select>
          </label>
          <label className="space-y-1 sm:col-span-2">
            <span className="font-semibold text-[#4A463F]">Research Title</span>
            <input className="aero-input w-full" value={title} onChange={(e) => setTitle(e.target.value)} required />
          </label>
          <label className="space-y-1">
            <span className="font-semibold text-[#4A463F]">Notes</span>
            <input className="aero-input w-full" value={notes} onChange={(e) => setNotes(e.target.value)} />
          </label>
        </div>
        <button type="submit" className="studio-btn-primary">Save Experiment</button>
      </form>

      {/* Experiment Table */}
      <div className="aero-card rounded-xl p-5">
        <h3 className="text-base font-bold font-serif mb-3">Experiment Registry</h3>
        <div className="overflow-x-auto">
          <table className="w-full text-xs">
            <thead>
              <tr className="text-left text-[#57524A] border-b border-[#DDD6C7]">
                <th className="pb-2">Code</th>
                <th className="pb-2">Module</th>
                <th className="pb-2">Title</th>
                <th className="pb-2">Evidence</th>
                <th className="pb-2">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#EFECE4]">
              {data.experiments.map((exp) => (
                <tr key={exp.id}>
                  <td className="py-2.5 font-mono font-semibold">{exp.experiment_code}</td>
                  <td className="py-2.5">{exp.module}</td>
                  <td className="py-2.5 text-[#4A463F]">{exp.title}</td>
                  <td className="py-2.5"><StatusBadge status={exp.evidence_level} /></td>
                  <td className="py-2.5">
                    <button onClick={() => handleDelete(exp.id)} className="text-xs underline text-[#4A463F] hover:text-[#111111]">
                      Delete
                    </button>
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
