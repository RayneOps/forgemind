import { EngineeringDraft } from "./EngineeringDraft";
import { useState } from "react";
import {
  type Impact,
  type Turn,
  post,
  draftDigest,
  route,
} from "@/lib/builder";
import type { Diff } from "@/lib/assembly";
const units: Record<string, string> = {
  low: "DC lower bound (V)",
  high: "DC upper bound (V)",
  ambient_C: "Ambient (°C)",
  limit_C: "Maximum (°C)",
  resistance_K_W: "Thermal resistance (K/W)",
  lower_V: "Minimum voltage (V)",
  upper_V: "Maximum voltage (V)",
  initial_V: "Initial voltage (V)",
  at_ms: "Measure at (ms)",
  duration_ms: "Duration (ms)",
};
function label(name: string) {
  const [area, field] = name.split(".");
  if (units[field]) return units[field];
  if (
    ["board", "enclosure"].includes(area) &&
    field &&
    ["length", "width", "height", "wall", "floor", "clearance"].includes(field)
  )
    return area + " " + field + " (mm)";
  if (/^parts\.R\w+\.values$/.test(name)) return field + " resistance (kΩ)";
  if (/^parts\.C\d+\.values$/.test(name)) return field + " capacitance (µF)";
  return name.replaceAll(".", " ").replaceAll("_", " ");
}
export function Changes({
  diff,
  choices,
  toggle,
}: {
  diff: Diff;
  choices?: string[];
  toggle?: (key: string) => void;
}) {
  return (
    <table>
      <thead>
        <tr>
          <th>Object</th>
          <th>Before</th>
          <th>Proposed</th>
        </tr>
      </thead>
      <tbody>
        {Object.entries(diff).map(([k, [a, b]]) => (
          <tr key={k}>
            <td>
              <label>
                {toggle && (
                  <input
                    type="checkbox"
                    checked={choices?.includes(k)}
                    onChange={() => toggle(k)}
                  />
                )}{" "}
                {label(k)}
              </label>
            </td>
            <td>
              {typeof a === "object" && a !== null
                ? JSON.stringify(a)
                : String(a ?? "—")}
            </td>
            <td>
              {typeof b === "object" && b !== null
                ? JSON.stringify(b)
                : String(b ?? "—")}
            </td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}
export function Review({
  turn,
  project,
  draft,
  refresh,
}: {
  turn: Turn;
  project: string;
  draft: string;
  refresh: () => Promise<void>;
}) {
  const original = turn.impact!;
  const [preview, set] = useState<Impact>(original),
    [choices, choose] = useState<string[]>(),
    [busy, wait] = useState(false),
    [error, warn] = useState("");
  const [revised, revise] = useState<typeof turn.candidate>(),
    [dirty, mark] = useState(false);
  const candidate = revised ?? preview.candidate ?? turn.candidate;
  const url = route(project) + "/" + turn.id;
  async function submit(action: string, fields?: string[]) {
    wait(true);
    warn("");
    try {
      const body = {
        choice: action === "cancel" ? "cancel" : "apply",
        draft: await draftDigest(draft),
        fields,
        revised,
        digest: preview.digest ?? turn.digest,
      };
      if (action === "preview") {
        if (!fields?.length && !revised) {
          choose([]);
          set({
            affected: [],
            reuse: [],
            stale: [],
            warnings: [],
            changes: {},
          });
        } else {
          const result = await post<Impact>(url + "/preview", body);
          if (revised && result.candidate) revise(result.candidate);
          set(result);
          choose(fields);
          mark(false);
        }
      } else {
        await post(url, body);
        await refresh();
      }
    } catch (e) {
      warn(String(e));
    } finally {
      wait(false);
    }
  }
  return (
    <section className="proposal">
      <h3>Review changes</h3>
      {candidate && (
        <fieldset disabled={busy || !!choices} style={{ minWidth: 0, border: 0, margin: 0, padding: 0 }}>
          <p>Proposed purpose · {turn.rationale}</p>
          {turn.assumptions?.map((s, i) => (
            <p key={i}>Proposed assumption · {s}</p>
          ))}
          <p>Checks · {turn.checks?.join(", ") || "Affected analyses"}</p>
          <EngineeringDraft
            a={candidate}
            project={project}
            edit={(a) => {
              revise(a);
              mark(true);
            }}
          />
          {dirty && (
            <button type="button" onClick={() => submit("preview")}>
              Recompute impact
            </button>
          )}
        </fieldset>
      )}
      {dirty && (
        <p role="status">
          Draft changed. Recompute to refresh the previous impact shown below.
        </p>
      )}
      <div className="diff">
        <Changes
          diff={revised ? preview.changes : original.changes}
          choices={choices}
          toggle={
            choices
              ? (k) => {
                  if (!busy)
                    void submit(
                      "preview",
                      choices.includes(k)
                        ? choices.filter((v) => v !== k)
                        : [...choices, k],
                    );
                }
              : undefined
          }
        />
      </div>
      {preview.warnings.map((w) => (
        <p key={w}>{w}</p>
      ))}
      <p>Recheck · {preview.affected.join(", ") || "No physics changes"}</p>
      {!!preview.reuse.length && (
        <p>Reuse · {preview.reuse.join(", ")} results</p>
      )}
      {!!preview.stale.length && <p>Replace · {preview.stale.join(", ")}</p>}
      {error && <p role="alert">{error}</p>}
      <div className="actions">
        <button
          className="primary"
          disabled={busy || dirty || choices?.length === 0}
          onClick={() => submit("apply", choices)}
        >
          {choices
            ? "Apply selected"
            : candidate
              ? "Apply all"
              : "Update all affected"}
        </button>
        {turn.partial && !revised && !choices && (
          <button
            disabled={busy}
            onClick={() => choose(Object.keys(original.changes))}
          >
            Review individually
          </button>
        )}
        <button disabled={busy} onClick={() => submit("cancel")}>
          Cancel
        </button>
      </div>
    </section>
  );
}
