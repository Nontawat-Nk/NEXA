import type { ReactNode } from "react";

type Column<T> = {
  key: keyof T | string;
  header: string;
  render: (row: T) => ReactNode;
};

export function SimpleTable<T>({
  columns,
  rows,
}: {
  columns: Column<T>[];
  rows: T[];
}) {
  return (
    <div className="overflow-hidden rounded-[22px] border border-white/6">
      <table className="min-w-full divide-y divide-white/6 text-sm">
        <thead className="bg-white/5">
          <tr>
            {columns.map((column) => (
              <th
                key={column.header}
                className="px-4 py-3 text-left font-mono text-[11px] uppercase tracking-[0.24em] text-muted"
              >
                {column.header}
              </th>
            ))}
          </tr>
        </thead>
        <tbody className="divide-y divide-white/6">
          {rows.map((row, index) => (
            <tr key={index} className="bg-white/[0.015]">
              {columns.map((column) => (
                <td key={column.header} className="px-4 py-3 text-ink">
                  {column.render(row)}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
