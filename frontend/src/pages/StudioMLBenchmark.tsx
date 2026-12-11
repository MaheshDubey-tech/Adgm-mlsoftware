import React, { useEffect, useState } from 'react';
import { Bar, BarChart, CartesianGrid, Legend, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { api } from '../api/client';
import { ConfusionMatrix } from '../components/ConfusionMatrix';
import { StatCard } from '../components/StatCard';
import { StatusBadge } from '../components/StatusBadge';

export const StudioMLBenchmark: React.FC = () => {
  const [choice, setChoice] = useState('Wine Recognition (UCI Public)');
  const [dsData, setDsData] = useState<Awaited<ReturnType<typeof api.studioMlDatasets>> | null>(null);
  const [modelName, setModelName] = useState('Logistic Regression');
  const [testSize, setTestSize] = useState(0.25);
  const [seed, setSeed] = useState(42);
  const [epochs, setEpochs] = useState(80);
  const [results, setResults] = useState<Awaited<ReturnType<typeof api.studioRunMl>>['results']>([]);
  const [busy, setBusy] = useState(false);

  const [csvFile, setCsvFile] = useState<File | null>(null);
  const [csvTarget, setCsvTarget] = useState('target_class');

  const loadDataset = async (c = choice) => {
    const res = await api.studioMlDatasets(c);
    setDsData(res);
  };

  useEffect(() => {
    loadDataset(choice);
  }, [choice]);

  const handleRun = async (runAll = false) => {
    setBusy(true);
    try {
      const res = await api.studioRunMl({
        dataset_choice: choice,
        model_name: modelName,
        test_size: testSize,
        random_state: seed,
        epochs,
        run_all: runAll,
      });
      setResults(res.results);
      await loadDataset(choice);
    } finally {
      setBusy(false);
    }
  };

  const handleCsvUpload = async () => {
    if (!csvFile) return;
    setBusy(true);
    try {
      await api.studioUploadCsvMl(csvFile, csvTarget, modelName, false);
      await loadDataset(choice);
    } finally {
      setBusy(false);
    }
  };

  const latest = results[results.length - 1];

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold font-serif">B. Independent ML Benchmark Lab</h2>
        <p className="text-sm text-[#4A463F] mt-1">
          Independent Research Benchmark on benign public or synthetic calibration datasets (does not implement ADGM operational sensing or targeting).
        </p>
      </div>

      {dsData && (
        <>
          <div className="aero-card rounded-xl p-5 space-y-4">
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4 text-xs">
              <label className="space-y-1">
                <span className="font-semibold text-[#4A463F]">Benign Benchmark Dataset</span>
                <select className="aero-input w-full" value={choice} onChange={(e) => setChoice(e.target.value)}>
                  {dsData.available_datasets.map((d) => (
                    <option key={d} value={d}>{d}</option>
                  ))}
                </select>
              </label>
              <label className="space-y-1">
                <span className="font-semibold text-[#4A463F]">Model Architecture</span>
                <select className="aero-input w-full" value={modelName} onChange={(e) => setModelName(e.target.value)}>
                  {dsData.supported_models.map((m) => (
                    <option key={m} value={m}>{m}</option>
                  ))}
                </select>
              </label>
              <div className="grid grid-cols-3 gap-2">
                <label className="space-y-1">
                  <span className="font-semibold text-[#4A463F]">Test Split</span>
                  <input type="number" step="0.05" min="0.15" max="0.4" className="aero-input w-full" value={testSize} onChange={(e) => setTestSize(Number(e.target.value))} />
                </label>
                <label className="space-y-1">
                  <span className="font-semibold text-[#4A463F]">Seed</span>
                  <input type="number" className="aero-input w-full" value={seed} onChange={(e) => setSeed(Number(e.target.value))} />
                </label>
                <label className="space-y-1">
                  <span className="font-semibold text-[#4A463F]">Epochs</span>
                  <input type="number" min="20" max="200" className="aero-input w-full" value={epochs} onChange={(e) => setEpochs(Number(e.target.value))} />
                </label>
              </div>
            </div>

            <div className="text-xs text-[#4A463F] bg-[#EFECE4] px-3 py-2 rounded-lg border border-[#DDD6C7]">
              <strong>Provenance:</strong> {dsData.meta.provenance} &nbsp;|&nbsp;
              <strong>Type:</strong> {dsData.meta.is_synthetic ? 'Synthetic Demo Dataset' : 'Public Benchmark Dataset'}
            </div>

            <div className="flex flex-wrap gap-3">
              <button disabled={busy} onClick={() => handleRun(false)} className="studio-btn-primary">
                {busy ? 'Training...' : 'Train Selected Model'}
              </button>
              <button disabled={busy} onClick={() => handleRun(true)} className="studio-btn-secondary">
                Run 4-Model Comparison Suite
              </button>
            </div>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
            <StatCard label="Rows" value={dsData.inspection.row_count} sublabel={`${dsData.inspection.numeric_features.length} numeric features`} />
            <StatCard label="Missing Cells" value={dsData.inspection.total_missing} sublabel="Median-imputed during pipeline" />
            <StatCard label="Classes" value={dsData.inspection.class_distribution.length} sublabel="Stratified train/test split" />
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
            <div className="aero-card rounded-xl p-5">
              <h3 className="text-base font-bold font-serif mb-3">Class Distribution</h3>
              <div className="h-52">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={dsData.inspection.class_distribution}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#E5DEC9" />
                    <XAxis dataKey="name" tick={{ fill: '#111111', fontSize: 11 }} />
                    <YAxis tick={{ fill: '#111111', fontSize: 11 }} />
                    <Tooltip contentStyle={{ backgroundColor: '#FFFFFF', borderColor: '#DDD6C7' }} />
                    <Bar dataKey="count" fill="#111111" radius={[4, 4, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>

            <div className="aero-card rounded-xl p-5 space-y-3">
              <h3 className="text-base font-bold font-serif">Upload Custom CSV Dataset</h3>
              <input type="file" accept=".csv" onChange={(e) => setCsvFile(e.target.files?.[0] || null)} className="text-xs block" />
              <label className="block text-xs space-y-1">
                <span className="font-semibold text-[#4A463F]">Target Column Name</span>
                <input className="aero-input w-full" value={csvTarget} onChange={(e) => setCsvTarget(e.target.value)} />
              </label>
              <button disabled={busy || !csvFile} onClick={handleCsvUpload} className="studio-btn-secondary">
                Upload &amp; Train CSV
              </button>
            </div>
          </div>

          {latest && (
            <div className="aero-card rounded-xl p-5 space-y-4">
              <div className="flex items-center justify-between">
                <h3 className="text-base font-bold font-serif">Latest Evaluation — {latest.model_name}</h3>
                <StatusBadge status="Measured" />
              </div>
              <div className="grid grid-cols-2 sm:grid-cols-6 gap-3 text-xs font-mono">
                <div className="p-3 bg-[#FAF8F4] rounded border border-[#DDD6C7]"><div className="text-[#57524A]">ACCURACY</div><div className="text-base font-bold">{(latest.accuracy * 100).toFixed(2)}%</div></div>
                <div className="p-3 bg-[#FAF8F4] rounded border border-[#DDD6C7]"><div className="text-[#57524A]">PRECISION</div><div className="text-base font-bold">{(latest.precision_w * 100).toFixed(2)}%</div></div>
                <div className="p-3 bg-[#FAF8F4] rounded border border-[#DDD6C7]"><div className="text-[#57524A]">RECALL</div><div className="text-base font-bold">{(latest.recall_w * 100).toFixed(2)}%</div></div>
                <div className="p-3 bg-[#FAF8F4] rounded border border-[#DDD6C7]"><div className="text-[#57524A]">F1 SCORE</div><div className="text-base font-bold">{(latest.f1_w * 100).toFixed(2)}%</div></div>
                <div className="p-3 bg-[#FAF8F4] rounded border border-[#DDD6C7]"><div className="text-[#57524A]">TRAIN TIME</div><div className="text-base font-bold">{latest.train_time_ms} ms</div></div>
                <div className="p-3 bg-[#FAF8F4] rounded border border-[#DDD6C7]"><div className="text-[#57524A]">INFERENCE</div><div className="text-base font-bold">{latest.inference_time_ms} ms</div></div>
              </div>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <ConfusionMatrix matrix={latest.confusion_matrix} labels={latest.class_labels} />
                {latest.loss_curve.length > 0 && (
                  <div className="h-56">
                    <ResponsiveContainer width="100%" height="100%">
                      <LineChart data={latest.loss_curve}>
                        <CartesianGrid strokeDasharray="3 3" stroke="#E5DEC9" />
                        <XAxis dataKey="epoch" tick={{ fill: '#111111', fontSize: 10 }} />
                        <YAxis tick={{ fill: '#111111', fontSize: 10 }} />
                        <Tooltip contentStyle={{ backgroundColor: '#FFFFFF', borderColor: '#DDD6C7' }} />
                        <Line type="monotone" dataKey="loss" name="Cross-Entropy Loss" stroke="#111111" dot={false} strokeWidth={2} />
                      </LineChart>
                    </ResponsiveContainer>
                  </div>
                )}
              </div>
            </div>
          )}

          {dsData.history.length > 0 && (
            <div className="aero-card rounded-xl p-5">
              <h3 className="text-base font-bold font-serif mb-3">Stored Model Comparison History</h3>
              <div className="overflow-x-auto">
                <table className="w-full text-xs">
                  <thead>
                    <tr className="text-left text-[#57524A] border-b border-[#DDD6C7]">
                      <th className="pb-2">Exp ID</th>
                      <th className="pb-2">Dataset</th>
                      <th className="pb-2">Model</th>
                      <th className="pb-2">Accuracy</th>
                      <th className="pb-2">F1</th>
                      <th className="pb-2">Train (ms)</th>
                      <th className="pb-2">Evidence</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[#EFECE4]">
                    {dsData.history.slice(0, 12).map((h, i) => (
                      <tr key={i}>
                        <td className="py-2 font-mono">{String(h.experiment_code)}</td>
                        <td className="py-2">{String(h.dataset_name)}</td>
                        <td className="py-2 font-semibold">{String(h.model_name)}</td>
                        <td className="py-2 font-mono">{(Number(h.accuracy) * 100).toFixed(2)}%</td>
                        <td className="py-2 font-mono">{(Number(h.f1_w) * 100).toFixed(2)}%</td>
                        <td className="py-2 font-mono">{Number(h.train_time_ms).toFixed(2)}</td>
                        <td className="py-2"><StatusBadge status={String(h.evidence_level)} /></td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}
        </>
      )}
    </div>
  );
};
