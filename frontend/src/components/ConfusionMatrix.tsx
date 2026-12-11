import React from 'react';

interface ConfusionMatrixProps {
  matrix: number[][];
  labels: string[];
  title?: string;
}

export const ConfusionMatrix: React.FC<ConfusionMatrixProps> = ({
  matrix,
  labels,
  title = 'Held-Out Confusion Matrix',
}) => {
  const maxVal = Math.max(1, ...matrix.flat());

  return (
    <div>
      {title && <h4 className="text-xs font-mono uppercase tracking-wider text-slate-400 mb-3">{title}</h4>}
      <div className="overflow-x-auto">
        <table className="w-full text-xs border-collapse">
          <thead>
            <tr>
              <th className="p-2 text-left text-slate-500 font-mono border border-[#1E2D4A] bg-[#070D19]">
                True \ Pred
              </th>
              {labels.map((lbl) => (
                <th
                  key={lbl}
                  className="p-2 text-center text-cyan-300 font-mono border border-[#1E2D4A] bg-[#070D19]"
                >
                  {lbl}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {matrix.map((row, rIdx) => (
              <tr key={labels[rIdx] || rIdx}>
                <td className="p-2 font-mono text-slate-300 border border-[#1E2D4A] bg-[#070D19]">
                  {labels[rIdx]}
                </td>
                {row.map((val, cIdx) => {
                  const ratio = val / maxVal;
                  const isDiag = rIdx === cIdx;
                  const bg = isDiag
                    ? `rgba(16, 185, 129, ${0.12 + ratio * 0.45})`
                    : val > 0
                    ? `rgba(245, 158, 11, ${0.12 + ratio * 0.4})`
                    : 'rgba(11, 18, 32, 0.7)';
                  return (
                    <td
                      key={cIdx}
                      style={{ backgroundColor: bg }}
                      className="p-2.5 text-center font-mono font-semibold text-white border border-[#1E2D4A]"
                    >
                      {val}
                    </td>
                  );
                })}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
};
