import { useRef, useState } from "react";
import { Minus, Plus, Maximize } from "lucide-react";
import type { Editor, Part } from "@/lib/assembly";

export function Schematic({ a, lib, selected, select, edit }: Editor) {
  const [zoom, scale] = useState(1),
    [pan, move] = useState([0, 0]);
  const drag = useRef<{ p?: Part; x: number; y: number; pan: number[] } | null>(
    null,
  );
  const pins = new Map<string, number[]>();
  const nets = new Map<string, number[][]>();
  for (const p of a.parts) {
    const terminals = lib.catalogue[p.kind].terminals;
    terminals.forEach((t, i) => {
      const vertical = !["resistor", "load"].includes(p.kind),
        delta = terminals.length === 1 ? 0 : i ? 32 : -32;
      const key = p.ref + "." + t,
        angle =
          ((p.rotation || 0) * Math.PI) / 180 + (vertical ? Math.PI / 2 : 0),
        point = [
          p.x + Math.round(delta * Math.cos(angle)),
          p.y + Math.round(delta * Math.sin(angle)),
        ];
      pins.set(key, point);
      const net = a.pins.find((c) => c.pin === key)?.net;
      if (net) nets.set(net, [...(nets.get(net) || []), point]);
    });
  }
  function start(e: React.PointerEvent<SVGElement>, p?: Part) {
    e.stopPropagation();
    const svg =
      e.currentTarget.ownerSVGElement || (e.currentTarget as SVGSVGElement);
    svg.setPointerCapture(e.pointerId);
    drag.current = { p, x: e.clientX, y: e.clientY, pan };
    if (p) select(p.ref);
  }
  function shift(e: React.PointerEvent<SVGSVGElement>, end: boolean) {
    const d = drag.current;
    if (!d) return;
    const factor = 1 / (e.currentTarget.getScreenCTM()?.a || 1) / zoom;
    const dx = (e.clientX - d.x) * factor,
      dy = (e.clientY - d.y) * factor;
    if (!d.p) move([d.pan[0] + dx, d.pan[1] + dy]);
    else if (end && Math.abs(dx) + Math.abs(dy) > 2)
      edit({
        ...a,
        parts: a.parts.map((p) =>
          p === d.p
            ? {
                ...p,
                x: Math.round(Math.min(765, Math.max(35, p.x + dx))),
                y: Math.round(Math.min(445, Math.max(35, p.y + dy))),
              }
            : p,
        ),
      });
    if (end) drag.current = null;
  }
  return (
    <section className="drawing">
      <svg
        viewBox="0 0 800 480"
        aria-label="Connected schematic"
        style={{ touchAction: "none" }}
        onPointerDown={(e) => start(e)}
        onPointerMove={(e) => shift(e, false)}
        onPointerUp={(e) => shift(e, true)}
        onPointerCancel={() => (drag.current = null)}
      >
        <g
          transform={
            "translate(400 240) scale(" +
            zoom +
            ") translate(" +
            (pan[0] - 400) +
            " " +
            (pan[1] - 240) +
            ")"
          }
        >
          {[...nets].map(([net, points]) => {
            const [x, y] = points[0];
            return (
              <g key={net}>
                {points.slice(1).map(([u, v], i) => (
                  <path
                    key={i}
                    d={
                      "M" +
                      x +
                      " " +
                      y +
                      (Math.abs(x - 400) > 120
                        ? "V" + v + "H" + u
                        : "H" + u + "V" + v)
                    }
                    stroke="#79a9f5"
                    strokeWidth="2.5"
                    fill="none"
                  />
                ))}
                {points.length > 2 && (
                  <circle cx={x} cy={y} r="6" fill="var(--link)" />
                )}
                <text x={x + 44} y={y - 12} fill="#9bc4ff" fontSize="16">
                  {net}
                </text>
              </g>
            );
          })}
          {a.parts.map((p) => (
            <g
              key={p.ref}
              role="button"
              tabIndex={0}
              aria-label={"Select " + p.ref}
              onKeyDown={(e) => {
                if (e.key === "Enter") select(p.ref);
              }}
              onPointerDown={(e) => start(e, p)}
              transform={"translate(" + p.x + " " + p.y + ")"}
              style={{ cursor: "grab" }}
            >
              <rect
                x="-38"
                y="-38"
                width="76"
                height="76"
                rx="6"
                fill="transparent"
                stroke={
                  lib.catalogue[p.kind].terminals.some(
                    (t) => !a.pins.find((c) => c.pin === p.ref + "." + t),
                  )
                    ? "var(--warning)"
                    : selected === p.ref
                      ? "#508ff5"
                      : "transparent"
                }
              />
              <g
                transform={"rotate(" + (p.rotation || 0) + ")"}
                stroke="#e6edf8"
                strokeWidth="3"
                fill="none"
              >
                {p.kind === "source" ? (
                  <>
                    <circle r="25" />
                    <path d="M0 -32V-25 M0 25V32 M-7 -10h14 M0 -17v14 M-7 10h14" />
                  </>
                ) : (
                  <path
                    d={
                      p.kind === "ground"
                        ? "M0 0v10 M-20 10h40 M-13 17h26 M-6 24h12"
                        : p.kind === "connector"
                          ? "M0 -32v17h8v-8 M0 32v-17h8v8"
                          : p.kind === "capacitor"
                            ? "M0 -32V-6 M-25 -6h50 M-25 6h50 M0 6V32"
                            : "M-32 0h6l5 -11 10 22 10 -22 10 22 10 -22 7 11h6"
                    }
                  />
                )}
              </g>
              <text
                fill="white"
                fontSize="18"
                x={p.kind === "source" ? -56 : 0}
                textAnchor="middle"
                y="60"
              >
                {p.ref}{" "}
                {p.kind !== "ground" &&
                  p.values.join(" / ") + " " + lib.catalogue[p.kind].unit}
              </text>
            </g>
          ))}
          {[...pins].map(([pin, [x, y]]) => (
            <circle
              key={pin}
              cx={x}
              cy={y}
              r="5"
              pointerEvents="none"
              fill={a.pins.some((c) => c.pin === pin) ? "#96bcfb" : "#f6bc58"}
            />
          ))}
        </g>
      </svg>
      <div className="row">
        <button
          aria-label="Zoom out"
          onClick={() => scale(Math.max(0.5, zoom - 0.2))}
        >
          <Minus />
        </button>
        {Math.round(zoom * 100)}%
        <button
          aria-label="Zoom in"
          onClick={() => scale(Math.min(4, zoom + 0.2))}
        >
          <Plus />
        </button>
        <button
          onClick={() => {
            scale(1);
            move([0, 0]);
          }}
        >
          <Maximize />
          Fit
        </button>
      </div>
    </section>
  );
}
