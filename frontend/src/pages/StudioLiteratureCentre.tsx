import React, { useEffect, useState } from 'react';
import { api } from '../api/client';

export const StudioLiteratureCentre: React.FC = () => {
  const [refs, setRefs] = useState<Record<string, unknown>[]>([]);
  const [form, setForm] = useState({
    title: '',
    authors: '',
    pub_year: 2023,
    venue: '',
    doi_or_url: '',
    methodology: '',
    findings: '',
    limitations: '',
    relevance: '',
  });
  const [err, setErr] = useState<string | null>(null);

  const load = () => {
    api.studioListLiterature().then((r) => setRefs(r.references));
  };

  useEffect(() => {
    load();
  }, []);

  const handleAdd = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!form.title.trim() || !form.authors.trim()) {
      setErr('Paper title and authors are required.');
      return;
    }
    setErr(null);
    const res = await api.studioAddLiterature(form);
    setRefs(res.references);
    setForm({
      title: '',
      authors: '',
      pub_year: 2023,
      venue: '',
      doi_or_url: '',
      methodology: '',
      findings: '',
      limitations: '',
      relevance: '',
    });
  };

  const handleDelete = async (id: number) => {
    const res = await api.studioDeleteLiterature(id);
    setRefs(res.references);
  };

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold font-serif">G. Research Literature Centre</h2>
        <p className="text-sm text-[#4A463F] mt-1">
          Manage verified literature references, research methodologies, limitations, and ADGM research-gap synthesis.
        </p>
      </div>

      <form onSubmit={handleAdd} className="aero-card rounded-xl p-5 space-y-3 text-xs">
        <h3 className="text-base font-bold font-serif">+ Add Verified Paper or Technical Reference</h3>
        {err && <div className="text-xs text-[#111111] bg-[#EFECE4] p-2 rounded border border-[#C9C0B0]">{err}</div>}
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
          <label className="space-y-1 sm:col-span-2"><span>Paper Title</span><input className="aero-input w-full" value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} required /></label>
          <label className="space-y-1"><span>Publication Year</span><input type="number" className="aero-input w-full" value={form.pub_year} onChange={(e) => setForm({ ...form, pub_year: Number(e.target.value) })} /></label>
          <label className="space-y-1"><span>Authors</span><input className="aero-input w-full" value={form.authors} onChange={(e) => setForm({ ...form, authors: e.target.value })} required /></label>
          <label className="space-y-1"><span>Journal or Conference</span><input className="aero-input w-full" value={form.venue} onChange={(e) => setForm({ ...form, venue: e.target.value })} /></label>
          <label className="space-y-1"><span>DOI or URL</span><input className="aero-input w-full" value={form.doi_or_url} onChange={(e) => setForm({ ...form, doi_or_url: e.target.value })} /></label>
          <label className="space-y-1 sm:col-span-3"><span>Methodology</span><input className="aero-input w-full" value={form.methodology} onChange={(e) => setForm({ ...form, methodology: e.target.value })} /></label>
          <label className="space-y-1 sm:col-span-3"><span>Published Findings</span><input className="aero-input w-full" value={form.findings} onChange={(e) => setForm({ ...form, findings: e.target.value })} /></label>
          <label className="space-y-1 sm:col-span-3"><span>Limitations</span><input className="aero-input w-full" value={form.limitations} onChange={(e) => setForm({ ...form, limitations: e.target.value })} /></label>
          <label className="space-y-1 sm:col-span-3"><span>Relevance to ADGM Research</span><input className="aero-input w-full" value={form.relevance} onChange={(e) => setForm({ ...form, relevance: e.target.value })} /></label>
        </div>
        <button type="submit" className="studio-btn-primary">Save Literature Reference</button>
      </form>

      <div className="aero-card rounded-xl p-5">
        <h3 className="text-base font-bold font-serif mb-3">Literature Comparison Matrix</h3>
        <div className="overflow-x-auto">
          <table className="w-full text-xs">
            <thead>
              <tr className="text-left text-[#57524A] border-b border-[#DDD6C7]">
                <th className="pb-2">Year</th>
                <th className="pb-2">Title</th>
                <th className="pb-2">Authors</th>
                <th className="pb-2">Venue</th>
                <th className="pb-2">Limitations / Research Gap</th>
                <th className="pb-2">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#EFECE4]">
              {refs.map((r) => (
                <tr key={String(r.id)}>
                  <td className="py-2.5 font-mono">{String(r.pub_year)}</td>
                  <td className="py-2.5 font-semibold">{String(r.title)}</td>
                  <td className="py-2.5">{String(r.authors)}</td>
                  <td className="py-2.5 text-[#4A463F]">{String(r.venue)}</td>
                  <td className="py-2.5 text-[#4A463F]">{String(r.limitations)}</td>
                  <td className="py-2.5">
                    <button onClick={() => handleDelete(Number(r.id))} className="underline text-[#4A463F]">Delete</button>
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
