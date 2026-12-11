import React, { useEffect, useState } from 'react';
import { Bar, BarChart, CartesianGrid, Legend, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { api } from '../api/client';
import { StatCard } from '../components/StatCard';
import { StatusBadge } from '../components/StatusBadge';

export const StudioEmbeddedPerf: React.FC = () => {
  const [info, setInfo] = useState<Awaited<ReturnType<typeof api.studioPerfInfo>> | null>(null);
  const [selectedIdx, setSelectedIdx] = useState(0);
  const [iterations, setIterations] = useState(200);
  const [latest, setLatest] = useState<Awaited<ReturnType<typeof api.studioRunPerf>>['result'] | null>(null);
  const [busy, setBusy] = useState(false);

  const load = () => {
    api.studioPerfInfo().then(setInfo).catch(() => {});
  };

  useEffect(() => {
    load();
  }, []);

  const handleRun = async () => {
    if (!info?.available_models.length) return;
    const m = info.available_models[selectedIdx];
    setBusy(true);
    try {
      const res = await api.studioRunPerf({
        model_file_path: m.model_file_path,
        model_name: m.model_name,
        dataset_name: m.dataset_name,
        iterations,
      });
      setLatest(res.result);
      load();
    } finally {
      setBusy(false);
    }
  };

  if (!info) return <div className="p-6 text-sm text-[#4A463F]">Loading Compute Profiler...</div>;

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold font-serif">C. Embedded Performance Lab (Host Proxy Profiler)</h2>
        <p className="text-sm text-[#4A463F] mt-1">
          Measures local server CPU inference latency, memory, and artifact size. Host CPU measurements do not represent STM32H7 or bare-metal MCU hardware.
        </p>
      </div>

      <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
        <StatCard label="Architecture" value={String(info.hardware.machine || 'N/A')} sublabel={String(info.hardware.os || '')} />
        <StatCard label="CPU Cores" value={`${info.hardware.physical_cores} / ${info.hardware.logical_cores}`} sublabel="Physical / Logical" />
        <StatCard label="Total RAM" value={`${info.hardware.total_ram_gb} GB`} sublabel={`Python ${info.hardware.python_version}`} />
        <StatCard label="Saved Models" value={info.available_models.length} sublabel="Ready for local profiling" />
      </div>

      <div className="aero-card rounded-xl p-5 space-y-4">
        {info.available_models.length === 0 ? (
          <p className="text-sm text-[#4A463F]">No trained model artifacts yet. Run a benchmark in <strong>B. Independent ML Benchmark Lab</strong> first.</p>
        ) : (
          <>
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4 text-xs">
              <label className="space-y-1 md:col-span-2">
                <span className="font-semibold text-[#4A463F]">Select Trained Model Artifact</span>
                <select className="aero-input w-full" value={selectedIdx} onChange={(e) => setSelectedIdx(Number(e.target.value))}>
                  {info.available_models.map((m, idx) => (
                    <option key={idx} value={idx}>
                      {String(m.experiment_code)} — {String(m.model_name)} ({String(m.dataset_name)})
                    </option>
                  ))}
                </select>
              </label>
              <label className="space-y-1">
                <span className="font-semibold text-[#4A463F]">Iterations</span>
                <input type="number" min={50} max={1500} step={50} className="aero-input w-full" value={iterations} onChange={(e) => setIterations(Number(e.target.value))} />
              </label>
            </div>
            <button disabled={busy} onClick={handleRun} className="studio-btn-primary">
              {busy ? 'Profiling Host CPU...' : 'Start Benchmark'}
            </button>
          </>
        )}
      </div>

      {latest && (
        <div className="aero-card rounded-xl p-5 space-y-4">
          <div className="flex items-center justify-between">
            <h3 className="text-base font-bold font-serif">Host CPU Benchmark Output</h3>
            <StatusBadge status="Measured" />
          </div>
          <div className="grid grid-cols-2 sm:grid-cols-6 gap-3 text-xs font-mono">
            <div className="p-3 bg-[#FAF8F4] rounded border border-[#DDD6C7]"><div className="text-[#57524A]">MEDIAN</div><div className="font-bold">{latest.median_latency_ms} ms</div></div>
            <div className="p-3 bg-[#FAF8F4] rounded border border-[#DDD6C7]"><div className="text-[#57524A]">P95</div><div className="font-bold">{latest.p95_latency_ms} ms</div></div>
            <div className="p-3 bg-[#FAF8F4] rounded border border-[#DDD6C7]"><div className="text-[#57524A]">THROUGHPUT</div><div className="font-bold">{latest.throughput_sps} /s</div></div>
            <div className="p-3 bg-[#FAF8F4] rounded border border-[#DDD6C7]"><div className="text-[#57524A]">CV %</div><div className="font-bold">{latest.cv_percent}%</div></div>
            <div className="p-3 bg-[#FAF8F4] rounded border border-[#DDD6C7]"><div className="text-[#57524A]">RSS MEM</div><div className="font-bold">{latest.process_memory_mb} MB</div></div>
            <div className="p-3 bg-[#FAF8F4] rounded border border-[#DDD6C7]"><div className="text-[#57524A]">MODEL SIZE</div><div className="font-bold">{latest.model_size_kb} KB</div></div>
          </div>
          <div className="h-56">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={latest.trace}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E5DEC9" />
                <XAxis dataKey="iter" tick={{ fill: '#111111', fontSize: 10 }} />
                <YAxis tick={{ fill: '#111111', fontSize: 10 }} />
                <Tooltip contentStyle={{ backgroundColor: '#FFFFFF', borderColor: '#DDD6C7' }} />
                <Line type="monotone" dataKey="latency_ms" name="Latency (ms)" stroke="#111111" dot={false} />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>
      )}

      {info.history.length > 0 && (
        <div className="aero-card rounded-xl p-5 space-y-4">
          <h3 className="text-base font-bold font-serif">Benchmark History &amp; Model Comparison</h3>
          <div className="h-52">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={info.history.slice(0, 8)}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E5DEC9" />
                <XAxis dataKey="model_name" tick={{ fill: '#111111', fontSize: 10 }} />
                <YAxis tick={{ fill: '#111111', fontSize: 10 }} />
                <Tooltip contentStyle={{ backgroundColor: '#FFFFFF', borderColor: '#DDD6C7' }} />
                <Legend />
                <Bar dataKey="median_latency_ms" name="Median (ms)" fill="#111111" />
                <Bar dataKey="p95_latency_ms" name="P95 (ms)" fill="#8E8577" />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      )}
    </div>
  );
};
