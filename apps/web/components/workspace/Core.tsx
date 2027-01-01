"use client";
import { useEffect, useMemo, useState } from "react";
import {
  client,
  type Case,
  type Design,
  type Revision,
  type Run,
} from "@/lib/core";
import { Circuit, Mesh } from "./ExperimentView";
import { Diagram, labels, Measurements, Parts } from "./DevelopmentView";
import type { Card, Proposal } from "@/lib/core";
import "./core.css";

type Models = {
  gateway: string;
  development: Record<string, Card>;
  examples: string[];
  presets: Design[];
};
const units: Record<string, string> = {
  supply_V: "V",
  top_kohm: "kΩ",
  bottom_kohm: "kΩ",
  length_m: "m",
  angle_deg: "°",
  gravity_m_s2: "m/s²",
  mass_kg: "kg",
  spring_N_m: "N/m",
  damping_Ns_m: "N·s/m",
  displacement_m: "m",
  duration_s: "s",
  Vs: "V",
  V0: "V",
  R: "kΩ · comma separated",
  C: "µF",
  tolerance_R: "fraction",
  tolerance_C: "fraction",
  at_ms: "ms",
  duration_ms: "ms",
  lower_V: "V",
  upper_V: "V",
};

export default function Core({ project }: { project: string }) {
  const api = useMemo(() => client(project), [project]);
  const [models, setModels] = useState<Models>();
  const [history, save] = useState<Revision[]>([]);
  const [parent, base] = useState<Revision>();
  const [design, setDesign] = useState<Design>({});
  const [text, write] = useState("");
  const [run, show] = useState<Run>();
  const [mesh, preview] = useState<ArrayBuffer>();
  const [busy, wait] = useState(false);
  const [error, warn] = useState("");
  const [unresolved, flag] = useState(false);
  useEffect(() => {
    Promise.all([api.get<Models>("/models"), api.get<Revision[]>("/revisions")])
      .then(([m, h]) => {
        setModels(m);
        save(h);
        setDesign(m.presets[0]);
        write(m.examples[0]);
      })
      .catch((e) => warn(e.message));
  }, [api]);
  const [mode, setMode] = useState<"offline" | "gateway">("offline");
  const [draft, setDraft] = useState<Proposal>();
  const [approved, approve] = useState(false);
  const gateway = mode === "gateway";
  const card = models?.development[String(design.model_id)];
  const rc = design.model_id === "rc_charge.v1";
  const cases = run?.cases || [];
  const match = cases.filter((c) => c.kOhm === run?.closest);
  const previous = history.find((h) => h.id === parent?.parent);
  const compare = run ? previous : parent;
  function reset() {
    show(undefined);
    preview(undefined);
    warn("");
    approve(false);
    setDraft(undefined);
  }
  function load(d: Design, t: string, r?: Revision) {
    reset();
    flag(false);
    base(r);
    setDesign(d);
    write(t);
  }
  async function attempt(action: () => Promise<void>) {
    wait(true);
    warn("");
    try {
      await action();
    } catch (e) {
      warn(String(e));
    } finally {
      wait(false);
    }
  }
  async function inspect(id: string) {
    const path = "/runs/" + id;
    for (;;) {
      const r = await api.get<Run>(path);
      show(r);
      if (["queued", "running"].includes(r.status)) {
        await new Promise((resolve) => setTimeout(resolve, 900));
        continue;
      }
      if (r.status === "completed") {
        if (r.checks) preview(await (await api.file(id, "stl")).arrayBuffer());
        else if (!r.verification)
          show({
            ...r,
            ...(await api.get<{ cases: Case[] }>(path + "/evidence")),
          });
      }
      break;
    }
  }
  function change(key: string, value: string) {
    reset();
    setDesign({ ...design, [key]: value });
    if (gateway) flag(true);
  }
  function form() {
    const data = { ...design };
    for (const key of Object.keys(data)) {
      if (
        ["model_id", "formats", "unit", "resistance_unit", "geometry"].includes(
          key,
        )
      )
        continue;
      const values = String(data[key])
        .split(",")
        .map((s) => (s.trim() ? Number(s) : NaN));
      if (
        !values.every(Number.isFinite) ||
        (key !== "R" && values.length !== 1)
      )
        throw Error("Check " + key);
      data[key] = key === "R" ? values : values[0];
    }
    return data;
  }
  async function propose(reviewed = false) {
    reset();
    flag(true);
    const p = await api.post<Proposal>("/proposals", {
      mode,
      request: text,
      parent: parent?.id,
      reviewed: reviewed ? form() : undefined,
    });
    if (!p.design) {
      warn(p.reason || "Review required.");
      return;
    }
    load(
      p.design,
      text,
      parent?.design.model_id === p.design.model_id ? parent : undefined,
    );
    setDraft(p);
  }
  async function generate() {
    if (gateway && (!approved || !draft?.token))
      throw Error("Approve the current gateway draft first.");
    const data = form();
    const rev = await api.post<{ id: string }>("/revisions", {
      design: data,
      parent: parent?.id,
      request: text,
      mode,
      ...(gateway
        ? {
            issued: draft?.issued,
            token: draft?.token,
            spans: draft?.spans,
            approved,
          }
        : {}),
    });
    reset();
    if (gateway) flag(true);
    const result = await api.post<{ id: string }>(
      "/revisions/" + rev.id + "/runs",
      { key: crypto.randomUUID() },
    );
    const list = await api.get<Revision[]>("/revisions");
    save(list);
    base(list.find((r) => r.id === rev.id));
    flag(false);
    await inspect(result.id);
  }
  return (
    <section className="core">
      <small>
        {gateway ? "RAYNEOPS GATEWAY · " + models?.gateway : "OFFLINE PRESET"} ·
        DEVELOPMENT · HUMAN REVIEW PENDING
      </small>
      <h2>Classroom sensor lab</h2>
      <p>
        Independent enclosure and circuit checks. No PCB fit, wiring or
        integrated hardware validation.
      </p>
      <fieldset disabled={busy}>
        <div>
          <button
            aria-pressed={!gateway}
            onClick={() => {
              reset();
              setMode("offline");
              flag(true);
            }}
          >
            Offline form
          </button>
          <button
            aria-pressed={gateway}
            onClick={() => {
              reset();
              setMode("gateway");
              flag(true);
            }}
          >
            RayneOps Gateway
          </button>
        </div>
        {models?.presets.map((d, i) => (
          <button
            key={i}
            aria-pressed={design.model_id === d.model_id}
            onClick={() => load(d, models.examples[i])}
          >
            {labels[String(d.model_id)]}
          </button>
        ))}
        <textarea
          maxLength={2000}
          aria-label="Objective"
          rows={3}
          value={text}
          onChange={(e) => {
            reset();
            write(e.target.value);
            flag(true);
          }}
        />
        <button onClick={() => attempt(() => propose())}>
          {gateway ? "Extract draft" : "Extract example"}
        </button>
        {gateway && (
          <>
            <button onClick={() => attempt(() => propose(true))}>
              Check against form
            </button>
            <p>
              Only synthetic RC or open-top requests. Extraction sends the
              objective to your local gateway. Review every value before
              execution.
            </p>
            {draft?.token && (
              <>
                <div>Source · gateway proposal from your objective</div>
                {Object.entries(draft.conversions || {}).map(([k, v]) => (
                  <div key={k}>
                    {k} · {v}
                  </div>
                ))}
                <p>Catalogue defaults · {draft.defaults?.join(", ")}</p>
                <label>
                  <input
                    type="checkbox"
                    checked={approved}
                    onChange={(e) => approve(e.target.checked)}
                  />{" "}
                  I reviewed these quantities and assumptions
                </label>
              </>
            )}
          </>
        )}
        <button
          className="go"
          disabled={!models || !text || unresolved || (gateway && !approved)}
          onClick={() => attempt(generate)}
        >
          Generate and test
        </button>
        {!gateway && unresolved && (
          <button onClick={() => flag(false)}>Use reviewed form only</button>
        )}
        <span>
          {" "}
          {parent
            ? (run ? "Revision " : "Editing ") + parent.id.slice(0, 8)
            : "New revision"}
        </span>
      </fieldset>
      {error && <p role="alert">{error}</p>}
      <div className="lab">
        <fieldset disabled={busy}>
          <h3>
            Inputs ·{" "}
            {unresolved
              ? "Review all fields"
              : parent
                ? "Saved form + edits"
                : "Template + edits"}
          </h3>
          {Object.entries(design)
            .filter(
              ([k]) =>
                ![
                  "model_id",
                  "formats",
                  "unit",
                  "resistance_unit",
                  "geometry",
                ].includes(k),
            )
            .map(([k, v]) => (
              <label key={k}>
                {k} · {units[k] || "mm"}
                <input
                  id={k}
                  aria-invalid={unresolved}
                  value={String(v)}
                  onChange={(e) => change(k, e.target.value)}
                />
              </label>
            ))}
          {(rc || design.model_id === "divider.v1") && (
            <Parts d={design} change={change} />
          )}
          {card ? (
            <>
              <p>{card.limits}</p>
              <p>{card.equation}</p>
              <p>{card.check}</p>
              <a href={card.url}>{card.source}</a>
            </>
          ) : rc ? (
            <p>
              Independent tolerances. Ideal source, synthetic parts. Excludes
              leakage, load, temperature, supply variation and source impedance.{" "}
              <a href="https://openstax.org/books/university-physics-volume-2/pages/10-6-rc-circuits">
                OpenStax §10.6
              </a>
            </p>
          ) : (
            <p>Sharp corners, open top, no holes. STEP and binary STL in mm.</p>
          )}
        </fieldset>
        <article>
          <h3>
            {card
              ? labels[String(design.model_id)]
              : rc
                ? "Ideal RC · capacitor to return"
                : "Saved mesh"}
          </h3>
          {card ? (
            <Diagram key={run?.id} d={design} run={run} />
          ) : rc ? (
            <Circuit d={design} items={match} />
          ) : mesh ? (
            <Mesh data={mesh} />
          ) : (
            <p>
              {run?.checks
                ? busy
                  ? "Loading STL…"
                  : "Preview unavailable. Downloads remain available."
                : "Run to inspect the exported STL."}
            </p>
          )}
          {run?.checks &&
            Object.entries(run.checks).map(([key, value]) => (
              <div key={key}>
                {key.replaceAll("_", " ")} ·{" "}
                {typeof value === "number"
                  ? Number(value.toPrecision(7))
                  : String(value)}
              </div>
            ))}
          {compare && (
            <>
              <h3>Changes from {compare.id.slice(0, 8)}</h3>
              {Object.keys(design)
                .filter((k) => String(design[k]) !== String(compare.design[k]))
                .map((k) => (
                  <div key={k}>
                    {k} · {String(compare.design[k])} → {String(design[k])}
                  </div>
                ))}
            </>
          )}
        </article>
        <article aria-live="polite">
          <h3>Evidence</h3>
          {run ? (
            <>
              <div>Execution · {run.status}</div>
              <div>Checks · {run.numerical}</div>
              <div>Design · {run.verdict}</div>
              <div>{run.physical}</div>
              {busy && ["running", "queued"].includes(run.status) && (
                <button
                  onClick={() =>
                    api
                      .post("/runs/" + run.id + "/cancel", {})
                      .catch((e) => warn(e.message))
                  }
                >
                  Cancel
                </button>
              )}
              {run.selected ? (
                <h3>Selected {run.selected} kΩ</h3>
              ) : run.verdict === "fail" ? (
                <h3>No feasible candidate · closest {run.closest} kΩ</h3>
              ) : null}
              <p>{run.logs}</p>
              <p>{run.solver_version}</p>
              <Measurements run={run} />
              <p>Saved source · {parent?.mode || "offline"}</p>
              {cases.length > 0 && (
                <>
                  <p>
                    Q1 · {cases.length} simulations. Greatest worst-case margin
                    wins. Smaller resistance breaks ties.
                  </p>
                  <table>
                    <caption>Voltage at {design.at_ms} ms</caption>
                    <thead>
                      <tr>
                        {["kΩ", "Min", "Nom", "Max", "Q1"].map((x) => (
                          <th key={x}>{x}</th>
                        ))}
                      </tr>
                    </thead>
                    <tbody>
                      {cases
                        .filter((c) => !c.case)
                        .map((c) => {
                          const group = cases.filter((i) => i.kOhm === c.kOhm),
                            values = group.map((i) => i.V);
                          return (
                            <tr key={c.kOhm}>
                              <td>{c.kOhm}</td>
                              {[
                                Math.min(...values),
                                c.V,
                                Math.max(...values),
                              ].map((v, i) => (
                                <td key={i}>{v.toFixed(4)}</td>
                              ))}
                              <td>
                                {Array.from(
                                  new Set(
                                    group
                                      .map((i) => i.outcome)
                                      .filter((x) => x !== "pass"),
                                  ),
                                ).join("/") || "pass"}
                              </td>
                            </tr>
                          );
                        })}
                    </tbody>
                  </table>
                  <details>
                    <summary>All corners and reference errors</summary>
                    {cases.map((c, i) => (
                      <p key={i}>
                        {c.kOhm} kΩ [{String(c.corner)}] · {c.V.toFixed(7)} V ·
                        max error {c.error_V.toExponential(2)} V · {c.outcome}
                      </p>
                    ))}
                  </details>
                </>
              )}
              {run.files?.map((f) => (
                <div key={f.format}>
                  <button
                    onClick={() =>
                      attempt(async () => {
                        const link = document.createElement("a");
                        link.href = URL.createObjectURL(
                          await api.file(run.id, f.format),
                        );
                        link.download =
                          "sensor-" + run.id.slice(0, 8) + "." + f.format;
                        link.click();
                        setTimeout(() => URL.revokeObjectURL(link.href), 5000);
                      })
                    }
                  >
                    Download {f.format.toUpperCase()}
                  </button>{" "}
                  {f.size} bytes
                  <details>
                    <summary>SHA-256</summary>
                    {f.sha256}
                  </details>
                </div>
              ))}
            </>
          ) : (
            <p>Review the form before running. Each run saves a revision.</p>
          )}
        </article>
      </div>
      <h3>Revision history</h3>
      {history.map((r, i) => (
        <button
          disabled={busy}
          key={r.id}
          onClick={() =>
            attempt(async () => {
              load(r.design, r.request, r);
              if (r.runs.length) await inspect(r.runs[0]);
            })
          }
        >
          {history
            .slice(0, i)
            .some((h) => h.design.model_id === r.design.model_id)
            ? "Historical"
            : "Latest"}{" "}
          ·{" "}
          {!["rc_charge.v1", "enclosure.v1"].includes(String(r.design.model_id))
            ? labels[String(r.design.model_id)]
            : r.design.length
              ? r.design.length + " mm"
              : r.design.lower_V + "–" + r.design.upper_V + " V"}{" "}
          · {r.id.slice(0, 8)}
        </button>
      ))}
    </section>
  );
}
