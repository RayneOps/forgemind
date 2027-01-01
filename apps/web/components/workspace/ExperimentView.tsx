import { useState } from "react";
import type { Design, Case } from "@/lib/core";

// Orthographic view of the authenticated binary STL, sorted back to front.
export function Mesh({ data }: { data: ArrayBuffer }) {
  const [angle, rotate] = useState(0.6);
  const view = new DataView(data);
  if (
    data.byteLength < 84 ||
    84 + 50 * view.getUint32(80, true) !== data.byteLength
  )
    return <p>STL preview unavailable. Invalid length.</p>;
  const faces = Array.from({ length: view.getUint32(80, true) }, (_, i) => {
    const points = [0, 1, 2].map((j) => {
      const [x, y, z] = [0, 4, 8].map((k) =>
        view.getFloat32(96 + 50 * i + 12 * j + k, true),
      );
      const u = x * Math.cos(angle) - y * Math.sin(angle),
        v = x * Math.sin(angle) + y * Math.cos(angle);
      return [u, -0.58 * v - 0.815 * z, 0.58 * z - 0.815 * v];
    });
    const [a, b, c] = points;
    return {
      points,
      visible: (b[0] - a[0]) * (c[1] - a[1]) < (b[1] - a[1]) * (c[0] - a[0]),
      depth: a[2] + b[2] + c[2],
    };
  }).sort((a, b) => a.depth - b.depth);
  const pts = faces.flatMap((f) => f.points);
  const radius =
    Math.max(...pts.flatMap(([x, y]) => [Math.abs(x), Math.abs(y)])) * 1.1;
  return (
    <>
      <svg
        aria-label="Generated STL"
        viewBox={[-radius, -radius, radius * 2, radius * 2].join(" ")}
        style={{ width: "100%", maxHeight: 310 }}
      >
        {faces
          .filter((f) => f.visible)
          .map((f, i) => (
            <polygon
              key={i}
              points={f.points.map((p) => p.slice(0, 2).join(",")).join(" ")}
              fill={f.points.every((p) => p[2] > 0) ? "#87dfdd" : "#418fae"}
              stroke="#17384b"
              strokeWidth={radius / 260}
            />
          ))}
      </svg>
      <label>
        Rotate STL · mm{" "}
        <input
          type="range"
          min="0"
          max="6.28"
          step=".01"
          value={angle}
          onChange={(e) => rotate(+e.target.value)}
        />
      </label>
    </>
  );
}

export function Circuit({ items, d, chartOnly=false }: { items: Case[]; d: Design; chartOnly?:boolean }) {
  const lo = Math.min(+d.V0, +d.Vs, +d.lower_V),
    hi = Math.max(+d.V0, +d.Vs, +d.upper_V);
  const y = (v: number) => 198 - (168 * (v - lo)) / (hi - lo);
  const x = 42 + (330 * Number(d.at_ms)) / Number(d.duration_ms);
  const corners = items.filter(c=>c.kOhm===items[0].kOhm);
  const points = (f: (values: number[]) => number) =>
    items[0].trace.map((_, i) =>
      [42 + (330 * i) / 120, y(f(corners.map((c) => c.trace[i])))].join(","),
    );
  return (
    <>
      {!chartOnly&&<svg viewBox="0 0 400 144" aria-label="Ideal series RC" width="100%">
        <path
          d="M60 44V22H145l7 -9 14 18 14 -18 14 18 14 -18 7 9H320V62M294 62H346M294 72H346M320 72V117H60V88"
          stroke="currentColor"
          strokeWidth="2"
          fill="none"
        />
        <circle cx="60" cy="66" r="22" stroke="currentColor" fill="none" />
        <text x="54" y="62" fill="currentColor">
          +
        </text>
        <text x="54" y="80" fill="currentColor">
          −
        </text>
        <text x="155" y="137" fill="currentColor">
          Return
        </text>
        {["Vs", "R", "C"].map((key, i) => (
          <g
            key={key}
            tabIndex={0}
            role="button"
            aria-label={"Edit " + key}
            onKeyDown={(e) => {
              if (e.key === "Enter") document.getElementById(key)?.focus();
            }}
            onClick={() => document.getElementById(key)?.focus()}
            style={{ cursor: "pointer" }}
          >
            <rect
              x={[8, 130, 249][i]}
              y={[35, 0, 42][i]}
              width="110"
              height="68"
              fill="transparent"
            />
            <text x={[88, 139, 242][i]} y={[69, 55, 68][i]} fill="#50bfee">
              {String(d[key])} {["V", "kΩ", "µF"][i]}
            </text>
          </g>
        ))}
      </svg>}
      {items.length > 0 && (
        <svg
          width="100%"
          viewBox="0 0 400 244"
          aria-label="Nominal voltage and tolerance envelope"
        >
          <path d="M42 30V198H372" fill="none" stroke="currentColor" />
          <rect
            x="42"
            width="330"
            y={y(Number(d.upper_V))}
            height={Math.max(1, y(Number(d.lower_V)) - y(Number(d.upper_V)))}
            fill="#dcab42"
            opacity=".6"
          />
          <polygon
            fill="#319ab7"
            opacity=".5"
            points={[
              ...points((a) => Math.min(...a)),
              ...points((a) => Math.max(...a)).reverse(),
            ].join(" ")}
          />
          {items
            .filter((c) => !c.case && c !== items[0])
            .map((c) => (
              <polyline
                key={c.kOhm}
                stroke="#a5bde0"
                strokeDasharray="3 4"
                fill="none"
                points={c.trace
                  .map((v, i) => [42 + (330 * i) / 120, y(v)].join(","))
                  .join(" ")}
              />
            ))}
          <polyline
            stroke="#79a9ff"
            strokeWidth="2"
            fill="none"
            points={points((a) => a[0]).join(" ")}
          />
          <path stroke="#ddd" strokeDasharray="4" d={"M" + x + " 30V198"} />
          <g fill="currentColor" fontSize="12">
            <text x="5" y="32">
              {hi} V
            </text>
            <text x="5" y="198">
              {lo} V
            </text>
            <text x="38" y="216">
              0
            </text>
            <text x="320" y="216">
              {d.duration_ms} ms
            </text>
            <text x={x} textAnchor="middle" y="19">
              {d.at_ms} ms
            </text>
            <text x="42" y="239">
              Nominal line · corner envelope · gold target band
            </text>
          </g>
        </svg>
      )}
    </>
  );
}
