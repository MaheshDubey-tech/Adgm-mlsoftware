import React, { useEffect, useState } from 'react';
import { api } from '../api/client';
import { StatusBadge } from '../components/StatusBadge';

export const StudioReports: React.FC = () => {
  const [title, setTitle] = useState('ADGM Research Studio — Engineering & ML Validation Report');
  const [author, setAuthor] = useState('ADGM Engineering Research Group');
  const [conclusions, setConclusions] = useState('');
  const [history, setHistory] = useState<Record<string, unknown>[]>([]);
  const [generated, setGenerated] = useState<{ filename: string; download_url: string; generated_at: string } | null>(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    api.studioReportsHistory().then((r) => setHistory(r.history));
  }, []);

  const handlePdf = async (e: React.FormEvent) => {
    e.preventDefault();
    setBusy(true);
    try {
      const res = await api.studioGeneratePdf({ title, author, conclusions });
      setGenerated(res);
      setHistory(res.history);
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold font-serif">H. Research Reports (PDF / CSV)</h2>
        <p className="text-sm text-[#4A463F] mt-1">
          Generate PDF and CSV research reports from stored results, distinguishing Measured executions, Simulated studies, Proposed objectives, and Published references.
        </p>
      </div>

      <form onSubmit={handlePdf} className="aero-card rounded-xl p-5 space-y-4 text-xs">
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
          <label className="space-y-1"><span>Report Title</span><input className="aero-input w-full" value={title} onChange={(e) => setTitle(e.target.value)} required /></label>
          <label className="space-y-1"><span>Author / Research Team</span><input className="aero-input w-full" value={author} onChange={(e) => setAuthor(e.target.value)} required /></label>
        </div>
        <label className="block space-y-1">
          <span>Custom Conclusions (Optional)</span>
          <textarea rows={3} className="aero-input w-full" value={conclusions} onChange={(e) => setConclusions(e.target.value)} />
        </label>
        <div className="flex flex-wrap gap-3">
          <button disabled={busy} type="submit" className="studio-btn-primary">
            {busy ? 'Compiling PDF...' : 'Generate PDF Research Report'}
          </button>
          <a href="/api/studio/reports/csv" download className="studio-btn-secondary inline-block">
            Export Unified CSV Bundle
          </a>
        </div>

        {generated && (
          <div className="bg-[#EFECE4] border border-[#C9C0B0] rounded-lg p-3 flex flex-wrap items-center justify-between gap-3">
            <span>Ready: <strong>{generated.filename}</strong> ({generated.generated_at})</span>
            <a href={generated.download_url} download={generated.filename} className="studio-btn-primary">
              Download PDF
            </a>
          </div>
        )}
      </form>

      <div className="aero-card rounded-xl p-5">
        <h3 className="text-base font-bold font-serif mb-3">Export &amp; Report History</h3>
        {history.length === 0 ? (
          <p className="text-xs text-[#4A463F]">No reports generated yet.</p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-xs">
              <thead>
                <tr className="text-left text-[#57524A] border-b border-[#DDD6C7]">
                  <th className="pb-2">Title</th>
                  <th className="pb-2">Format</th>
                  <th className="pb-2">Author</th>
                  <th className="pb-2">Created</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#EFECE4]">
                {history.map((h, i) => (
                  <tr key={i}>
                    <td className="py-2 font-semibold">{String(h.title)}</td>
                    <td className="py-2"><StatusBadge status={String(h.format)} /></td>
                    <td className="py-2">{String(h.author)}</td>
                    <td className="py-2 font-mono text-[#4A463F]">{String(h.created_at)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
};
