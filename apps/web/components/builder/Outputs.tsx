import { useEffect, useState } from "react";
import { request } from "@/lib/api";
import { bundle, post, route, type Result, type Open } from "@/lib/builder";
import type { Snapshot } from "@/lib/assembly";
import { Drawing } from "../workspace/Drawing";
import { Download, ArrowUpRight } from "lucide-react";

export function Outputs({
  project,
  sid,
  open,
  updated,
}: {
  project: string;
  sid: string;
  open: Open;
  updated: () => void;
}) {
  const [result, set] = useState<Result>(),
    [snapshot, save] = useState<Snapshot>(),
    [error, warn] = useState(""),
    [attempt, retry] = useState(0);
  useEffect(() => {
    let live = true,
      timer: ReturnType<typeof setTimeout>;
    async function check() {
      try {
        const state = await request<Result>(route(project) + "/results/" + sid);
        if (!live) return;
        set(state);
        const active = state.events.some((e) =>
          ["running", "waiting", "queued"].includes(e.state),
        );
        if (active) timer = setTimeout(check, 1400);
        else {
          const r = await request<Snapshot>(
            "/projects/" + project + "/snapshots/" + sid,
          );
          if (live) {
            save(r);
            updated();
          }
        }
      } catch (err) {
        if (live) warn(String(err));
      }
    }
    void check();
    return () => {
      live = false;
      clearTimeout(timer);
    };
  }, [project, sid, attempt, updated]);
  const active =
    result?.events.filter((e) =>
      ["queued", "running", "waiting"].includes(e.state),
    ) || [];
  async function stop() {
    try {
      for (const row of [...active].reverse())
        await post(
          "/projects/" + project + "/core/runs/" + row.job + "/cancel",
          {},
        );
      retry((x) => x + 1);
    } catch (err) {
      warn(String(err));
    }
  }
  const trace = result?.evidence.trace,
    a = snapshot?.assembly;
  const lo = trace ? Math.min(...trace) : 0,
    hi = trace ? Math.max(...trace) : 1;
  return (
    <section className="output">
      <div className="statuses">
        {!result
          ? "Connecting to recorded checks…"
          : result.events.map((e) => (
              <span key={e.name}>
                {e.name} ·{" "}
                {e.state === "completed"
                  ? snapshot?.checks[e.name]?.verdict || e.state
                  : e.state}
              </span>
            ))}
      </div>
      {result?.message && <p>{result.message}</p>}
      {a && (
        <div className="previews">
          {a.enclosure && (
            <button onClick={() => open("Mechanical", sid)}>
              <Drawing e={a.enclosure} b={a.board} />
              Enclosure · top view
            </button>
          )}
          {trace && (
            <button onClick={() => open("Simulation", sid)}>
              <svg
                aria-label="Recorded voltage over time"
                viewBox="0 0 240 120"
              >
                <path d="M32 8V98H228" stroke="currentColor" fill="none" />
                <polyline
                  fill="none"
                  stroke="var(--accent-blue)"
                  strokeWidth="2.5"
                  points={trace
                    .map((v, i) =>
                      [
                        32 + (196 * i) / (trace.length - 1),
                        98 - (84 * (v - lo)) / (hi - lo || 1),
                      ].join(","),
                    )
                    .join(" ")}
                />
                <g fill="currentColor" fontSize="11">
                  <text x="1" y="15">
                    {Number(hi.toPrecision(3))} V
                  </text>
                  <text x="32" y="113">
                    0
                  </text>
                  <text x="185" y="113">
                    {a.target?.duration_ms} ms
                  </text>
                </g>
              </svg>
              {result?.evidence.resistance} kΩ · {result?.evidence.count} cases
            </button>
          )}
        </div>
      )}
      {error && (
        <p role="alert">
          {error}{" "}
          <button
            onClick={() => {
              warn("");
              retry((x) => x + 1);
            }}
          >
            Retry
          </button>
        </p>
      )}
      <div className="actions">
        {!!active.length && <button onClick={stop}>Stop checks</button>}
        <button onClick={() => open("Schematic", sid)}>
          Open in workspace <ArrowUpRight />
        </button>
        <button onClick={() => open(a?.enclosure ? "Mechanical" : "Schematic")}>
          Edit
        </button>
        <button onClick={() => open("Evidence", sid)}>Review checks</button>
        {snapshot && (
          <button
            onClick={() => bundle(project, sid).catch((e) => warn(e.message))}
          >
            <Download />
            Download
          </button>
        )}
      </div>
    </section>
  );
}
