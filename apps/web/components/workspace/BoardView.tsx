import { useEffect, useState } from "react";
import type { Assembly, Layout, Track, Place } from "@/lib/assembly";
import { move } from "@/lib/placement";
import { EnvelopeView } from "./EnvelopeView";
import { post } from "@/lib/builder";

type Preview = {
  layout: Layout;
  pads: Record<string, number[]>;
  segments: { net: string; points: number[] }[];
  air: string[][];
  errors: string[];
  stack_gap_mm: number;
  verdict: string;
};
type Props = {
  a: Assembly;
  edit: (a: Assembly) => void;
  base: string;
  sid?: string;
};
export function BoardView({ a, edit, base, sid }: Props) {
  const [preview, set] = useState<Preview>(),
    [error, warn] = useState(""),
    [zoom, scale] = useState(1),
    [iso, tilt] = useState(false);
  const [track, wire] = useState<Track>({
    start: "",
    end: "",
    bend: "horizontal",
  });
  const b = a.board,
    e = a.enclosure;
  useEffect(() => {
    if (!b) return;
    const c = new AbortController();
    const timer = setTimeout(
      () =>
        post<Preview>(base + "/board/preview", a, c.signal)
          .then((d) => {
            if (!c.signal.aborted) {
              set(d);
              warn("");
            }
          })
          .catch((err) => {
            if (!c.signal.aborted) warn(String(err));
          }),
      220,
    );
    return () => {
      clearTimeout(timer);
      c.abort();
    };
  }, [a, b, base]);
  if (!b || !e)
    return (
      <p className="pad">
        Add an enclosure and board in Inspector. Confirm dimensions before
        placing components.
      </p>
    );
  if (!preview) return <p>{error || "Computing layout…"}</p>;
  const layout = a.layout ?? preview.layout;
  const change = (patch: Partial<Layout>) =>
    edit({ ...a, layout: { ...layout, ...patch } });
  const place = (p: Place, patch: Partial<Place>) =>
    change({
      places: layout.places.map((q) => (p === q ? { ...q, ...patch } : q)),
    });
  const pins = Object.keys(preview.pads);
  const applyRoute = async () => {
    try {
      const v = await post<Preview>(base + "/board/preview?auto=true", a);
      edit({ ...a, layout: v.layout });
    } catch (err) {
      warn(String(err));
    }
  };
  return (
    <section className="stack report">
      <h3>Board · synthetic fit only</h3>
      <p>
        Front copper · 0.25 mm tracks · dotted airwires are unrouted. Upper left
        origin. Cable space unknown.
      </p>
      <div className="row wraprow">
        <button onClick={() => scale(Math.min(5, zoom + 0.5))}>Zoom in</button>
        <button onClick={() => scale(Math.max(0.5, zoom - 0.5))}>
          Zoom out
        </button>
        <button onClick={() => tilt(!iso)}>
          {iso ? "Plan" : "3D envelopes"}
        </button>
        <button onClick={applyRoute}>Route remaining</button>
        <button
          disabled={!sid}
          onClick={() =>
            post<{ state: string; reason?: string; issues?: number }>(
              base + "/" + sid + "/drc",
              {},
            )
              .then((d) =>
                warn(d.state + " · " + (d.reason ?? d.issues + " issues")),
              )
              .catch((err) => warn(String(err)))
          }
        >
          KiCad DRC
        </button>
      </div>
      {error && <p role="status">{error}</p>}
      <div style={{ overflow: "auto", minHeight: 240 }}>
        {iso ? (
          <EnvelopeView b={b} e={e} layout={layout} zoom={zoom} />
        ) : (
          <svg
            aria-label="Board plan"
            style={{ width: zoom * 100 + "%", maxWidth: "none" }}
            viewBox={[-5, -10, b.length + 15, b.width + 20].join(" ")}
          >
            <g>
              <rect
                width={b.length}
                height={b.width}
                fill="var(--tint)"
                stroke="var(--link)"
                strokeWidth=".2"
              />
              {layout.keepouts.map(([x, y, u, v], i) => (
                <rect
                  key={i}
                  x={Math.min(x, u)}
                  y={Math.min(y, v)}
                  width={Math.abs(u - x)}
                  height={Math.abs(v - y)}
                  fill="#e9987360"
                />
              ))}
              {preview.segments.map(({ points: [x, y, u, v] }, i) => (
                <line
                  key={i}
                  x1={x}
                  y1={y}
                  x2={u}
                  y2={v}
                  stroke="#bc6929"
                  strokeWidth=".25"
                />
              ))}
              {preview.air.map(([p, q]) => (
                <line
                  key={p + q}
                  x1={preview.pads[p][0]}
                  y1={preview.pads[p][1]}
                  x2={preview.pads[q][0]}
                  y2={preview.pads[q][1]}
                  stroke="var(--link)"
                  strokeWidth=".15"
                  strokeDasharray="1 1"
                />
              ))}
              {layout.places.map((p) => {
                const w = p.angle % 180 ? 2 : 4,
                  h = 6 - w;
                return (
                  <g
                    key={p.ref}
                    style={{
                      touchAction: "none",
                      cursor: p.locked ? "default" : "grab",
                    }}
                    onPointerDown={(ev) => {
                      if (!p.locked)
                        ev.currentTarget.setPointerCapture(ev.pointerId);
                    }}
                    onPointerUp={(ev) => {
                      if (
                        p.locked ||
                        !ev.currentTarget.hasPointerCapture(ev.pointerId)
                      )
                        return;
                      const t =
                        ev.currentTarget.ownerSVGElement?.getScreenCTM();
                      if (!t) return;
                      const pos = new DOMPoint(
                        ev.clientX,
                        ev.clientY,
                      ).matrixTransform(t.inverse());
                      place(p, move(move(p, "x", pos.x), "y", pos.y));
                    }}
                    transform={"translate(" + p.x + " " + p.y + ")"}
                  >
                    <rect
                      x={-w}
                      y={-h}
                      width={2 * w}
                      height={2 * h}
                      fill="var(--paper)"
                      fillOpacity=".75"
                      stroke="var(--ink)"
                      strokeWidth=".15"
                    />
                    <text
                      y={-h - 0.7}
                      textAnchor="middle"
                      fontSize="1.4"
                      fill="var(--ink)"
                    >
                      {p.ref}
                    </text>
                  </g>
                );
              })}
              {Object.entries(preview.pads).map(([pin, [x, y]]) => (
                <circle key={pin} cx={x} cy={y} r=".6" fill="#b86b22">
                  <title>{pin}</title>
                </circle>
              ))}
            </g>
          </svg>
        )}
      </div>
      <strong>
        {preview.verdict} · {preview.air.length} unrouted ·{" "}
        {preview.stack_gap_mm.toFixed(2)} mm above stack
      </strong>
      <p>
        {[
          ...preview.errors,
          ...preview.air.map((pair) => pair.join(" ↔ ")),
        ].join(" · ")}
      </p>
      {(["gap", "thickness"] as const).map((k) => (
        <label key={k}>
          {k} (mm)
          <input
            type="number"
            step=".05"
            value={layout[k]}
            onChange={(ev) => change({ [k]: +ev.target.value })}
          />
        </label>
      ))}
      {(["pitch", "opening"] as const).map((k) => (
        <label key={k}>
          {k === "pitch"
            ? "Pair of 2 mm square floor holes · pitch"
            : "Front opening · width, 6 mm tall"}{" "}
          (mm)
          <input
            type="number"
            value={e.features?.[k] ?? ""}
            onChange={(ev) =>
              edit({
                ...a,
                enclosure: {
                  ...e,
                  features: {
                    ...e.features,
                    [k]: ev.target.value ? +ev.target.value : null,
                  },
                },
              })
            }
          />
        </label>
      ))}
      <h3>Placement · 0.5 mm snap</h3>
      {layout.places.map((p) => (
        <div className="row wraprow" key={p.ref}>
          <strong>{p.ref}</strong>
          {(["x", "y"] as const).map((k) => (
            <label key={k}>
              {k}
              <input
                aria-label={p.ref + " board " + k}
                type="number"
                step=".5"
                style={{ width: 76 }}
                disabled={p.locked}
                value={p[k]}
                onChange={(ev) => place(p, move(p, k, +ev.target.value))}
              />
            </label>
          ))}
          <button
            disabled={p.locked}
            onClick={() => place(p, { angle: (p.angle + 90) % 360 })}
          >
            {p.angle}° ↻
          </button>
          <button onClick={() => place(p, { locked: !p.locked })}>
            {p.locked ? "Unlock" : "Lock"}
          </button>
        </div>
      ))}
      <details>
        <summary>Rectangular keepouts · mm</summary>
        {layout.keepouts.map((box, i) => (
          <div className="row wraprow" key={i}>
            {box.map((v, j) => (
              <label key={j}>
                {["X1", "Y1", "X2", "Y2"][j]}
                <input
                  style={{ width: 70 }}
                  type="number"
                  value={v}
                  onChange={(ev) =>
                    change({
                      keepouts: layout.keepouts.map((r, n) =>
                        n === i
                          ? r.map((x, k) =>
                              j === k ? Number(ev.target.value) : x,
                            )
                          : r,
                      ),
                    })
                  }
                />
              </label>
            ))}
            <button
              onClick={() =>
                change({ keepouts: layout.keepouts.filter((_, n) => i !== n) })
              }
            >
              Remove keepout
            </button>
          </div>
        ))}
        <button
          disabled={layout.keepouts.length >= 8}
          onClick={() =>
            change({ keepouts: [...layout.keepouts, [0, 0, 5, 5]] })
          }
        >
          Add keepout
        </button>
      </details>
      <h3>Manual copper</h3>
      {(["start", "end"] as const).map((k) => (
        <label key={k}>
          {k}
          <select
            value={track[k]}
            onChange={(ev) => wire({ ...track, [k]: ev.target.value })}
          >
            <option value="">Choose pin</option>
            {pins.map((pin) => (
              <option key={pin}>{pin}</option>
            ))}
          </select>
        </label>
      ))}
      <button
        onClick={() =>
          wire({
            ...track,
            bend: track.bend === "horizontal" ? "vertical" : "horizontal",
          })
        }
      >
        {track.bend} first
      </button>
      <button
        disabled={!track.start || !track.end}
        onClick={() => change({ tracks: [...layout.tracks, track] })}
      >
        Add track
      </button>
      {layout.tracks.map((t, i) => (
        <button
          key={i}
          onClick={() =>
            change({ tracks: layout.tracks.filter((_, j) => i !== j) })
          }
        >
          Remove {t.start} → {t.end}
        </button>
      ))}
    </section>
  );
}
