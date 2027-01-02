import { useEffect, useState } from "react";
import { request } from "@/lib/api";
import type { Assembly, Library } from "@/lib/assembly";
import { Schematic } from "../workspace/Schematic";
import { Inspector } from "../workspace/Inspector";
import { BoardView } from "../workspace/BoardView";

export function EngineeringDraft({
  a,
  project,
  edit,
}: {
  a: Assembly;
  project: string;
  edit: (a: Assembly) => void;
}) {
  const base = "/projects/" + project + "/snapshots";
  const [lib, set] = useState<Library>(),
    [selected, select] = useState(a.parts[0]?.ref || ""),
    [error, warn] = useState(false);
  useEffect(() => {
    void request<Library>(base)
      .then(set)
      .catch(() => warn(true));
  }, [base]);
  if (!lib)
    return <p>{error ? "Reopen to load catalogue" : "Loading catalogue…"}</p>;
  const editor = { a, lib, selected, select, edit };
  return (
    <div style={{ overflow: "auto", maxHeight: "65vh" }}>
      <h4>Draft bill of materials</h4>
      {a.parts.map((p) => (
        <div key={p.ref}>
          <button type="button" onClick={() => select(p.ref)}>
            {p.ref}
          </button>{" "}
          {p.kind} · {p.values.join(", ")} {lib.catalogue[p.kind].unit} ·{" "}
          {a.pins
            .filter((c) => c.pin.startsWith(p.ref + "."))
            .map((c) => c.pin + " → " + c.net)
            .join(", ")}
        </div>
      ))}
      {!!a.parts.length && <Schematic {...editor} />}
      <details>
        <summary>Revise parts, wiring and dimensions</summary>
        <Inspector {...editor} />
      </details>
      {a.board && a.enclosure && (
        <details>
          <summary>
            Board and mechanical envelope · synthetic footprints
          </summary>
          <BoardView a={a} base={base} edit={edit} />
        </details>
      )}
      <p>
        Ideal parts only. Routing and physical fit require independent checks.
        Fabrication blocked.
      </p>
    </div>
  );
}
