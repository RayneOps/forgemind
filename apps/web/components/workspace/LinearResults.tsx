import { useState } from "react";
import { round } from "@/lib/assembly";
export type NetworkResult = {
  nodes_V: Record<string, number>;
  power_W: Record<string, number>;
  current_A: Record<string, number>;
  trace_ms_V: number[][];
  dc_range_V: number[];
  output_net: string;
  corners: number;
  residual_A: number;
};
export function LinearResults({ data: d }: { data: NetworkResult }) {
  const [index, set] = useState(0);
  const rows = d.trace_ms_V,
    max = Math.max(1e-12, ...rows.map((r) => Math.abs(r[1])));
  return (
    <section>
      <h3>DC operating point</h3>
      <p>
        {d.output_net} · {d.dc_range_V.map(round).join(" to ")} V · {d.corners}{" "}
        resistance corners · KCL residual {round(d.residual_A)} A
      </p>
      {Object.entries(d.nodes_V).map(([k, v]) => (
        <p key={k}>
          {k} · {round(v)} V
        </p>
      ))}
      <table>
        <thead>
          <tr>
            <th>Branch</th>
            <th>Current (A)</th>
            <th>Absorbed (W)</th>
          </tr>
        </thead>
        <tbody>
          {Object.entries(d.current_A).map(([k, v]) => (
            <tr key={k}>
              <td>{k}</td>
              <td>{round(v)}</td>
              <td>{round(d.power_W[k])}</td>
            </tr>
          ))}
        </tbody>
      </table>
      {!!rows.length && (
        <>
          <h3>Nominal step · {d.output_net}</h3>
          <svg viewBox="0 0 400 180" aria-label="Voltage versus time">
            <path stroke="currentColor" d="M0 90H400" />
            <polyline
              fill="none"
              stroke="var(--link)"
              strokeWidth={2}
              points={rows
                .map((r, i) => [4 * i, 90 - (85 * r[1]) / max].join(","))
                .join(" ")}
            />
            <circle
              r={4}
              cx={4 * index}
              cy={90 - (85 * rows[index][1]) / max}
              fill="currentColor"
            />
          </svg>
          <label>
            Cursor · {round(rows[index][0])} ms · {round(rows[index][1])} V
            <input
              type="range"
              min={0}
              max={rows.length - 1}
              value={index}
              onChange={(e) => set(Number(e.target.value))}
            />
          </label>
        </>
      )}
    </section>
  );
}
