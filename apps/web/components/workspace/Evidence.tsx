import { useEffect, useState } from "react";
import { client, type Case, type Run } from "@/lib/core";
import { download, round, type Snapshot, type Assembly } from "@/lib/assembly";
import { Circuit, Mesh } from "./ExperimentView";
import { LinearResults, type NetworkResult } from "./LinearResults";
import { Drawing } from "./Drawing";

export function Checks({ snapshot }: { snapshot?: Snapshot | null }) {
  if (!snapshot) return <p>Save the draft to bind checks to this revision.</p>;
  return (
    <>
      {Object.entries(snapshot.checks).map(([k, c]) => (
        <div className="check" key={k}>
          <strong>
            {k} · {c.verdict || c.state}
          </strong>
          {c.numerical && (
            <p>
              Numerical check {c.numerical} · Requirement{" "}
              {c.verdict === "pass"
                ? "satisfied"
                : c.verdict === "fail"
                  ? "failed"
                  : "undetermined"}
            </p>
          )}
          {c.selected != null && <p>Selected {c.selected} kΩ</p>}
          {c.clearance_mm && (
            <p>
              Cavity {c.cavity_mm?.map(round).join(" × ")} mm · Side clearances{" "}
              {c.clearance_mm.slice(0, 2).map(round).join(" / ")} mm · Above{" "}
              {round(c.clearance_mm[2])} mm
            </p>
          )}
          {c.logs && <p>{c.logs}</p>}
        </div>
      ))}
    </>
  );
}

export function Evidence({
  snapshot,
  project,
  view,
  a,
}: {
  snapshot?: Snapshot | null;
  project: string;
  view: string;
  a: Assembly;
}) {
  const [mesh, setMesh] = useState<ArrayBuffer>(),
    [cases, setCases] = useState<Case[]>([]),
    [error, warn] = useState("");
  const [plane, show] = useState("Top"),
    [run, setRun] = useState<Run>();
  const cad = snapshot?.checks.enclosure,
    circuit = snapshot?.checks.circuit;
  useEffect(() => {
    let valid = true;
    const api = client(project);
    if (view === "Mechanical" && cad?.job && cad.state === "completed")
      api
        .file(cad.job, "stl")
        .then((b) => b.arrayBuffer())
        .then((d) => {
          if (valid) setMesh(d);
        })
        .catch((e) => warn(e.message));
    if (
      view === "Simulation" &&
      circuit?.job &&
      circuit.state === "completed"
    ) {
      const url = "/runs/" + circuit.job;
      api
        .get<Run>(url)
        .then((d) => {
          if (valid) setRun(d);
        })
        .catch((e) => warn(e.message));
      api
        .get<{ cases: Case[] }>(url + "/evidence")
        .then((d) => {
          if (valid) setCases(d.cases);
        })
        .catch((e) => warn(e.message));
    }
    return () => {
      valid = false;
    };
  }, [cad?.job, cad?.state, circuit?.job, circuit?.state, project, view]);
  return (
    <div className="stack report">
      {error && <p role="alert">{error}</p>}
      {view === "Mechanical" &&
        (a.enclosure ? (
          <>
            <div className="row wraprow">
              {["Top", "Front", "Side", "Orbit"].map((v) => (
                <button
                  key={v}
                  aria-pressed={plane === v}
                  onClick={() => show(v)}
                >
                  {v}
                </button>
              ))}
            </div>
            {plane === "Orbit" ? (
              mesh ? (
                <Mesh data={mesh} />
              ) : (
                <p>
                  {cad?.state === "completed"
                    ? "Loading saved geometry…"
                    : "Run the enclosure check to orbit its STL."}
                </p>
              )
            ) : (
              <Drawing view={plane} e={a.enclosure} b={a.board} />
            )}
            <p>
              Board centred on cavity floor · Fixed orientation · Dimensions in
              mm
            </p>
          </>
        ) : (
          <p>Add an enclosure in Inspector.</p>
        ))}
      {view === "Simulation" && (
        <>
          {run && "nodes_V" in run ? (
            <LinearResults data={run as Run & NetworkResult} />
          ) : cases.length && snapshot ? (
            <>
              <Circuit
                chartOnly
                d={snapshot.designs.circuit}
                items={[...cases].sort(
                  (a, b) =>
                    Number(b.kOhm === (run?.selected ?? run?.closest)) -
                    Number(a.kOhm === (run?.selected ?? run?.closest)),
                )}
              />
              <p>
                {run?.selected
                  ? "Selected " + run.selected + " kΩ"
                  : run?.verdict === "fail"
                    ? "No feasible candidate"
                    : "Inconclusive"}{" "}
                · Dashed curves show alternatives.
              </p>
              <table>
                <thead>
                  <tr>
                    <th>kΩ</th>
                    <th>Minimum V</th>
                    <th>Maximum V</th>
                    <th>Outcome</th>
                  </tr>
                </thead>
                <tbody>
                  {cases
                    .filter((x) => !x.case)
                    .map((x) => {
                      const group = cases.filter((y) => y.kOhm === x.kOhm),
                        v = group.map((y) => y.V);
                      return (
                        <tr key={x.kOhm}>
                          <td>{x.kOhm}</td>
                          <td>{round(Math.min(...v))}</td>
                          <td>{round(Math.max(...v))}</td>
                          <td>
                            {Array.from(
                              new Set(group.map((y) => y.outcome)),
                            ).join(", ")}
                          </td>
                        </tr>
                      );
                    })}
                </tbody>
              </table>
              <details>
                <summary>Full precision · Measurement voltage</summary>
                {cases.map((c) => (
                  <p key={c.kOhm + "-" + c.case}>
                    {c.kOhm} kΩ · {c.corner.join(", ")} · {c.V} V
                  </p>
                ))}
              </details>
            </>
          ) : run?.metrics ? (
            Object.entries(run.metrics).map(([k, v]) => (
              <p key={k}>
                {k.replaceAll("_", " ")} · {round(v)}
              </p>
            ))
          ) : (
            <p>Run a supported circuit to see its evidence.</p>
          )}
        </>
      )}
      {view === "Evidence" && snapshot?.system && (
        <>
          <h3>System · {snapshot.system.state}</h3>
          <p>{snapshot.system.scope}</p>
          {snapshot.system.rows.map((r) => (
            <article className="check" key={r.name}>
              <strong>
                {r.name} · {r.state}
                {r.required ? "" : " · optional"}
              </strong>
              <p>
                {r.detail}{" "}
                {r.margin != null
                  ? "Margin " + round(r.margin) + " " + r.unit
                  : ""}
              </p>
              <small>{r.source}</small>
            </article>
          ))}
        </>
      )}
      <Checks snapshot={snapshot} />
      {snapshot &&
        Object.entries(snapshot.checks).map(
          ([name, c]) =>
            c.job && (
              <div className="row wraprow" key={name}>
                {c.files?.map((f) => (
                  <button
                    key={f.format}
                    onClick={() =>
                      client(project)
                        .file(c.job!, f.format)
                        .then((b) => download(b, name + "." + f.format))
                        .catch((e) => warn(e.message))
                    }
                  >
                    Download {f.format.toUpperCase()}
                  </button>
                ))}
              </div>
            ),
        )}
      <p>Physically tested · No. Ideal models and synthetic geometry only.</p>
      {snapshot && (
        <details>
          <summary>Accepted field sources</summary>
          {Object.entries(snapshot.origins).map(([k, v]) => (
            <p key={k}>
              {k.replaceAll("_", " ")} · {v}
            </p>
          ))}
        </details>
      )}
    </div>
  );
}
