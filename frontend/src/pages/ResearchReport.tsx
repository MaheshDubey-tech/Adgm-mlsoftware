import React, { useEffect, useState } from 'react';
import {
  CheckCircle2,
  Download,
  FileText,
  Loader2,
  ShieldCheck,
} from 'lucide-react';
import { api } from '../api/client';
import { StatusBadge } from '../components/StatusBadge';

export const ResearchReport: React.FC = () => {
  const [preview, setPreview] = useState<Awaited<ReturnType<typeof api.getReportPreview>> | null>(null);
  const [title, setTitle] = useState('ADGM National Research & Engineering Evaluation Report');
  const [author, setAuthor] = useState('ADGM Engineering Research Team');
  const [sensorModelId, setSensorModelId] = useState<number | undefined>(undefined);
  const [aeroModelId, setAeroModelId] = useState<number | undefined>(undefined);
  const [notes, setNotes] = useState('');
  const [generating, setGenerating] = useState(false);
  const [generated, setGenerated] = useState<Awaited<ReturnType<typeof api.generateReport>> | null>(null);
  const [error, setError] = useState<string | null>(null);

  const loadPreview = async () => {
    try {
      const res = await api.getReportPreview();
      setPreview(res);
      if (!sensorModelId && res.sensor_models.length > 0) {
        const active = res.sensor_models.find((m) => m.is_active) || res.sensor_models[0];
        setSensorModelId(active.id);
      }
      if (!aeroModelId && res.aero_models.length > 0) {
        const active = res.aero_models.find((m) => m.is_active) || res.aero_models[0];
        setAeroModelId(active.id);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load report preview');
    }
  };

  useEffect(() => {
    loadPreview();
  }, []);

  const handleGenerate = async (e: React.FormEvent) => {
    e.preventDefault();
    setGenerating(true);
    setError(null);
    try {
      const res = await api.generateReport({
        title,
        author,
        include_sensor_model_id: sensorModelId,
        include_aero_model_id: aeroModelId,
        notes,
      });
      setGenerated(res);
      await loadPreview();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'PDF generation failed');
    } finally {
      setGenerating(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <div className="text-xs font-mono uppercase tracking-widest text-cyan-400">
          Competition Deliverable &amp; Provenance Audit
        </div>
        <h2 className="text-2xl font-bold text-white mt-0.5">Research Report Generator</h2>
      </div>

      {error && (
        <div className="p-3 rounded-lg bg-rose-500/10 border border-rose-500/40 text-rose-200 text-xs font-mono">
          {error}
        </div>
      )}

      <div className="grid grid-cols-1 xl:grid-cols-3 gap-5">
        {/* Form Controls */}
        <form onSubmit={handleGenerate} className="aero-card rounded-xl p-5 space-y-4">
          <div className="flex items-center gap-2">
            <FileText className="w-4 h-4 text-cyan-300" />
            <h3 className="text-sm font-semibold text-white">Report Configuration</h3>
          </div>

          <div className="space-y-3 text-xs">
            <label className="block space-y-1">
              <span className="text-slate-400 font-mono">Report Title</span>
              <input className="aero-input w-full" value={title} onChange={(e) => setTitle(e.target.value)} required />
            </label>
            <label className="block space-y-1">
              <span className="text-slate-400 font-mono">Author / Research Group</span>
              <input className="aero-input w-full" value={author} onChange={(e) => setAuthor(e.target.value)} required />
            </label>
            <label className="block space-y-1">
              <span className="text-slate-400 font-mono">Sensor Model Version</span>
              <select className="aero-input w-full" value={sensorModelId || ''} onChange={(e) => setSensorModelId(Number(e.target.value))}>
                {(preview?.sensor_models || []).map((m) => (
                  <option key={m.id} value={m.id}>
                    {m.version_tag} — {m.model_family} ({((m.accuracy || 0) * 100).toFixed(2)}%)
                  </option>
                ))}
              </select>
            </label>
            <label className="block space-y-1">
              <span className="text-slate-400 font-mono">Aerodynamic Model Version</span>
              <select className="aero-input w-full" value={aeroModelId || ''} onChange={(e) => setAeroModelId(Number(e.target.value))}>
                {(preview?.aero_models || []).map((m) => (
                  <option key={m.id} value={m.id}>
                    {m.version_tag} — {m.model_family} (R² {m.r2?.toFixed(4)})
                  </option>
                ))}
              </select>
            </label>
            <label className="block space-y-1">
              <span className="text-slate-400 font-mono">Researcher Notes (Optional)</span>
              <textarea
                rows={3}
                className="aero-input w-full"
                placeholder="Key observations for competition judges..."
                value={notes}
                onChange={(e) => setNotes(e.target.value)}
              />
            </label>
          </div>

          <button
            disabled={generating}
            type="submit"
            className="w-full py-2.5 rounded-lg bg-gradient-to-r from-cyan-500 to-blue-600 hover:from-cyan-400 hover:to-blue-500 text-slate-950 font-bold text-xs uppercase tracking-wider flex items-center justify-center gap-2 transition"
          >
            {generating ? <Loader2 className="w-4 h-4 animate-spin" /> : <FileText className="w-4 h-4" />}
            {generating ? 'Compiling PDF...' : 'Generate Downloadable PDF'}
          </button>

          {generated && (
            <div className="rounded-lg bg-emerald-500/10 border border-emerald-500/40 p-3 space-y-2">
              <div className="flex items-center gap-2 text-xs font-mono text-emerald-300">
                <CheckCircle2 className="w-4 h-4" />
                <span>Report Ready: {generated.filename}</span>
              </div>
              <a
                href={generated.download_url}
                download={generated.filename}
                className="w-full py-2 rounded-lg bg-emerald-500/20 hover:bg-emerald-500/30 border border-emerald-400/50 text-emerald-200 text-xs font-mono flex items-center justify-center gap-2"
              >
                <Download className="w-4 h-4" />
                Download PDF Report
              </a>
            </div>
          )}
        </form>

        {/* Provenance & Sections Preview */}
        <div className="xl:col-span-2 space-y-5">
          <div className="aero-card rounded-xl p-5">
            <div className="flex items-center justify-between mb-3">
              <h3 className="text-sm font-semibold text-white">Data Provenance Verification (Synthetic vs Experimental)</h3>
              <span className="inline-flex items-center gap-1.5 text-xs font-mono text-cyan-300">
                <ShieldCheck className="w-4 h-4" /> Transparent Attribution
              </span>
            </div>
            {preview && (
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs font-mono">
                <div className="bg-[#070D19] rounded-lg p-3 border border-[#1E2D4A]">
                  <div className="text-slate-400 text-[10px]">SENSOR SYNTHETIC</div>
                  <div className="text-lg font-bold text-cyan-300 mt-1">{preview.provenance.sensor_synthetic}</div>
                </div>
                <div className="bg-[#070D19] rounded-lg p-3 border border-[#1E2D4A]">
                  <div className="text-slate-400 text-[10px]">SENSOR MEASURED/CSV</div>
                  <div className="text-lg font-bold text-emerald-300 mt-1">{preview.provenance.sensor_experimental}</div>
                </div>
                <div className="bg-[#070D19] rounded-lg p-3 border border-[#1E2D4A]">
                  <div className="text-slate-400 text-[10px]">AERO SYNTHETIC</div>
                  <div className="text-lg font-bold text-blue-300 mt-1">{preview.provenance.aero_synthetic}</div>
                </div>
                <div className="bg-[#070D19] rounded-lg p-3 border border-[#1E2D4A]">
                  <div className="text-slate-400 text-[10px]">AERO EXPERIMENTAL</div>
                  <div className="text-lg font-bold text-amber-300 mt-1">{preview.provenance.aero_experimental}</div>
                </div>
              </div>
            )}
          </div>

          <div className="aero-card rounded-xl p-5">
            <h3 className="text-sm font-semibold text-white mb-3">Included PDF Report Sections</h3>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5 text-xs">
              {[
                '1. Project Overview & Compliance Scope',
                '2. Software Architecture (4-Tier Offline Stack)',
                '3. Dataset Description (Synthetic vs Experimental)',
                '4. ML Methodology (Scikit-learn & PyTorch)',
                '5. Experimental Setup & Leak-Free Validation',
                '6. Training Results & Version History',
                '7. Model Evaluation (Confusion Matrix / MAE / RMSE / R²)',
                '8. Aerodynamic Research Analytics (Wind-Tunnel Bodies)',
                '9. Technical Limitations',
                '10. Future Research Directions',
              ].map((sec) => (
                <div key={sec} className="rounded-lg bg-[#070D19] border border-[#1E2D4A] px-3 py-2 text-slate-300 font-mono">
                  {sec}
                </div>
              ))}
            </div>
          </div>

          {/* Archive of Generated PDFs */}
          <div className="aero-card rounded-xl p-5">
            <h3 className="text-sm font-semibold text-white mb-3">Generated Report Archive</h3>
            {preview?.existing_reports.length ? (
              <div className="space-y-2">
                {preview.existing_reports.map((rep) => (
                  <div
                    key={rep.filename}
                    className="flex items-center justify-between rounded-lg bg-[#070D19] border border-[#1E2D4A] px-3.5 py-2.5 text-xs font-mono"
                  >
                    <div className="flex items-center gap-3">
                      <StatusBadge status="PDF" />
                      <span className="text-slate-200">{rep.filename}</span>
                      <span className="text-slate-500">({rep.size_kb} KB)</span>
                    </div>
                    <a
                      href={rep.download_url}
                      download={rep.filename}
                      className="inline-flex items-center gap-1.5 text-cyan-300 hover:text-cyan-200"
                    >
                      <Download className="w-3.5 h-3.5" />
                      Download
                    </a>
                  </div>
                ))}
              </div>
            ) : (
              <p className="text-xs text-slate-400">No PDF reports generated yet. Click Generate Downloadable PDF above.</p>
            )}
          </div>
        </div>
      </div>
    </div>
  );
};
