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
      {title && <h4 className="text-xs font-semibold uppercase tracking-wider text-[#57524A] mb-3">{title}</h4>}
      <div className="overflow-x-auto">
        <table className="w-full text-xs border-collapse">
          <thead>
            <tr>
              <th className="p-2 text-left text-[#57524A] font-mono border border-[#DDD6C7] bg-[#EFECE4]">
                True \ Pred
              </th>
              {labels.map((lbl) => (
                <th key={lbl} className="p-2 text-center text-[#111111] font-mono border border-[#DDD6C7] bg-[#EFECE4]">
                  {lbl}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {matrix.map((row, rIdx) => (
              <tr key={labels[rIdx] || rIdx}>
                <td className="p-2 font-mono text-[#111111] border border-[#DDD6C7] bg-[#FAF8F4]">
                  {labels[rIdx]}
                </td>
                {row.map((val, cIdx) => {
                  const ratio = val / maxVal;
                  const bg =
                    rIdx === cIdx && val > 0
                      ? `rgba(17, 17, 17, ${0.14 + ratio * 0.72})`
                      : val > 0
                      ? 'rgba(221, 214, 199, 0.55)'
                      : '#FFFFFF';
                  const txtColor = rIdx === cIdx && ratio > 0.45 ? '#FFFFFF' : '#111111';
                  return (
                    <td
                      key={cIdx}
                      style={{ backgroundColor: bg, color: txtColor }}
                      className="p-2.5 text-center font-mono font-semibold border border-[#DDD6C7]"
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
