import { useEffect, useState } from "react";
import type { Design, Run } from "@/lib/core";

export const labels: Record<string, string> = {
  "enclosure.v1": "Open-top enclosure",
  "rc_charge.v1": "RC selection",
  "divider.v1": "Unloaded divider",
  "oscillator.v1": "Damped oscillator",
  "pendulum.v1": "Simple pendulum",
};

export function Diagram({ d, run }: { d: Design; run?: Run }) {
  const [frame, seek] = useState(0),
    [playing, play] = useState(false);
  const samples = run?.series;
  useEffect(() => {
    if (!playing || !samples) return;
    const step = 1000 * (samples.time_s[1] - samples.time_s[0]);
    const start = performance.now() - frame * step;
    let timer = requestAnimationFrame(function tick(now) {
      const index = Math.floor((now - start) / step);
      seek(Math.min(index, samples!.values.length - 1));
      if (index >= samples!.values.length - 1) play(false);
      else if (index === frame) timer = requestAnimationFrame(tick);
    });
    return () => cancelAnimationFrame(timer);
  }, [playing, samples, frame]);
  const value = samples?.values[frame];
  const angle = ((value ?? Number(d.angle_deg)) * Math.PI) / 180 || 0;
  const x = 200 + 90 * Math.sin(angle),
    y = 110 + 90 * Math.cos(angle);
  const trace = run?.series;
  const lo = trace ? Math.min(0, ...trace.values) : 0;
  const hi = trace ? Math.max(0, ...trace.values) : 1;
  const offset = trace
    ? (44 * (value || 0)) / Math.max(Math.abs(lo), Math.abs(hi), 1e-12)
    : 0;
  const plotY = (value: number) => 170 - (140 * (value - lo)) / (hi - lo || 1);
  return (
    <>
      <svg
        width="100%"
        viewBox="0 0 400 225"
        role="img"
        aria-label={labels[String(d.model_id)] + " schematic"}
        fill="currentColor"
        fontSize="14"
      >
        {d.model_id === "divider.v1" ? (
          <>
            <path
              d="M70 80V24H215V36l-10 6 20 10-20 10 20 10-10 6V112H345M215 112V130l-10 6 20 10-20 10 20 10-10 6V200H70V132"
              stroke="currentColor"
              strokeWidth="2"
              fill="none"
            />
            <circle cx="70" cy="106" r="26" fill="none" stroke="currentColor" />
            <text x="64" y="100">
              +
            </text>
            <text x="64" y="122">
              −
            </text>
            <text x="105" y="110">
              {d.supply_V} V
            </text>
            <text x="240" y="58">
              {d.top_kohm} kΩ
            </text>
            <text x="240" y="162">
              {d.bottom_kohm} kΩ
            </text>
            <text x="275" y="104">
              Vout · open
            </text>
            <text x="118" y="219">
              Return
            </text>
          </>
        ) : d.model_id === "pendulum.v1" ? (
          <>
            <path
              d="M200 110V207"
              stroke="currentColor"
              strokeDasharray="4 5"
            />
            <line
              x1="200"
              y1="110"
              x2={x}
              y2={y}
              stroke="currentColor"
              strokeWidth="3"
            />
            <circle cx="200" cy="110" r="5" />
            <circle cx={x} cy={y} r="11" fill="#63ddd5" />
            <text x="12" y="30">
              {d.length_m} m
            </text>
            <text x="12" y="54">
              {d.angle_deg}° release
            </text>
          </>
        ) : (
          <>
            <g
              transform={
                "translate(40 0) scale(" +
                (200 + offset) / 200 +
                " 1) translate(-40 0)"
              }
            >
              <path
                d="M40 40V170M40 70H75l12 -16 24 32 24 -32 24 32 12 -16H240M40 135H122M166 117H122V153H166M148 122V148M148 135H240"
                stroke="currentColor"
                fill="none"
                strokeWidth="3"
              />
            </g>
            <g transform={"translate(" + offset + " 0)"}>
              <rect x="240" y="48" width="100" height="110" fill="#285b72" />
              <text x="265" y="108">
                {d.mass_kg} kg
              </text>
            </g>
            <text x="80" y="34">
              {d.spring_N_m} N/m
            </text>
            <text x="76" y="185">
              {d.damping_Ns_m} N·s/m
            </text>
            <text x="220" y="210">
              Start {d.displacement_m} m
            </text>
          </>
        )}
      </svg>
      {trace && (
        <div>
          <button
            disabled={
              window.matchMedia("(prefers-reduced-motion: reduce)").matches
            }
            onClick={() => {
              if (frame === trace.values.length - 1) seek(0);
              play(!playing);
            }}
          >
            {playing ? "Pause" : "Play"}
          </button>
          <label>
            Recorded motion · {trace.time_s[frame]?.toFixed(3)} s ·{" "}
            {value?.toPrecision(5)} {trace.unit}
            <input
              type="range"
              min="0"
              max={trace.values.length - 1}
              value={frame}
              onChange={(e) => {
                play(false);
                seek(+e.target.value);
              }}
            />
          </label>
        </div>
      )}
      {trace && (
        <svg
          width="100%"
          viewBox="0 0 410 215"
          aria-label={"Motion in " + trace.unit + " against time in seconds"}
          role="img"
        >
          <path
            d={"M65 30V170M65 " + plotY(0) + "H390"}
            stroke="currentColor"
            fill="none"
          />
          <polyline
            stroke="#63ddd5"
            fill="none"
            strokeWidth="2"
            points={trace.values
              .map((v, i) =>
                [65 + (325 * i) / (trace.values.length - 1), plotY(v)].join(
                  ",",
                ),
              )
              .join(" ")}
          />
          <g fill="currentColor" fontSize="12">
            <text x="3" y="17">
              {hi.toPrecision(4)} {trace.unit}
            </text>
            <text x="3" y="182">
              {lo.toPrecision(4)}
            </text>
            <text x="65" y="201">
              0 s
            </text>
            <text x="300" y="201">
              {trace.time_s.at(-1)?.toPrecision(5)} s
            </text>
          </g>
        </svg>
      )}
    </>
  );
}

export function Measurements({ run }: { run: Run }) {
  const check = run.verification;
  if (!check) return null;
  return (
    <>
      <table>
        <caption>Computed values</caption>
        <tbody>
          {Object.entries(run.metrics || {}).map(([key, v]) => (
            <tr key={key}>
              <th>{key}</th>
              <td>{v.toPrecision(8)}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <p>
        Reference {check.reference.toPrecision(8)} {check.unit}
      </p>
      <p>
        Maximum error {check.error.toExponential(3)} {check.unit} · limit{" "}
        {check.tolerance.toExponential(3)} {check.unit}
      </p>
    </>
  );
}

export function Parts({
  d,
  change,
}: {
  d: Design;
  change: (key: string, value: string) => void;
}) {
  const divider = d.model_id === "divider.v1";
  const values = [
    1, 1.2, 1.5, 1.8, 2.2, 2.7, 3.3, 3.9, 4.7, 5.6, 6.8, 8.2, 10, 12, 15, 18,
  ];
  return (
    <details>
      <summary>Synthetic ideal parts</summary>
      {(divider ? ["top_kohm", "bottom_kohm"] : ["R", "C"]).map((key) => (
        <label key={key}>
          {key === "R" ? "Add R" : key} · {key === "C" ? "µF" : "kΩ"}
          <select
            value=""
            onChange={(e) =>
              change(
                key,
                key === "R"
                  ? Array.from(
                      new Set([
                        ...String(d.R)
                          .split(",")
                          .map((v) => v.trim())
                          .filter(Boolean),
                        e.target.value,
                      ]),
                    ).join(",")
                  : e.target.value,
              )
            }
          >
            <option disabled value="">
              Choose value
            </option>
            {values.map((v) => (
              <option key={v}>{v}</option>
            ))}
          </select>
        </label>
      ))}
      <p>Ideal examples only. Tolerances remain as entered.</p>
    </details>
  );
}
