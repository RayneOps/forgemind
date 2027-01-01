"use client";
import { useEffect, useState, useCallback } from "react";
import { useParams, useRouter } from "next/navigation";
import { useAuth } from "@/lib/auth-context";

import {
  getProject,
  listArtifacts,
  listJobs,
  listRequirements,
  createEngineeringPlan,
  listAgentTasks,
  analyzeControlSystem,
  compileFirmware,
  analyzeCircuit,
  generateCAD,
  addRequirement,
  getJob,
  type Project,
  type Artifact,
  type EngineeringJob,
  type Requirement,
  type AgentTask,
} from "@/lib/api";

import Core from "@/components/workspace/Core";
type WorkspaceTab =
  | "core"
  | "overview"
  | "control"
  | "firmware"
  | "electronics"
  | "cad"
  | "agents"
  | "artifacts"
  | "requirements";

const VERIFY_COLORS: Record<string, string> = {
  conceptual: "var(--text-muted)",
  calculated: "var(--accent-cyan)",
  geometry_validated: "var(--accent-blue)",
  compilation_verified: "var(--accent-green)",
  simulation_completed: "var(--accent-purple)",
};

function JobStatusBadge({ status }: { status: string }) {
  const colors: Record<string, string> = {
    queued: "var(--text-muted)",
    running: "var(--accent-orange)",
    completed: "var(--accent-green)",
    failed: "var(--accent-red)",
    cancelled: "var(--text-muted)",
  };
  return (
    <span
      style={{
        fontSize: "10px",
        fontWeight: 600,
        color: colors[status] || "var(--text-muted)",
        textTransform: "uppercase",
        letterSpacing: "0.05em",
      }}
    >
      {status === "running" && (
        <span
          className="pulse-dot"
          style={{
            display: "inline-block",
            width: "6px",
            height: "6px",
            borderRadius: "50%",
            background: "var(--accent-orange)",
            marginRight: "4px",
          }}
        />
      )}
      {status}
    </span>
  );
}

function ControlAnalysisTab({ projectId }: { projectId: string }) {
  const [num, setNum] = useState("1");
  const [den, setDen] = useState("1 2 1");
  const [tEnd, setTEnd] = useState("10");
  const [kp, setKp] = useState("");
  const [ki, setKi] = useState("");
  const [kd, setKd] = useState("");
  const [job, setJob] = useState<EngineeringJob | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const run = async () => {
    setLoading(true);
    setError("");
    try {
      const spec = {
        numerator: num.trim().split(/\s+/).map(Number),
        denominator: den.trim().split(/\s+/).map(Number),
        t_end: Number(tEnd),
        ...(kp
          ? {
              pid_kp: Number(kp),
              pid_ki: Number(ki || 0),
              pid_kd: Number(kd || 0),
            }
          : {}),
      };
      const j = await analyzeControlSystem(projectId, spec);
      setJob(j);
      // Poll until complete
      let attempts = 0;
      const poll = setInterval(async () => {
        attempts++;
        const updated = await getJob(j.id);
        setJob(updated);
        if (
          (updated.status !== "running" && updated.status !== "queued") ||
          attempts > 30
        ) {
          clearInterval(poll);
          setLoading(false);
        }
      }, 1000);
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : "Analysis failed");
      setLoading(false);
    }
  };

  const outputs = job?.outputs_json as Record<string, unknown> | undefined;

  return (
    <div style={{ padding: "20px", overflowY: "auto", height: "100%" }}>
      <h3 style={{ fontSize: "16px", fontWeight: 700, marginBottom: "4px" }}>
        Control System Analysis
      </h3>
      <p
        style={{
          color: "var(--text-muted)",
          fontSize: "12px",
          marginBottom: "20px",
        }}
      >
        Real analysis via scipy.signal — transfer functions, PID design, step
        response. Gain and phase margins unavailable
      </p>

      <div
        style={{
          display: "grid",
          gridTemplateColumns: "1fr 1fr",
          gap: "20px",
          marginBottom: "20px",
        }}
      >
        <div>
          <label
            style={{
              display: "block",
              fontSize: "12px",
              color: "var(--text-secondary)",
              marginBottom: "6px",
            }}
          >
            Numerator coefficients (space-separated)
          </label>
          <input
            className="eng-input mono"
            value={num}
            onChange={(e) => setNum(e.target.value)}
            placeholder="e.g. 1"
          />
          <div
            style={{
              fontSize: "11px",
              color: "var(--text-muted)",
              marginTop: "4px",
            }}
          >
            G(s) numerator: highest to lowest power
          </div>
        </div>
        <div>
          <label
            style={{
              display: "block",
              fontSize: "12px",
              color: "var(--text-secondary)",
              marginBottom: "6px",
            }}
          >
            Denominator coefficients (space-separated)
          </label>
          <input
            className="eng-input mono"
            value={den}
            onChange={(e) => setDen(e.target.value)}
            placeholder="e.g. 1 2 1"
          />
          <div
            style={{
              fontSize: "11px",
              color: "var(--text-muted)",
              marginTop: "4px",
            }}
          >
            G(s) denominator: e.g. &quot;1 2 1&quot; = s² + 2s + 1
          </div>
        </div>
      </div>

      <div
        style={{
          background: "var(--bg-secondary)",
          border: "1px solid var(--border)",
          borderRadius: "8px",
          padding: "16px",
          marginBottom: "20px",
        }}
      >
        <div
          style={{
            fontSize: "12px",
            color: "var(--text-secondary)",
            marginBottom: "12px",
            fontWeight: 600,
          }}
        >
          PID Controller (optional — unity feedback)
        </div>
        <div
          style={{
            display: "grid",
            gridTemplateColumns: "1fr 1fr 1fr 1fr",
            gap: "12px",
          }}
        >
          <div>
            <label style={{ fontSize: "11px", color: "var(--text-muted)" }}>
              Kp (Proportional)
            </label>
            <input
              className="eng-input mono"
              value={kp}
              onChange={(e) => setKp(e.target.value)}
              placeholder="e.g. 10"
              style={{ marginTop: "4px" }}
            />
          </div>
          <div>
            <label style={{ fontSize: "11px", color: "var(--text-muted)" }}>
              Ki (Integral)
            </label>
            <input
              className="eng-input mono"
              value={ki}
              onChange={(e) => setKi(e.target.value)}
              placeholder="e.g. 1"
              style={{ marginTop: "4px" }}
            />
          </div>
          <div>
            <label style={{ fontSize: "11px", color: "var(--text-muted)" }}>
              Kd (Derivative)
            </label>
            <input
              className="eng-input mono"
              value={kd}
              onChange={(e) => setKd(e.target.value)}
              placeholder="e.g. 2"
              style={{ marginTop: "4px" }}
            />
          </div>
          <div>
            <label style={{ fontSize: "11px", color: "var(--text-muted)" }}>
              Simulation time (s)
            </label>
            <input
              className="eng-input mono"
              value={tEnd}
              onChange={(e) => setTEnd(e.target.value)}
              placeholder="10"
              style={{ marginTop: "4px" }}
            />
          </div>
        </div>
      </div>

      {error && (
        <div
          style={{
            color: "var(--accent-red)",
            marginBottom: "16px",
            fontSize: "13px",
          }}
        >
          {error}
        </div>
      )}

      <button className="btn-primary" onClick={run} disabled={loading}>
        {loading ? "⏳ Analyzing…" : "▶ Run Analysis"}
      </button>

      {job && (
        <div style={{ marginTop: "24px" }}>
          <div
            style={{
              display: "flex",
              alignItems: "center",
              gap: "12px",
              marginBottom: "16px",
            }}
          >
            <JobStatusBadge status={job.status} />
            {!!outputs?.verification_state && (
              <span
                style={{
                  fontSize: "11px",
                  color:
                    VERIFY_COLORS[outputs.verification_state as string] ||
                    "var(--text-muted)",
                  fontWeight: 600,
                }}
              >
                {String(outputs.verification_state).toUpperCase()}
              </span>
            )}
          </div>

          {!!outputs?.success &&
            (() => {
              const sr = outputs.step_response as Record<string, unknown>;
              const stab = outputs.stability as Record<string, unknown>;
              const warn = outputs.warnings as string[];
              return (
                <div>
                  {warn?.length > 0 && (
                    <div
                      style={{
                        background: "rgba(239,68,68,0.08)",
                        border: "1px solid rgba(239,68,68,0.3)",
                        borderRadius: "6px",
                        padding: "10px 14px",
                        marginBottom: "16px",
                      }}
                    >
                      {warn.map((w, i) => (
                        <div
                          key={i}
                          style={{
                            color: "var(--accent-red)",
                            fontSize: "12px",
                          }}
                        >
                          ⚠ {w}
                        </div>
                      ))}
                    </div>
                  )}
                  <div
                    style={{
                      display: "grid",
                      gridTemplateColumns: "repeat(4, 1fr)",
                      gap: "12px",
                      marginBottom: "20px",
                    }}
                  >
                    {[
                      {
                        label: "Steady State",
                        value:
                          sr?.steady_state !== null
                            ? Number(sr?.steady_state).toFixed(4)
                            : "N/A",
                        unit: "",
                      },
                      {
                        label: "Rise Time",
                        value:
                          sr?.rise_time_s != null ? `${sr.rise_time_s}` : "N/A",
                        unit: "s",
                      },
                      {
                        label: "Settling Time",
                        value:
                          sr?.settling_time_s != null
                            ? `${sr.settling_time_s}`
                            : "N/A",
                        unit: "s",
                      },
                      {
                        label: "Overshoot",
                        value:
                          sr?.overshoot_pct != null
                            ? `${sr.overshoot_pct}`
                            : "0",
                        unit: "%",
                      },
                    ].map((m, i) => (
                      <div key={i} className="metric-card">
                        <div className="metric-value">
                          {m.value}
                          <span className="metric-unit">{m.unit}</span>
                        </div>
                        <div className="metric-label">{m.label}</div>
                      </div>
                    ))}
                  </div>
                  <div
                    style={{
                      display: "grid",
                      gridTemplateColumns: "1fr 1fr",
                      gap: "12px",
                      marginBottom: "20px",
                    }}
                  >
                    <div className="metric-card">
                      <div
                        style={{
                          fontSize: "11px",
                          color: "var(--text-muted)",
                          marginBottom: "8px",
                          textTransform: "uppercase",
                          letterSpacing: "0.05em",
                        }}
                      >
                        Stability
                      </div>
                      <div
                        style={{
                          color: stab?.is_stable
                            ? "var(--accent-green)"
                            : "var(--accent-red)",
                          fontWeight: 700,
                        }}
                      >
                        {stab?.is_stable ? "✓ STABLE" : "✗ UNSTABLE"}
                      </div>
                      {stab?.gain_margin_db != null && (
                        <div
                          style={{
                            fontSize: "12px",
                            color: "var(--text-secondary)",
                            marginTop: "6px",
                          }}
                        >
                          Gain margin: {String(stab.gain_margin_db)} dB
                        </div>
                      )}
                      {stab?.phase_margin_deg != null && (
                        <div
                          style={{
                            fontSize: "12px",
                            color: "var(--text-secondary)",
                          }}
                        >
                          Phase margin: {String(stab.phase_margin_deg)}°
                        </div>
                      )}
                    </div>
                    <div className="metric-card">
                      <div
                        style={{
                          fontSize: "11px",
                          color: "var(--text-muted)",
                          marginBottom: "8px",
                          textTransform: "uppercase",
                          letterSpacing: "0.05em",
                        }}
                      >
                        Poles
                      </div>
                      {(stab?.poles as Array<{ real: number; imag: number }>)
                        ?.slice(0, 4)
                        .map((p, i) => (
                          <div
                            key={i}
                            className="mono"
                            style={{
                              fontSize: "12px",
                              color:
                                p.real < 0
                                  ? "var(--accent-green)"
                                  : "var(--accent-red)",
                            }}
                          >
                            {p.real.toFixed(3)} {p.imag >= 0 ? "+" : ""}
                            {p.imag.toFixed(3)}j
                          </div>
                        ))}
                    </div>
                  </div>
                  {/* Step response chart (simple SVG) */}
                  <StepResponseChart data={sr} />
                  <div
                    style={{
                      background: "var(--bg-secondary)",
                      borderRadius: "6px",
                      padding: "12px",
                      marginTop: "16px",
                    }}
                  >
                    <div
                      style={{
                        fontSize: "11px",
                        color: "var(--text-muted)",
                        marginBottom: "6px",
                        textTransform: "uppercase",
                        letterSpacing: "0.05em",
                      }}
                    >
                      Assumptions & Limitations
                    </div>
                    {(outputs.assumptions as string[])?.map((a, i) => (
                      <div
                        key={i}
                        style={{
                          fontSize: "12px",
                          color: "var(--text-secondary)",
                        }}
                      >
                        • {a}
                      </div>
                    ))}
                    {(outputs.limitations as string[])?.map((l, i) => (
                      <div
                        key={i}
                        style={{ fontSize: "12px", color: "var(--text-muted)" }}
                      >
                        ⚠ {l}
                      </div>
                    ))}
                  </div>
                </div>
              );
            })()}

          {job.error_message && (
            <div
              style={{
                color: "var(--accent-red)",
                background: "rgba(239,68,68,0.08)",
                padding: "12px",
                borderRadius: "6px",
                fontSize: "13px",
              }}
            >
              {job.error_message}
            </div>
          )}
        </div>
      )}
    </div>
  );
}

function StepResponseChart({
  data,
}: {
  data: Record<string, unknown> | undefined;
}) {
  if (!data?.time || !data?.amplitude) return null;
  const times = data.time as number[];
  const amps = data.amplitude as number[];
  if (!times.length || !amps.length) return null;

  const W = 600,
    H = 200,
    PAD = 40;
  const minT = times[0],
    maxT = times[times.length - 1];
  const minA = Math.min(...amps),
    maxA = Math.max(...amps);
  const rangeA = maxA - minA || 1;
  const rangeT = maxT - minT || 1;

  const toX = (t: number) => PAD + ((t - minT) / rangeT) * (W - 2 * PAD);
  const toY = (a: number) => H - PAD - ((a - minA) / rangeA) * (H - 2 * PAD);

  // Downsample for SVG
  const step = Math.max(1, Math.floor(times.length / 200));
  const pts = times
    .filter((_, i) => i % step === 0)
    .map((t, i) => `${toX(t)},${toY(amps[i * step])}`)
    .join(" ");

  return (
    <div
      style={{
        background: "var(--bg-secondary)",
        borderRadius: "6px",
        padding: "12px",
      }}
    >
      <div
        style={{
          fontSize: "11px",
          color: "var(--text-muted)",
          marginBottom: "8px",
          textTransform: "uppercase",
          letterSpacing: "0.05em",
        }}
      >
        Step Response
      </div>
      <svg width="100%" viewBox={`0 0 ${W} ${H}`} style={{ display: "block" }}>
        {/* Grid */}
        {[0.25, 0.5, 0.75, 1].map((f) => (
          <line
            key={f}
            x1={PAD}
            y1={toY(minA + f * rangeA)}
            x2={W - PAD}
            y2={toY(minA + f * rangeA)}
            stroke="rgba(59,130,246,0.1)"
            strokeWidth="1"
          />
        ))}
        {/* Steady state line */}
        {data.steady_state != null && (
          <line
            x1={PAD}
            y1={toY(data.steady_state as number)}
            x2={W - PAD}
            y2={toY(data.steady_state as number)}
            stroke="rgba(16,185,129,0.4)"
            strokeWidth="1"
            strokeDasharray="4 4"
          />
        )}
        {/* Response curve */}
        <polyline
          points={pts}
          fill="none"
          stroke="var(--accent-blue)"
          strokeWidth="2"
        />
        {/* Axes */}
        <line
          x1={PAD}
          y1={PAD}
          x2={PAD}
          y2={H - PAD}
          stroke="var(--border-accent)"
          strokeWidth="1"
        />
        <line
          x1={PAD}
          y1={H - PAD}
          x2={W - PAD}
          y2={H - PAD}
          stroke="var(--border-accent)"
          strokeWidth="1"
        />
        <text
          x={PAD - 4}
          y={H - PAD + 16}
          fill="var(--text-muted)"
          fontSize="10"
          textAnchor="middle"
        >
          {minT.toFixed(0)}
        </text>
        <text
          x={W - PAD}
          y={H - PAD + 16}
          fill="var(--text-muted)"
          fontSize="10"
          textAnchor="middle"
        >
          {maxT.toFixed(1)}s
        </text>
        <text
          x={PAD - 6}
          y={toY(maxA) + 4}
          fill="var(--text-muted)"
          fontSize="10"
          textAnchor="end"
        >
          {maxA.toFixed(2)}
        </text>
      </svg>
    </div>
  );
}

function FirmwareTab({ projectId }: { projectId: string }) {
  const [language, setLanguage] = useState<"c" | "cpp">("c");
  const [board, setBoard] = useState("generic");
  const [description, setDescription] = useState("");
  const [peripherals, setPeripherals] = useState<string[]>([]);
  const [customCode, setCustomCode] = useState("");
  const [useCustom, setUseCustom] = useState(false);
  const [job, setJob] = useState<EngineeringJob | null>(null);
  const [loading, setLoading] = useState(false);

  const BOARDS = ["generic", "arduino_uno", "esp32", "stm32f4"];
  const PERIPS = ["gpio", "uart", "spi", "i2c", "pwm", "adc"];

  const togglePeripheral = (p: string) =>
    setPeripherals((prev) =>
      prev.includes(p) ? prev.filter((x) => x !== p) : [...prev, p],
    );

  const compile = async () => {
    setLoading(true);
    try {
      const spec = {
        language,
        board,
        description: description || "Generated firmware",
        peripherals,
        ...(useCustom && customCode ? { source_code: customCode } : {}),
      };
      const j = await compileFirmware(projectId, spec);
      setJob(j);
      let attempts = 0;
      const poll = setInterval(async () => {
        attempts++;
        const updated = await getJob(j.id);
        setJob(updated);
        if (
          (updated.status !== "running" && updated.status !== "queued") ||
          attempts > 30
        ) {
          clearInterval(poll);
          setLoading(false);
        }
      }, 1000);
    } catch (e) {
      console.error(e);
      setLoading(false);
    }
  };

  const outputs = job?.outputs_json as Record<string, unknown> | undefined;

  return (
    <div style={{ padding: "20px", overflowY: "auto", height: "100%" }}>
      <h3 style={{ fontSize: "16px", fontWeight: 700, marginBottom: "4px" }}>
        Firmware Development
      </h3>
      <p
        style={{
          color: "var(--text-muted)",
          fontSize: "12px",
          marginBottom: "20px",
        }}
      >
        Real compilation via GCC 10.3.0 — generates and compiles C/C++ firmware
      </p>

      <div
        style={{
          display: "grid",
          gridTemplateColumns: "1fr 1fr",
          gap: "16px",
          marginBottom: "16px",
        }}
      >
        <div>
          <label
            style={{
              fontSize: "12px",
              color: "var(--text-secondary)",
              display: "block",
              marginBottom: "6px",
            }}
          >
            Language
          </label>
          <div style={{ display: "flex", gap: "8px" }}>
            {(["c", "cpp"] as const).map((l) => (
              <button
                key={l}
                onClick={() => setLanguage(l)}
                style={{
                  padding: "6px 16px",
                  borderRadius: "6px",
                  border: `1px solid ${language === l ? "var(--accent-blue)" : "var(--border)"}`,
                  background:
                    language === l ? "rgba(59,130,246,0.15)" : "transparent",
                  color:
                    language === l
                      ? "var(--accent-blue)"
                      : "var(--text-secondary)",
                  cursor: "pointer",
                  fontSize: "13px",
                  fontWeight: 600,
                }}
              >
                {l.toUpperCase()}
              </button>
            ))}
          </div>
        </div>
        <div>
          <label
            style={{
              fontSize: "12px",
              color: "var(--text-secondary)",
              display: "block",
              marginBottom: "6px",
            }}
          >
            Target Board
          </label>
          <select
            className="eng-input"
            value={board}
            onChange={(e) => setBoard(e.target.value)}
          >
            {BOARDS.map((b) => (
              <option key={b} value={b}>
                {b}
              </option>
            ))}
          </select>
        </div>
      </div>

      <div style={{ marginBottom: "16px" }}>
        <label
          style={{
            fontSize: "12px",
            color: "var(--text-secondary)",
            display: "block",
            marginBottom: "6px",
          }}
        >
          Description
        </label>
        <input
          className="eng-input"
          value={description}
          onChange={(e) => setDescription(e.target.value)}
          placeholder="e.g. LED blink with PWM dimming via UART control"
        />
      </div>

      <div style={{ marginBottom: "16px" }}>
        <label
          style={{
            fontSize: "12px",
            color: "var(--text-secondary)",
            display: "block",
            marginBottom: "8px",
          }}
        >
          Peripherals
        </label>
        <div style={{ display: "flex", gap: "8px", flexWrap: "wrap" }}>
          {PERIPS.map((p) => (
            <button
              key={p}
              onClick={() => togglePeripheral(p)}
              style={{
                padding: "4px 12px",
                borderRadius: "20px",
                border: `1px solid ${peripherals.includes(p) ? "var(--accent-cyan)" : "var(--border)"}`,
                background: peripherals.includes(p)
                  ? "rgba(6,182,212,0.15)"
                  : "transparent",
                color: peripherals.includes(p)
                  ? "var(--accent-cyan)"
                  : "var(--text-muted)",
                cursor: "pointer",
                fontSize: "12px",
                textTransform: "uppercase",
              }}
            >
              {p}
            </button>
          ))}
        </div>
      </div>

      <div style={{ marginBottom: "16px" }}>
        <label
          style={{
            display: "flex",
            alignItems: "center",
            gap: "8px",
            cursor: "pointer",
            fontSize: "13px",
            color: "var(--text-secondary)",
          }}
        >
          <input
            type="checkbox"
            checked={useCustom}
            onChange={(e) => setUseCustom(e.target.checked)}
          />
          Provide custom source code to compile
        </label>
        {useCustom && (
          <textarea
            className="eng-input code-block"
            value={customCode}
            onChange={(e) => setCustomCode(e.target.value)}
            rows={12}
            placeholder="// Paste your C/C++ source code here"
            style={{
              marginTop: "8px",
              fontFamily: "'JetBrains Mono', monospace",
              fontSize: "12px",
              resize: "vertical",
            }}
          />
        )}
      </div>

      <button className="btn-primary" onClick={compile} disabled={loading}>
        {loading ? "⚙ Compiling…" : "⚙ Compile"}
      </button>

      {job && (
        <div style={{ marginTop: "24px" }}>
          <div
            style={{
              display: "flex",
              alignItems: "center",
              gap: "12px",
              marginBottom: "12px",
            }}
          >
            <JobStatusBadge status={job.status} />
            {!!outputs?.verification_state && (
              <span
                style={{
                  fontSize: "11px",
                  color:
                    VERIFY_COLORS[outputs.verification_state as string] ||
                    "var(--text-muted)",
                  fontWeight: 600,
                }}
              >
                {String(outputs.verification_state).toUpperCase()}
              </span>
            )}
            {!!outputs?.tool_version && (
              <span style={{ fontSize: "11px", color: "var(--text-muted)" }}>
                {String(outputs.tool_version)}
              </span>
            )}
          </div>

          {!!outputs?.success && (
            <div
              style={{
                display: "grid",
                gridTemplateColumns: "repeat(3, 1fr)",
                gap: "10px",
                marginBottom: "16px",
              }}
            >
              {[
                {
                  label: "Errors",
                  value: String(outputs.error_count ?? 0),
                  ok: (outputs.error_count as number) === 0,
                },
                {
                  label: "Warnings",
                  value: String(outputs.warning_count ?? 0),
                  ok: true,
                },
                {
                  label: "Return code",
                  value: String(outputs.return_code ?? 0),
                  ok: (outputs.return_code as number) === 0,
                },
              ].map((m, i) => (
                <div key={i} className="metric-card">
                  <div
                    className="metric-value"
                    style={{
                      color: m.ok ? "var(--accent-green)" : "var(--accent-red)",
                    }}
                  >
                    {m.value}
                  </div>
                  <div className="metric-label">{m.label}</div>
                </div>
              ))}
            </div>
          )}

          {!!outputs?.source_code && (
            <div style={{ marginBottom: "16px" }}>
              <div
                style={{
                  fontSize: "11px",
                  color: "var(--text-muted)",
                  marginBottom: "8px",
                  textTransform: "uppercase",
                  letterSpacing: "0.05em",
                }}
              >
                {outputs.source_generated
                  ? "Generated Source Code"
                  : "Compiled Source Code"}
              </div>
              <pre
                className="code-block"
                style={{ maxHeight: "300px", overflowY: "auto" }}
              >
                {String(outputs.source_code)}
              </pre>
            </div>
          )}

          {job.logs && (
            <div>
              <div
                style={{
                  fontSize: "11px",
                  color: "var(--text-muted)",
                  marginBottom: "8px",
                  textTransform: "uppercase",
                  letterSpacing: "0.05em",
                }}
              >
                Build Output
              </div>
              <pre
                className="code-block"
                style={{
                  maxHeight: "200px",
                  overflowY: "auto",
                  fontSize: "11px",
                }}
              >
                {job.logs}
              </pre>
            </div>
          )}

          {(outputs?.limitations as string[])?.length > 0 && (
            <div
              style={{
                marginTop: "12px",
                background: "var(--bg-secondary)",
                borderRadius: "6px",
                padding: "12px",
              }}
            >
              {(outputs?.limitations as string[]).map((l, i) => (
                <div
                  key={i}
                  style={{ fontSize: "12px", color: "var(--text-muted)" }}
                >
                  ⚠ {l}
                </div>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  );
}

function ElectronicsTab({ projectId }: { projectId: string }) {
  const [circuitType, setCircuitType] = useState("voltage_divider");
  const [supplyVoltage, setSupplyVoltage] = useState("5");
  const [r1, setR1] = useState("10");
  const [r2, setR2] = useState("10");
  const [job, setJob] = useState<EngineeringJob | null>(null);
  const [loading, setLoading] = useState(false);

  const run = async () => {
    setLoading(true);
    try {
      const spec = {
        circuit_type: circuitType,
        supply_voltage: Number(supplyVoltage),
        components: [
          {
            type: "resistor",
            value: Number(r1),
            unit: "kΩ",
            topology: "series",
            label: "R1",
          },
          { type: "resistor", value: Number(r2), unit: "kΩ", label: "R2" },
        ],
      };
      const j = await analyzeCircuit(projectId, spec);
      setJob(j);
      let attempts = 0;
      const poll = setInterval(async () => {
        attempts++;
        const updated = await getJob(j.id);
        setJob(updated);
        if (
          (updated.status !== "running" && updated.status !== "queued") ||
          attempts > 30
        ) {
          clearInterval(poll);
          setLoading(false);
        }
      }, 1000);
    } catch (e) {
      console.error(e);
      setLoading(false);
    }
  };

  const outputs = job?.outputs_json as Record<string, unknown> | undefined;

  return (
    <div style={{ padding: "20px", overflowY: "auto", height: "100%" }}>
      <h3 style={{ fontSize: "16px", fontWeight: 700, marginBottom: "4px" }}>
        Electronics Analysis
      </h3>
      <p
        style={{
          color: "var(--text-muted)",
          fontSize: "12px",
          marginBottom: "20px",
        }}
      >
        Analytical calculations — Ohm&apos;s law, Kirchhoff&apos;s laws, RC
        filters, power budgets
      </p>

      <div
        style={{
          display: "grid",
          gridTemplateColumns: "1fr 1fr",
          gap: "16px",
          marginBottom: "16px",
        }}
      >
        <div>
          <label
            style={{
              fontSize: "12px",
              color: "var(--text-secondary)",
              display: "block",
              marginBottom: "6px",
            }}
          >
            Circuit Type
          </label>
          <select
            className="eng-input"
            value={circuitType}
            onChange={(e) => setCircuitType(e.target.value)}
          >
            <option value="voltage_divider">Voltage Divider</option>
            <option value="resistor_network">Resistor Network</option>
          </select>
        </div>
        <div>
          <label
            style={{
              fontSize: "12px",
              color: "var(--text-secondary)",
              display: "block",
              marginBottom: "6px",
            }}
          >
            Supply Voltage (V)
          </label>
          <input
            className="eng-input mono"
            value={supplyVoltage}
            onChange={(e) => setSupplyVoltage(e.target.value)}
            placeholder="5"
          />
        </div>
      </div>

      <div
        style={{
          display: "grid",
          gridTemplateColumns: "1fr 1fr",
          gap: "16px",
          marginBottom: "20px",
        }}
      >
        <div>
          <label
            style={{
              fontSize: "12px",
              color: "var(--text-secondary)",
              display: "block",
              marginBottom: "6px",
            }}
          >
            R1 (kΩ)
          </label>
          <input
            className="eng-input mono"
            value={r1}
            onChange={(e) => setR1(e.target.value)}
            placeholder="10"
          />
        </div>
        <div>
          <label
            style={{
              fontSize: "12px",
              color: "var(--text-secondary)",
              display: "block",
              marginBottom: "6px",
            }}
          >
            R2 (kΩ)
          </label>
          <input
            className="eng-input mono"
            value={r2}
            onChange={(e) => setR2(e.target.value)}
            placeholder="10"
          />
        </div>
      </div>

      <button className="btn-primary" onClick={run} disabled={loading}>
        {loading ? "⏳ Calculating…" : "⚡ Calculate"}
      </button>

      {job && !!outputs?.success && (
        <div style={{ marginTop: "24px" }}>
          <div
            style={{
              display: "flex",
              alignItems: "center",
              gap: "12px",
              marginBottom: "16px",
            }}
          >
            <JobStatusBadge status={job.status} />
            <span
              style={{
                fontSize: "11px",
                color: "var(--accent-cyan)",
                fontWeight: 600,
              }}
            >
              CALCULATED
            </span>
          </div>
          <div
            style={{
              background: "var(--bg-secondary)",
              borderRadius: "8px",
              padding: "16px",
            }}
          >
            {Object.entries(outputs)
              .filter(
                ([k]) =>
                  ![
                    "success",
                    "tool",
                    "tool_version",
                    "circuit_type",
                    "verification_state",
                    "limitations",
                    "assumptions",
                    "formula",
                    "components",
                    "validation_checks",
                    "items",
                  ].includes(k),
              )
              .map(([k, v]) => (
                <div
                  key={k}
                  style={{
                    display: "flex",
                    justifyContent: "space-between",
                    padding: "6px 0",
                    borderBottom: "1px solid var(--border)",
                  }}
                >
                  <span
                    style={{ fontSize: "13px", color: "var(--text-secondary)" }}
                  >
                    {k.replace(/_/g, " ")}
                  </span>
                  <span
                    className="mono"
                    style={{
                      fontSize: "13px",
                      color: "var(--text-primary)",
                      fontWeight: 600,
                    }}
                  >
                    {String(v)}
                  </span>
                </div>
              ))}
          </div>
          {!!outputs.formula && (
            <div
              style={{
                fontSize: "13px",
                color: "var(--text-secondary)",
                marginTop: "12px",
              }}
            >
              Formula: <code>{String(outputs.formula)}</code>
            </div>
          )}
        </div>
      )}
    </div>
  );
}

function CADTab({ projectId }: { projectId: string }) {
  const [geoType, setGeoType] = useState("box");
  const [units, setUnits] = useState("mm");
  const [params, setParams] = useState({
    width: 100,
    height: 50,
    depth: 30,
    wall_thickness: 2,
  });
  const [job, setJob] = useState<EngineeringJob | null>(null);
  const [loading, setLoading] = useState(false);

  const generate = async () => {
    setLoading(true);
    try {
      const j = await generateCAD(projectId, {
        geometry_type: geoType,
        units,
        parameters: params,
        export_formats: [],
      });
      setJob(j);
      let attempts = 0;
      const poll = setInterval(async () => {
        attempts++;
        const updated = await getJob(j.id);
        setJob(updated);
        if (
          (updated.status !== "running" && updated.status !== "queued") ||
          attempts > 30
        ) {
          clearInterval(poll);
          setLoading(false);
        }
      }, 1500);
    } catch (e) {
      console.error(e);
      setLoading(false);
    }
  };

  const outputs = job?.outputs_json as Record<string, unknown> | undefined;

  return (
    <div style={{ padding: "20px", overflowY: "auto", height: "100%" }}>
      <h3 style={{ fontSize: "16px", fontWeight: 700, marginBottom: "4px" }}>
        CAD Generation
      </h3>
      <p
        style={{
          color: "var(--text-muted)",
          fontSize: "12px",
          marginBottom: "20px",
        }}
      >
        Analytical estimates only. Open Core for enclosure exports — no file
        downloads here
      </p>

      <div
        style={{
          display: "grid",
          gridTemplateColumns: "1fr 1fr",
          gap: "16px",
          marginBottom: "16px",
        }}
      >
        <div>
          <label
            style={{
              fontSize: "12px",
              color: "var(--text-secondary)",
              display: "block",
              marginBottom: "6px",
            }}
          >
            Geometry Type
          </label>
          <select
            className="eng-input"
            value={geoType}
            onChange={(e) => setGeoType(e.target.value)}
          >
            {["box", "cylinder"].map((g) => (
              <option key={g} value={g}>
                {g}
              </option>
            ))}
          </select>
        </div>
        <div>
          <label
            style={{
              fontSize: "12px",
              color: "var(--text-secondary)",
              display: "block",
              marginBottom: "6px",
            }}
          >
            Units
          </label>
          <select
            className="eng-input"
            value={units}
            onChange={(e) => setUnits(e.target.value)}
          >
            {["mm", "cm", "m", "in"].map((u) => (
              <option key={u} value={u}>
                {u}
              </option>
            ))}
          </select>
        </div>
      </div>

      <div
        style={{
          display: "grid",
          gridTemplateColumns: "repeat(4, 1fr)",
          gap: "12px",
          marginBottom: "20px",
        }}
      >
        {Object.entries(params).map(([k, v]) => (
          <div key={k}>
            <label
              style={{
                fontSize: "11px",
                color: "var(--text-muted)",
                display: "block",
                marginBottom: "4px",
              }}
            >
              {k} ({units})
            </label>
            <input
              className="eng-input mono"
              type="number"
              value={v}
              min="0.1"
              step="0.1"
              onChange={(e) =>
                setParams((prev) => ({ ...prev, [k]: Number(e.target.value) }))
              }
            />
          </div>
        ))}
      </div>

      <button className="btn-primary" onClick={generate} disabled={loading}>
        {loading ? "⏳ Generating…" : " Generate Part"}
      </button>

      {job && (
        <div style={{ marginTop: "24px" }}>
          <div
            style={{
              display: "flex",
              alignItems: "center",
              gap: "12px",
              marginBottom: "16px",
            }}
          >
            <JobStatusBadge status={job.status} />
            {!!outputs?.verification_state && (
              <span
                style={{
                  fontSize: "11px",
                  color:
                    VERIFY_COLORS[outputs.verification_state as string] ||
                    "var(--text-muted)",
                  fontWeight: 600,
                }}
              >
                {String(outputs.verification_state).toUpperCase()}
              </span>
            )}
            {!!outputs?.tool && (
              <span style={{ fontSize: "11px", color: "var(--text-muted)" }}>
                via {String(outputs.tool)}
              </span>
            )}
          </div>

          {!!outputs && (
            <div>
              {!!outputs.analytical_properties && (
                <div
                  style={{
                    display: "grid",
                    gridTemplateColumns: "repeat(3,1fr)",
                    gap: "10px",
                    marginBottom: "16px",
                  }}
                >
                  {Object.entries(
                    outputs.analytical_properties as Record<string, unknown>,
                  )
                    .filter(([, v]) => typeof v === "number")
                    .map(([k, v]) => (
                      <div key={k} className="metric-card">
                        <div className="metric-value">
                          {Number(v).toLocaleString()}
                        </div>
                        <div className="metric-label">
                          {k.replace(/_/g, " ")}
                        </div>
                      </div>
                    ))}
                </div>
              )}

              {(
                outputs.validation_checks as Array<{
                  check: string;
                  passed: boolean;
                }>
              )?.length > 0 && (
                <div
                  style={{
                    background: "var(--bg-secondary)",
                    borderRadius: "6px",
                    padding: "12px",
                    marginBottom: "12px",
                  }}
                >
                  <div
                    style={{
                      fontSize: "11px",
                      color: "var(--text-muted)",
                      marginBottom: "8px",
                      textTransform: "uppercase",
                      letterSpacing: "0.05em",
                    }}
                  >
                    Validation Checks
                  </div>
                  {(
                    outputs.validation_checks as Array<{
                      check: string;
                      passed: boolean;
                    }>
                  ).map((c, i) => (
                    <div
                      key={i}
                      style={{
                        display: "flex",
                        alignItems: "center",
                        gap: "8px",
                        padding: "4px 0",
                      }}
                    >
                      <span
                        style={{
                          color: c.passed
                            ? "var(--accent-green)"
                            : "var(--accent-red)",
                        }}
                      >
                        {c.passed ? "✓" : "✗"}
                      </span>
                      <span style={{ fontSize: "12px" }}>{c.check}</span>
                    </div>
                  ))}
                </div>
              )}

              {(outputs.limitations as string[])?.length > 0 && (
                <div
                  style={{
                    background: "rgba(245,158,11,0.06)",
                    border: "1px solid rgba(245,158,11,0.2)",
                    borderRadius: "6px",
                    padding: "12px",
                  }}
                >
                  {(outputs.limitations as string[]).map((l, i) => (
                    <div
                      key={i}
                      style={{
                        fontSize: "12px",
                        color: "var(--accent-orange)",
                      }}
                    >
                      ⚠ {l}
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}
        </div>
      )}
    </div>
  );
}

function AgentsTab({ projectId }: { projectId: string }) {
  const [objective, setObjective] = useState("");
  const [tasks, setTasks] = useState<AgentTask[]>([]);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    listAgentTasks(projectId).then(setTasks).catch(console.error);
  }, [projectId]);

  const plan = async () => {
    setLoading(true);
    try {
      await createEngineeringPlan(projectId, objective);
      // Poll for tasks
      let attempts = 0;
      const poll = setInterval(async () => {
        attempts++;
        const updated = await listAgentTasks(projectId);
        setTasks(updated);
        if (attempts > 10) {
          clearInterval(poll);
          setLoading(false);
        }
      }, 1500);
    } catch (e) {
      console.error(e);
      setLoading(false);
    }
  };

  const AGENT_COLORS: Record<string, string> = {
    coordinator: "var(--accent-blue)",
    requirements: "var(--accent-cyan)",
    mechanical: "var(--accent-orange)",
    electronics: "var(--accent-yellow)",
    firmware: "var(--accent-green)",
    robotics: "var(--accent-purple)",
    control: "var(--accent-cyan)",
    verification: "var(--accent-red)",
    documentation: "var(--text-secondary)",
  };

  return (
    <div style={{ padding: "20px", overflowY: "auto", height: "100%" }}>
      <h3 style={{ fontSize: "16px", fontWeight: 700, marginBottom: "4px" }}>
        AI Engineering Team
      </h3>
      <p
        style={{
          color: "var(--text-muted)",
          fontSize: "12px",
          marginBottom: "20px",
        }}
      >
        Describe an engineering objective — the coordinator selects specialists
        and plans tasks
      </p>

      <div style={{ display: "flex", gap: "10px", marginBottom: "24px" }}>
        <input
          className="eng-input"
          value={objective}
          onChange={(e) => setObjective(e.target.value)}
          placeholder="e.g. Design a motor controller with PID speed regulation"
          onKeyDown={(e) => e.key === "Enter" && plan()}
          style={{ flex: 1 }}
        />
        <button
          className="btn-primary"
          onClick={plan}
          disabled={loading || !objective.trim()}
        >
          {loading ? "Planning…" : "Plan →"}
        </button>
      </div>

      {tasks.length > 0 && (
        <div>
          <div
            style={{
              fontSize: "11px",
              color: "var(--text-muted)",
              marginBottom: "12px",
              textTransform: "uppercase",
              letterSpacing: "0.1em",
            }}
          >
            Engineering Tasks ({tasks.length})
          </div>
          <div style={{ display: "flex", flexDirection: "column", gap: "8px" }}>
            {tasks.map((task) => (
              <div
                key={task.id}
                className="eng-card"
                style={{ padding: "14px" }}
              >
                <div
                  style={{
                    display: "flex",
                    alignItems: "center",
                    gap: "10px",
                    marginBottom: "6px",
                  }}
                >
                  <span
                    style={{
                      fontSize: "10px",
                      fontWeight: 700,
                      padding: "2px 8px",
                      borderRadius: "20px",
                      background: "rgba(255,255,255,0.06)",
                      color:
                        AGENT_COLORS[task.agent_type] ||
                        "var(--text-secondary)",
                      textTransform: "uppercase",
                    }}
                  >
                    {task.agent_type}
                  </span>
                  <JobStatusBadge status={task.status} />
                </div>
                <div style={{ fontSize: "13px", marginBottom: "4px" }}>
                  {task.task_description}
                </div>
                {task.reasoning && (
                  <div style={{ fontSize: "12px", color: "var(--text-muted)" }}>
                    {task.reasoning.slice(0, 150)}
                  </div>
                )}

                {task.children && task.children.length > 0 && (
                  <div
                    style={{
                      marginTop: "12px",
                      paddingLeft: "16px",
                      borderLeft: "2px solid var(--border)",
                    }}
                  >
                    {task.children.map((child) => (
                      <div
                        key={child.id}
                        style={{
                          padding: "8px 0",
                          borderBottom: "1px solid var(--border)",
                        }}
                      >
                        <div
                          style={{
                            display: "flex",
                            alignItems: "center",
                            gap: "8px",
                            marginBottom: "2px",
                          }}
                        >
                          <span
                            style={{
                              fontSize: "10px",
                              color:
                                AGENT_COLORS[child.agent_type] ||
                                "var(--text-muted)",
                              textTransform: "uppercase",
                              fontWeight: 600,
                            }}
                          >
                            {child.agent_type}
                          </span>
                          <JobStatusBadge status={child.status} />
                        </div>
                        <div
                          style={{
                            fontSize: "12px",
                            color: "var(--text-secondary)",
                          }}
                        >
                          {child.task_description}
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}

function RequirementsTab({ projectId }: { projectId: string }) {
  const [reqs, setReqs] = useState<Requirement[]>([]);
  const [newText, setNewText] = useState("");
  const [reqType, setReqType] = useState("functional");

  useEffect(() => {
    listRequirements(projectId).then(setReqs).catch(console.error);
  }, [projectId]);

  const add = async () => {
    if (!newText.trim()) return;
    const r = await addRequirement(projectId, {
      req_type: reqType,
      text: newText,
      priority: "medium",
    });
    setReqs((prev) => [...prev, r]);
    setNewText("");
  };

  const TYPE_COLORS: Record<string, string> = {
    functional: "var(--accent-blue)",
    constraint: "var(--accent-orange)",
    assumption: "var(--text-muted)",
  };

  return (
    <div style={{ padding: "20px", overflowY: "auto", height: "100%" }}>
      <h3 style={{ fontSize: "16px", fontWeight: 700, marginBottom: "16px" }}>
        Requirements
      </h3>
      <div style={{ display: "flex", gap: "8px", marginBottom: "20px" }}>
        <select
          className="eng-input"
          value={reqType}
          onChange={(e) => setReqType(e.target.value)}
          style={{ width: "auto", minWidth: "140px" }}
        >
          <option value="functional">Functional</option>
          <option value="constraint">Constraint</option>
          <option value="assumption">Assumption</option>
        </select>
        <input
          className="eng-input"
          value={newText}
          onChange={(e) => setNewText(e.target.value)}
          placeholder="Add requirement…"
          onKeyDown={(e) => e.key === "Enter" && add()}
          style={{ flex: 1 }}
        />
        <button
          className="btn-primary"
          onClick={add}
          disabled={!newText.trim()}
        >
          Add
        </button>
      </div>
      <div style={{ display: "flex", flexDirection: "column", gap: "8px" }}>
        {reqs.map((r) => (
          <div
            key={r.id}
            className="eng-card"
            style={{
              padding: "12px 16px",
              display: "flex",
              alignItems: "flex-start",
              gap: "12px",
            }}
          >
            <span
              style={{
                fontSize: "10px",
                fontWeight: 700,
                padding: "2px 8px",
                borderRadius: "20px",
                background: "rgba(255,255,255,0.06)",
                color: TYPE_COLORS[r.req_type] || "var(--text-muted)",
                textTransform: "uppercase",
                whiteSpace: "nowrap",
                marginTop: "2px",
              }}
            >
              {r.req_type}
            </span>
            <span style={{ fontSize: "13px" }}>{r.text}</span>
          </div>
        ))}
        {reqs.length === 0 && (
          <div
            style={{
              color: "var(--text-muted)",
              fontSize: "13px",
              padding: "20px 0",
            }}
          >
            No requirements yet. Add functional requirements, constraints, and
            assumptions.
          </div>
        )}
      </div>
    </div>
  );
}

export default function Legacy({ activeTab }: { activeTab: WorkspaceTab }) {
  const params = useParams();
  const router = useRouter();
  const { user } = useAuth();
  const projectId = params.projectId as string;

  const [project, setProject] = useState<Project | null>(null);
  const [artifacts, setArtifacts] = useState<Artifact[]>([]);
  const [jobs, setJobs] = useState<EngineeringJob[]>([]);

  const refresh = useCallback(() => {
    getProject(projectId)
      .then(setProject)
      .catch(() => router.push("/dashboard"));
    listArtifacts(projectId).then(setArtifacts);
    listJobs(projectId).then(setJobs);
  }, [projectId, router]);

  useEffect(() => {
    if (user) refresh();
  }, [user, refresh]);

  return (
    <>
      {activeTab === "core" && <Core project={projectId} />}
      {activeTab === "overview" && project && (
        <div style={{ padding: "24px", overflowY: "auto", height: "100%" }}>
          <div
            style={{
              display: "grid",
              gridTemplateColumns: "repeat(3,1fr)",
              gap: "16px",
              marginBottom: "24px",
            }}
          >
            {[
              { label: "Total Jobs", value: jobs.length },
              {
                label: "Completed",
                value: jobs.filter((j) => j.status === "completed").length,
              },
              { label: "Artifacts", value: artifacts.length },
            ].map((m, i) => (
              <div key={i} className="metric-card">
                <div className="metric-value">{m.value}</div>
                <div className="metric-label">{m.label}</div>
              </div>
            ))}
          </div>
          {project.description && (
            <div className="eng-card" style={{ marginBottom: "20px" }}>
              <div
                style={{
                  fontSize: "12px",
                  color: "var(--text-muted)",
                  marginBottom: "6px",
                }}
              >
                Project Description
              </div>
              <div style={{ fontSize: "14px" }}>{project.description}</div>
            </div>
          )}
          {jobs.length > 0 && (
            <div>
              <div
                style={{
                  fontSize: "12px",
                  color: "var(--text-muted)",
                  marginBottom: "12px",
                  textTransform: "uppercase",
                  letterSpacing: "0.1em",
                }}
              >
                Recent Jobs
              </div>
              {jobs.slice(0, 6).map((j) => (
                <div
                  key={j.id}
                  className="eng-card"
                  style={{
                    padding: "12px",
                    marginBottom: "8px",
                    display: "flex",
                    alignItems: "center",
                    gap: "12px",
                  }}
                >
                  <div style={{ flex: 1 }}>
                    <div style={{ fontSize: "13px", fontWeight: 600 }}>
                      {j.operation.replace(/_/g, " ")}
                    </div>
                    <div
                      style={{ fontSize: "11px", color: "var(--text-muted)" }}
                    >
                      {j.domain} · {new Date(j.created_at).toLocaleString()}
                    </div>
                  </div>
                  <JobStatusBadge status={j.status} />
                </div>
              ))}
            </div>
          )}
        </div>
      )}
      {activeTab === "control" && <ControlAnalysisTab projectId={projectId} />}
      {activeTab === "firmware" && <FirmwareTab projectId={projectId} />}
      {activeTab === "electronics" && <ElectronicsTab projectId={projectId} />}
      {activeTab === "cad" && <CADTab projectId={projectId} />}
      {activeTab === "agents" && <AgentsTab projectId={projectId} />}
      {activeTab === "requirements" && (
        <RequirementsTab projectId={projectId} />
      )}
      {activeTab === "artifacts" && (
        <div style={{ padding: "20px", overflowY: "auto", height: "100%" }}>
          <h3
            style={{ fontSize: "16px", fontWeight: 700, marginBottom: "16px" }}
          >
            Engineering Artifacts
          </h3>
          {artifacts.length === 0 ? (
            <div style={{ color: "var(--text-muted)", fontSize: "13px" }}>
              No artifacts yet. Run engineering operations to generate
              artifacts.
            </div>
          ) : (
            <div
              style={{ display: "flex", flexDirection: "column", gap: "8px" }}
            >
              {artifacts.map((a) => (
                <div
                  key={a.id}
                  className="eng-card"
                  style={{
                    padding: "14px",
                    display: "flex",
                    alignItems: "center",
                    gap: "14px",
                  }}
                >
                  <div style={{ flex: 1 }}>
                    <div style={{ fontWeight: 600, fontSize: "14px" }}>
                      {a.name}
                    </div>
                    <div
                      style={{ fontSize: "11px", color: "var(--text-muted)" }}
                    >
                      {a.domain} · v{a.version} ·{" "}
                      {new Date(a.created_at).toLocaleString()}
                    </div>
                  </div>
                  <span
                    style={{
                      fontSize: "11px",
                      fontWeight: 600,
                      color:
                        VERIFY_COLORS[a.verification_state] ||
                        "var(--text-muted)",
                      textTransform: "uppercase",
                    }}
                  >
                    {a.verification_state.replace(/_/g, " ")}
                  </span>
                </div>
              ))}
            </div>
          )}
        </div>
      )}
    </>
  );
}
