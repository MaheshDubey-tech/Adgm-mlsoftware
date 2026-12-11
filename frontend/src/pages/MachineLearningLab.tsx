import React, { useEffect, useState } from 'react';
import {
  ArrowUpRight,
  CheckCircle2,
  Cpu,
  GitCompare,
  Loader2,
  Play,
  Sparkles,
} from 'lucide-react';
import { api } from '../api/client';
import { DatasetInfo, ModelVersion } from '../types';
import { ConfusionMatrix } from '../components/ConfusionMatrix';
import { StatusBadge } from '../components/StatusBadge';

export const MachineLearningLab: React.FC = () => {
  const [domain, setDomain] = useState<'sensor' | 'aerodynamic'>('sensor');
  const [datasets, setDatasets] = useState<DatasetInfo[]>([]);
  const [sensorConfig, setSensorConfig] = useState<{ features: string[]; model_families: Record<string, string>; targets: string[] }>({
    features: [],
    model_families: {},
    targets: ['condition_label'],
  });
  const [aeroConfig, setAeroConfig] = useState<{ features: string[]; model_families: Record<string, string>; targets: string[] }>({
    features: [],
    model_families: {},
    targets: ['drag_coefficient', 'drag_force_n'],
  });

  const [datasetId, setDatasetId] = useState<number>(0);
  const [selectedFeatures, setSelectedFeatures] = useState<string[]>([]);
  const [modelFamily, setModelFamily] = useState<string>('RandomForest');
  const [targetCol, setTargetCol] = useState<string>('drag_coefficient');
  const [testSplit, setTestSplit] = useState<number>(0.2);
  const [randomSeed, setRandomSeed] = useState<number>(42);
  const [epochs, setEpochs] = useState<number>(60);
  const [notes, setNotes] = useState<string>('');

  const [models, setModels] = useState<ModelVersion[]>([]);
  const [latestTrainResult, setLatestTrainResult] = useState<{
    model: ModelVersion;
    comparison_with_previous: Record<string, unknown> | null;
  } | null>(null);

  const [compareA, setCompareA] = useState<number>(0);
  const [compareB, setCompareB] = useState<number>(0);
  const [compareResult, setCompareResult] = useState<{
    model_a: ModelVersion;
    model_b: ModelVersion;
    delta: Record<string, unknown> | null;
  } | null>(null);

  const [training, setTraining] = useState(false);
  const [progressMsg, setProgressMsg] = useState<string>('');
  const [error, setError] = useState<string | null>(null);

  const loadLab = async (targetDomain = domain) => {
    try {
      const [opts, modelRes] = await Promise.all([
        api.getMlOptions(),
        api.getModels(),
      ]);
      setDatasets(opts.datasets);
      setSensorConfig(opts.sensor);
      setAeroConfig(opts.aerodynamic);
      setModels(modelRes.models);

      const domDatasets = opts.datasets.filter((d) => d.domain === targetDomain);
      if (domDatasets.length > 0 && !domDatasets.some((d) => d.id === datasetId)) {
        setDatasetId(domDatasets[0].id);
      }

      const cfg = targetDomain === 'sensor' ? opts.sensor : opts.aerodynamic;
      setSelectedFeatures(cfg.features);
      const families = Object.keys(cfg.model_families);
      if (!families.includes(modelFamily)) {
        setModelFamily(families[0]);
      }

      const domModels = modelRes.models.filter((m) => m.domain === targetDomain);
      if (domModels.length >= 2) {
        setCompareA(domModels[1].id);
        setCompareB(domModels[0].id);
      } else if (domModels.length === 1) {
        setCompareA(domModels[0].id);
        setCompareB(domModels[0].id);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load ML Lab');
    }
  };

  useEffect(() => {
    loadLab(domain);
  }, [domain]);

  const handleTrain = async () => {
    setTraining(true);
    setError(null);
    setProgressMsg('Extracting features & partitioning held-out test split...');
    try {
      const timer = setTimeout(() => {
        setProgressMsg(`Training ${modelFamily} & evaluating held-out metrics...`);
      }, 350);

      const res = await api.trainModel({
        domain,
        dataset_id: datasetId,
        model_family: modelFamily,
        selected_features: selectedFeatures,
        target_column: domain === 'aerodynamic' ? targetCol : 'condition_label',
        test_split: testSplit,
        random_seed: randomSeed,
        epochs,
        activate_model: true,
        notes,
      });
      clearTimeout(timer);
      setLatestTrainResult(res);
      setProgressMsg(`Completed ${res.model.version_tag} in ${res.model.training_time_ms.toFixed(1)} ms`);
      await loadLab(domain);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Training failed');
      setProgressMsg('');
    } finally {
      setTraining(false);
    }
  };

  const handleActivate = async (id: number) => {
    try {
      await api.activateModel(id);
      await loadLab(domain);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Activation failed');
    }
  };

  const handleCompare = async () => {
    if (!compareA || !compareB) return;
    try {
      const res = await api.compareModels(compareA, compareB);
      setCompareResult(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Comparison failed');
    }
  };

  const activeConfig = domain === 'sensor' ? sensorConfig : aeroConfig;
  const domainDatasets = datasets.filter((d) => d.domain === domain);
  const domainModels = models.filter((m) => m.domain === domain);
  const selectedDataset = domainDatasets.find((d) => d.id === datasetId);
  const highlightedModel = latestTrainResult?.model.domain === domain ? latestTrainResult.model : domainModels[0];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <div className="text-xs font-mono uppercase tracking-widest text-cyan-400">
            Module 1C &amp; 1D • Real Training &amp; Controlled Improvement
          </div>
          <h2 className="text-2xl font-bold text-white mt-0.5">Machine Learning Lab</h2>
        </div>

        <div className="inline-flex rounded-lg bg-[#070D19] p-1 border border-[#1E2D4A]">
          <button
            onClick={() => setDomain('sensor')}
            className={`px-3.5 py-1.5 rounded-md text-xs font-mono transition ${
              domain === 'sensor' ? 'bg-cyan-500/20 text-cyan-200 border border-cyan-500/40' : 'text-slate-400'
            }`}
          >
            Sensor Intelligence (Classification)
          </button>
          <button
            onClick={() => setDomain('aerodynamic')}
            className={`px-3.5 py-1.5 rounded-md text-xs font-mono transition ${
              domain === 'aerodynamic' ? 'bg-blue-500/20 text-blue-200 border border-blue-500/40' : 'text-slate-400'
            }`}
          >
            Aerodynamic Research (Regression)
          </button>
        </div>
      </div>

      {error && (
        <div className="p-3 rounded-lg bg-rose-500/10 border border-rose-500/40 text-rose-200 text-xs font-mono">
          {error}
        </div>
      )}

      {/* Training Controls + Latest Evaluation */}
      <div className="grid grid-cols-1 xl:grid-cols-3 gap-5">
        {/* Training Configurator */}
        <div className="aero-card rounded-xl p-5 space-y-4">
          <div className="flex items-center gap-2">
            <Cpu className="w-4 h-4 text-cyan-300" />
            <h3 className="text-sm font-semibold text-white">Training Pipeline Controls</h3>
          </div>

          <div className="space-y-3 text-xs">
            <label className="block space-y-1">
              <span className="text-slate-400 font-mono">1. Dataset Selection (Approved Rows)</span>
              <select
                className="aero-input w-full"
                value={datasetId}
                onChange={(e) => setDatasetId(Number(e.target.value))}
              >
                {domainDatasets.map((d) => (
                  <option key={d.id} value={d.id}>
                    {d.name} ({d.approved_count} approved / {d.row_count} total)
                  </option>
                ))}
              </select>
            </label>

            {selectedDataset && (
              <div className="rounded-lg bg-[#070D19] border border-[#1E2D4A] p-2.5 text-[11px] font-mono text-slate-300 flex justify-between">
                <span>Synthetic: {selectedDataset.synthetic_count}</span>
                <span>Measured/CSV: {selectedDataset.experimental_count}</span>
              </div>
            )}

            <label className="block space-y-1">
              <span className="text-slate-400 font-mono">2. Model Architecture</span>
              <select
                className="aero-input w-full"
                value={modelFamily}
                onChange={(e) => setModelFamily(e.target.value)}
              >
                {Object.entries(activeConfig.model_families).map(([k, label]) => (
                  <option key={k} value={k}>
                    {label} ({k})
                  </option>
                ))}
              </select>
            </label>

            {domain === 'aerodynamic' && (
              <label className="block space-y-1">
                <span className="text-slate-400 font-mono">Target Variable</span>
                <select className="aero-input w-full" value={targetCol} onChange={(e) => setTargetCol(e.target.value)}>
                  {activeConfig.targets.map((t) => (
                    <option key={t} value={t}>{t}</option>
                  ))}
                </select>
              </label>
            )}

            <div>
              <div className="flex items-center justify-between mb-1.5">
                <span className="text-slate-400 font-mono">3. Feature Selection ({selectedFeatures.length}/{activeConfig.features.length})</span>
                <button
                  type="button"
                  onClick={() => setSelectedFeatures(activeConfig.features)}
                  className="text-[11px] text-cyan-300 hover:underline font-mono"
                >
                  Select All
                </button>
              </div>
              <div className="grid grid-cols-1 gap-1.5 max-h-40 overflow-y-auto p-2 rounded-lg bg-[#070D19] border border-[#1E2D4A]">
                {activeConfig.features.map((feat) => (
                  <label key={feat} className="inline-flex items-center gap-2 text-[11px] font-mono text-slate-300">
                    <input
                      type="checkbox"
                      checked={selectedFeatures.includes(feat)}
                      onChange={(e) =>
                        setSelectedFeatures((prev) =>
                          e.target.checked ? [...prev, feat] : prev.filter((x) => x !== feat)
                        )
                      }
                    />
                    <span>{feat}</span>
                  </label>
                ))}
              </div>
            </div>

            <div className="grid grid-cols-3 gap-2">
              <label className="space-y-1">
                <span className="text-slate-400 font-mono">Test Split</span>
                <input type="number" step="0.05" min="0.1" max="0.4" className="aero-input w-full" value={testSplit} onChange={(e) => setTestSplit(Number(e.target.value))} />
              </label>
              <label className="space-y-1">
                <span className="text-slate-400 font-mono">Seed</span>
                <input type="number" className="aero-input w-full" value={randomSeed} onChange={(e) => setRandomSeed(Number(e.target.value))} />
              </label>
              <label className="space-y-1">
                <span className="text-slate-400 font-mono">Epochs (PT)</span>
                <input type="number" min="10" max="300" className="aero-input w-full" value={epochs} onChange={(e) => setEpochs(Number(e.target.value))} />
              </label>
            </div>

            <input
              placeholder="Experiment notes (e.g. +approved experimental batch)..."
              className="aero-input w-full"
              value={notes}
              onChange={(e) => setNotes(e.target.value)}
            />
          </div>

          <button
            disabled={training || selectedFeatures.length === 0 || !datasetId}
            onClick={handleTrain}
            className="w-full py-2.5 rounded-lg bg-gradient-to-r from-cyan-500 to-blue-600 hover:from-cyan-400 hover:to-blue-500 text-slate-950 font-bold text-xs uppercase tracking-wider flex items-center justify-center gap-2 transition disabled:opacity-40"
          >
            {training ? <Loader2 className="w-4 h-4 animate-spin" /> : <Play className="w-4 h-4" />}
            {training ? 'Training Model...' : 'TRAIN MODEL'}
          </button>

          {progressMsg && (
            <div className="text-[11px] font-mono text-cyan-300 bg-[#070D19] border border-cyan-500/30 rounded-lg p-2.5 flex items-center gap-2">
              {training ? <Loader2 className="w-3.5 h-3.5 animate-spin shrink-0" /> : <CheckCircle2 className="w-3.5 h-3.5 text-emerald-400 shrink-0" />}
              <span>{progressMsg}</span>
            </div>
          )}
        </div>

        {/* Held-Out Evaluation Panel */}
        <div className="xl:col-span-2 aero-card rounded-xl p-5 space-y-5">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <h3 className="text-sm font-semibold text-white">Held-Out Test Evaluation</h3>
              <p className="text-xs text-slate-400">Genuine metrics calculated strictly on unseen test partitions</p>
            </div>
            {highlightedModel && (
              <div className="flex items-center gap-2">
                <span className="font-mono text-sm font-bold text-cyan-300">{highlightedModel.version_tag}</span>
                <StatusBadge status={highlightedModel.model_family} />
              </div>
            )}
          </div>

          {latestTrainResult?.comparison_with_previous && (
            <div className="rounded-lg bg-[#070D19] border border-cyan-500/30 p-3 flex flex-wrap items-center justify-between gap-3 text-xs font-mono">
              <div className="flex items-center gap-2">
                <Sparkles className="w-4 h-4 text-cyan-300" />
                <span>
                  Controlled Improvement vs {String(latestTrainResult.comparison_with_previous.previous_version)}:
                </span>
                <StatusBadge status={String(latestTrainResult.comparison_with_previous.status)} />
              </div>
              <div className="text-slate-300">
                {domain === 'sensor'
                  ? `ΔAcc: ${(Number(latestTrainResult.comparison_with_previous.accuracy_delta) * 100).toFixed(2)}% | ΔF1: ${(Number(latestTrainResult.comparison_with_previous.f1_delta) * 100).toFixed(2)}%`
                  : `ΔR²: ${Number(latestTrainResult.comparison_with_previous.r2_delta).toFixed(5)} | ΔMAE: ${Number(latestTrainResult.comparison_with_previous.mae_delta).toFixed(5)}`}
              </div>
            </div>
          )}

          {highlightedModel ? (
            <>
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
                {domain === 'sensor' ? (
                  <>
                    <div className="bg-[#070D19] rounded-lg p-3 border border-[#1E2D4A]">
                      <div className="text-[10px] font-mono text-slate-400">ACCURACY</div>
                      <div className="text-lg font-mono font-bold text-emerald-300">
                        {((highlightedModel.accuracy || 0) * 100).toFixed(2)}%
                      </div>
                    </div>
                    <div className="bg-[#070D19] rounded-lg p-3 border border-[#1E2D4A]">
                      <div className="text-[10px] font-mono text-slate-400">PRECISION (W)</div>
                      <div className="text-lg font-mono font-bold text-cyan-300">
                        {((highlightedModel.precision_weighted || 0) * 100).toFixed(2)}%
                      </div>
                    </div>
                    <div className="bg-[#070D19] rounded-lg p-3 border border-[#1E2D4A]">
                      <div className="text-[10px] font-mono text-slate-400">RECALL (W)</div>
                      <div className="text-lg font-mono font-bold text-blue-300">
                        {((highlightedModel.recall_weighted || 0) * 100).toFixed(2)}%
                      </div>
                    </div>
                    <div className="bg-[#070D19] rounded-lg p-3 border border-[#1E2D4A]">
                      <div className="text-[10px] font-mono text-slate-400">F1 SCORE (W)</div>
                      <div className="text-lg font-mono font-bold text-white">
                        {((highlightedModel.f1_weighted || 0) * 100).toFixed(2)}%
                      </div>
                    </div>
                  </>
                ) : (
                  <>
                    <div className="bg-[#070D19] rounded-lg p-3 border border-[#1E2D4A]">
                      <div className="text-[10px] font-mono text-slate-400">R² SCORE</div>
                      <div className="text-lg font-mono font-bold text-emerald-300">
                        {highlightedModel.r2?.toFixed(4)}
                      </div>
                    </div>
                    <div className="bg-[#070D19] rounded-lg p-3 border border-[#1E2D4A]">
                      <div className="text-[10px] font-mono text-slate-400">MAE</div>
                      <div className="text-lg font-mono font-bold text-cyan-300">
                        {highlightedModel.mae?.toFixed(5)}
                      </div>
                    </div>
                    <div className="bg-[#070D19] rounded-lg p-3 border border-[#1E2D4A]">
                      <div className="text-[10px] font-mono text-slate-400">RMSE</div>
                      <div className="text-lg font-mono font-bold text-blue-300">
                        {highlightedModel.rmse?.toFixed(5)}
                      </div>
                    </div>
                    <div className="bg-[#070D19] rounded-lg p-3 border border-[#1E2D4A]">
                      <div className="text-[10px] font-mono text-slate-400">TRAIN TIME</div>
                      <div className="text-lg font-mono font-bold text-white">
                        {highlightedModel.training_time_ms.toFixed(1)} ms
                      </div>
                    </div>
                  </>
                )}
              </div>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                {domain === 'sensor' && highlightedModel.confusion_matrix && highlightedModel.class_labels ? (
                  <ConfusionMatrix
                    matrix={highlightedModel.confusion_matrix}
                    labels={highlightedModel.class_labels}
                  />
                ) : (
                  <div className="rounded-lg bg-[#070D19] border border-[#1E2D4A] p-3">
                    <h4 className="text-xs font-mono uppercase tracking-wider text-slate-400 mb-2">
                      Dataset Partition Summary
                    </h4>
                    <div className="space-y-1.5 text-xs font-mono text-slate-300">
                      <div className="flex justify-between"><span>Total Approved Size:</span><span>{highlightedModel.total_dataset_size}</span></div>
                      <div className="flex justify-between"><span>Train Split:</span><span>{highlightedModel.train_size}</span></div>
                      <div className="flex justify-between"><span>Held-Out Test Split:</span><span>{highlightedModel.test_size}</span></div>
                      <div className="flex justify-between"><span>Training Latency:</span><span>{highlightedModel.training_time_ms.toFixed(1)} ms</span></div>
                    </div>
                  </div>
                )}

                <div className="rounded-lg bg-[#070D19] border border-[#1E2D4A] p-3">
                  <h4 className="text-xs font-mono uppercase tracking-wider text-slate-400 mb-2">
                    Top Feature Importances
                  </h4>
                  <div className="space-y-2">
                    {(highlightedModel.evaluation_details.feature_importances || []).slice(0, 6).map((fi) => (
                      <div key={fi.feature} className="space-y-1">
                        <div className="flex justify-between text-[11px] font-mono">
                          <span className="text-slate-300 truncate">{fi.feature}</span>
                          <span className="text-cyan-300">{(fi.importance * 100).toFixed(1)}%</span>
                        </div>
                        <div className="h-1.5 bg-slate-800 rounded-full overflow-hidden">
                          <div
                            className="h-full bg-gradient-to-r from-cyan-400 to-blue-500"
                            style={{ width: `${Math.min(100, fi.importance * 100)}%` }}
                          />
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              </div>
            </>
          ) : (
            <div className="text-sm text-slate-400">Train a model to view evaluation metrics.</div>
          )}
        </div>
      </div>

      {/* Model Version Comparison & History */}
      <div className="grid grid-cols-1 xl:grid-cols-3 gap-5">
        <div className="aero-card rounded-xl p-5 space-y-4">
          <div className="flex items-center gap-2">
            <GitCompare className="w-4 h-4 text-blue-300" />
            <h3 className="text-sm font-semibold text-white">Model Version Comparison</h3>
          </div>
          <div className="space-y-2 text-xs">
            <label className="block space-y-1">
              <span className="text-slate-400 font-mono">Baseline Version (A)</span>
              <select className="aero-input w-full" value={compareA} onChange={(e) => setCompareA(Number(e.target.value))}>
                {domainModels.map((m) => (
                  <option key={m.id} value={m.id}>{m.version_tag} — {m.model_family} (N={m.total_dataset_size})</option>
                ))}
              </select>
            </label>
            <label className="block space-y-1">
              <span className="text-slate-400 font-mono">Candidate Version (B)</span>
              <select className="aero-input w-full" value={compareB} onChange={(e) => setCompareB(Number(e.target.value))}>
                {domainModels.map((m) => (
                  <option key={m.id} value={m.id}>{m.version_tag} — {m.model_family} (N={m.total_dataset_size})</option>
                ))}
              </select>
            </label>
          </div>
          <button
            onClick={handleCompare}
            className="w-full py-2 rounded-lg bg-blue-500/15 border border-blue-500/40 text-blue-200 text-xs font-mono"
          >
            Compare Versions
          </button>

          {compareResult?.delta && (
            <div className="rounded-lg bg-[#070D19] border border-[#1E2D4A] p-3 text-xs font-mono space-y-1.5">
              <div className="flex items-center justify-between">
                <span className="text-slate-400">Result:</span>
                <StatusBadge status={String(compareResult.delta.status)} />
              </div>
              {Object.entries(compareResult.delta)
                .filter(([k]) => !['previous_version', 'previous_model_family', 'status'].includes(k))
                .map(([k, v]) => (
                  <div key={k} className="flex justify-between text-slate-300">
                    <span>{k}:</span>
                    <span className="text-cyan-300">{String(v)}</span>
                  </div>
                ))}
            </div>
          )}
        </div>

        <div className="xl:col-span-2 aero-card rounded-xl p-5">
          <h3 className="text-sm font-semibold text-white mb-3">Experiment History &amp; Version Registry</h3>
          <div className="overflow-x-auto max-h-72">
            <table className="w-full text-xs">
              <thead className="sticky top-0 bg-[#0B1220]">
                <tr className="text-left text-slate-400 border-b border-[#1E2D4A] font-mono">
                  <th className="pb-2">Version</th>
                  <th className="pb-2">Architecture</th>
                  <th className="pb-2">Dataset (Train/Test)</th>
                  <th className="pb-2">Metrics</th>
                  <th className="pb-2">Time</th>
                  <th className="pb-2">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#1E2D4A]/60">
                {domainModels.map((m) => (
                  <tr key={m.id} className="hover:bg-slate-800/30">
                    <td className="py-2.5 font-mono text-cyan-300">{m.version_tag}</td>
                    <td className="py-2.5 text-slate-200">{m.model_family}</td>
                    <td className="py-2.5 font-mono text-slate-400">
                      {m.total_dataset_size} ({m.train_size}/{m.test_size})
                    </td>
                    <td className="py-2.5 font-mono text-emerald-300">
                      {m.domain === 'sensor'
                        ? `Acc ${((m.accuracy || 0) * 100).toFixed(2)}% | F1 ${((m.f1_weighted || 0) * 100).toFixed(1)}%`
                        : `R² ${m.r2?.toFixed(4)} | MAE ${m.mae?.toFixed(5)}`}
                    </td>
                    <td className="py-2.5 font-mono text-slate-300">{m.training_time_ms.toFixed(1)} ms</td>
                    <td className="py-2.5">
                      {m.is_active ? (
                        <StatusBadge status="ACTIVE" />
                      ) : (
                        <button
                          onClick={() => handleActivate(m.id)}
                          className="inline-flex items-center gap-1 px-2 py-0.5 rounded bg-slate-800 hover:bg-cyan-500/20 text-slate-300 hover:text-cyan-200 text-[11px] font-mono border border-slate-700"
                        >
                          Activate <ArrowUpRight className="w-3 h-3" />
                        </button>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </div>
  );
};
