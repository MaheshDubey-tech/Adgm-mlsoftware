import React, { useEffect, useState } from 'react';
import { CartesianGrid, Legend, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { api } from '../api/client';
import { StatCard } from '../components/StatCard';

export const StudioSignalQuality: React.FC = () => {
  const [inp, setInp] = useState({
    waveform_type: 'Multi-Tone Sinusoid',
    filter_type: 'Butterworth Low-Pass',
    target_snr_db: 12,
    base_freq_hz: 14,
    sample_rate_hz: 1000,
    cutoff_hz: 45,
    window_len: 15,
  });
  const [res, setRes] = useState<Awaited<ReturnType<typeof api.studioRunSignal>> | null>(null);

  const run = async (next = inp) => {
    const out = await api.studioRunSignal(next);
    setRes(out);
  };

  useEffect(() => {
    run();
  }, []);

  if (!res) return <div className="p-6 text-sm text-[#4A463F]">Loading Signal Quality Lab...</div>;

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold font-serif">E. Signal Quality Research</h2>
        <p className="text-sm text-[#4A463F] mt-1">
          Generic synthetic waveform denoising, Gaussian noise analysis, spectral FFT visualization, and digital filter reconstruction.
        </p>
      </div>

      <div className="aero-card rounded-xl p-5 space-y-4 text-xs">
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
          <label className="space-y-1">
            <span className="font-semibold text-[#4A463F]">Waveform</span>
            <select className="aero-input w-full" value={inp.waveform_type} onChange={(e) => setInp({ ...inp, waveform_type: e.target.value })}>
              {res.waveforms.map((w) => <option key={w} value={w}>{w}</option>)}
            </select>
          </label>
          <label className="space-y-1">
            <span className="font-semibold text-[#4A463F]">Filter</span>
            <select className="aero-input w-full" value={inp.filter_type} onChange={(e) => setInp({ ...inp, filter_type: e.target.value })}>
              {res.filters.map((f) => <option key={f} value={f}>{f}</option>)}
            </select>
          </label>
          <label className="space-y-1">
            <span className="font-semibold text-[#4A463F]">Noise SNR (dB)</span>
            <input type="number" className="aero-input w-full" value={inp.target_snr_db} onChange={(e) => setInp({ ...inp, target_snr_db: Number(e.target.value) })} />
          </label>
          <label className="space-y-1">
            <span className="font-semibold text-[#4A463F]">Base Freq (Hz)</span>
            <input type="number" className="aero-input w-full" value={inp.base_freq_hz} onChange={(e) => setInp({ ...inp, base_freq_hz: Number(e.target.value) })} />
          </label>
        </div>
        <button onClick={() => run(inp)} className="studio-btn-primary">Run Signal Reconstruction</button>
      </div>

      <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
        <StatCard label="Input SNR" value={`${res.metrics.snr_input_db} dB`} />
        <StatCard label="Filtered SNR" value={`${res.metrics.snr_output_db} dB`} />
        <StatCard label="SNR Gain" value={`${res.metrics.snr_improvement_db > 0 ? '+' : ''}${res.metrics.snr_improvement_db} dB`} />
        <StatCard label="Correlation r" value={res.metrics.correlation_reconstructed} />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        <div className="aero-card rounded-xl p-5">
          <h3 className="text-base font-bold font-serif mb-3">Time-Domain Signal Comparison</h3>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={res.time_series}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E5DEC9" />
                <XAxis dataKey="t_s" tick={{ fill: '#111111', fontSize: 10 }} />
                <YAxis tick={{ fill: '#111111', fontSize: 10 }} />
                <Tooltip contentStyle={{ backgroundColor: '#FFFFFF', borderColor: '#DDD6C7' }} />
                <Legend />
                <Line type="monotone" dataKey="noisy" name="Noisy" stroke="#C7BFB0" dot={false} />
                <Line type="monotone" dataKey="clean" name="Clean" stroke="#7C7263" dot={false} strokeWidth={1.8} />
                <Line type="monotone" dataKey="reconstructed" name="Filtered" stroke="#111111" dot={false} strokeWidth={2} />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="aero-card rounded-xl p-5">
          <h3 className="text-base font-bold font-serif mb-3">Frequency Spectrum (FFT dB)</h3>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={res.spectrum}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E5DEC9" />
                <XAxis dataKey="freq_hz" tick={{ fill: '#111111', fontSize: 10 }} />
                <YAxis tick={{ fill: '#111111', fontSize: 10 }} />
                <Tooltip contentStyle={{ backgroundColor: '#FFFFFF', borderColor: '#DDD6C7' }} />
                <Legend />
                <Line type="monotone" dataKey="noisy_db" name="Noisy FFT" stroke="#C7BFB0" dot={false} />
                <Line type="monotone" dataKey="filtered_db" name="Filtered FFT" stroke="#111111" dot={false} strokeWidth={2} />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      <div className="aero-card rounded-xl p-5">
        <h3 className="text-base font-bold font-serif mb-3">Multi-Filter Quantitative Comparison</h3>
        <div className="overflow-x-auto">
          <table className="w-full text-xs">
            <thead>
              <tr className="text-left text-[#57524A] border-b border-[#DDD6C7]">
                <th className="pb-2">Filter</th>
                <th className="pb-2">Input SNR (dB)</th>
                <th className="pb-2">Output SNR (dB)</th>
                <th className="pb-2">ΔSNR (dB)</th>
                <th className="pb-2">Filtered RMSE</th>
                <th className="pb-2">Correlation r</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#EFECE4]">
              {res.comparison.map((row, idx) => (
                <tr key={idx}>
                  <td className="py-2 font-semibold">{String(row.filter)}</td>
                  <td className="py-2 font-mono">{String(row.snr_input_db)}</td>
                  <td className="py-2 font-mono">{String(row.snr_output_db)}</td>
                  <td className="py-2 font-mono font-bold">{String(row.snr_improvement_db)}</td>
                  <td className="py-2 font-mono">{String(row.rmse_reconstructed)}</td>
                  <td className="py-2 font-mono">{String(row.correlation_reconstructed)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
