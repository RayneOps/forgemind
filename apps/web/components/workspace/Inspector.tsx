import type { Assembly, Editor, Part, Diff } from "@/lib/assembly";
import { labels } from "@/lib/assembly";
export function Differences({ diff }: { diff: Diff }) {
  return (
    <table>
      <thead>
        <tr>
          <th>Field</th>
          <th>Before</th>
          <th>After</th>
        </tr>
      </thead>
      <tbody>
        {Object.entries(diff).map(([k, [a, b]]) => (
          <tr key={k}>
            <td>{k.replaceAll("_", " ")}</td>
            <td>{String(a ?? "—")}</td>
            <td>{String(b ?? "—")}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}
export function Inspector({ a, edit, lib, selected, select }: Editor) {
  const p = a.parts.find((x) => x.ref === selected);
  function update(changes: Partial<Part>) {
    edit({
      ...a,
      parts: a.parts.map((x) => (x === p ? { ...x, ...changes } : x)),
    });
  }
  function add(kind: string) {
    const prefix = (
      { source: "V", capacitor: "C", resistor: "R", ground: "G" } as Record<
        string,
        string
      >
    )[kind];
    let i = 1;
    while (a.parts.some((p) => p.ref === prefix + i)) i++;
    const part = {
      ref: prefix + i,
      kind,
      values: [kind === "ground" ? 0 : kind === "source" ? 5 : 10],
      tolerance: 0,
      x: 280,
      y: 200,
    };
    edit({ ...a, parts: [...a.parts, part] });
    select(part.ref);
  }
  function group(key: "target" | "board" | "enclosure", heading: string) {
    const fields = a[key];
    return (
      fields && (
        <fieldset>
          <legend>{heading}</legend>
          {Object.entries(fields).map(
            ([name, v]) =>
              typeof v === "number" && (
                <label key={name}>
                  {labels[name] || heading + " " + name + " (mm)"}
                  <input
                    type="number"
                    step="any"
                    value={v || ""}
                    placeholder="0"
                    onChange={(e) =>
                      edit({
                        ...a,
                        [key]: { ...fields, [name]: +e.target.value },
                      } as Assembly)
                    }
                  />
                </label>
              ),
          )}
        </fieldset>
      )
    );
  }
  return (
    <>
      <h3>Ideal parts</h3>
      <div className="row wraprow">
        {Object.keys(lib.catalogue).map((k) => (
          <button key={k} onClick={() => add(k)}>
            + {k}
          </button>
        ))}
      </div>
      {!!a.parts.length && (
        <label>
          Component
          <select value={selected} onChange={(e) => select(e.target.value)}>
            <option value="">Select a part</option>
            {a.parts.map((p) => (
              <option key={p.ref} value={p.ref}>
                {p.ref} · {p.kind}
              </option>
            ))}
          </select>
        </label>
      )}
      {p && (
        <fieldset key={p.ref}>
          <legend>
            {p.ref} · {p.kind}
          </legend>
          {p.kind !== "ground" && (
            <label>
              Values ({lib.catalogue[p.kind].unit})
              <input
                key={p.values.join()}
                defaultValue={p.values.join(", ")}
                onBlur={(e) =>
                  update({ values: e.target.value.split(",").map(Number) })
                }
                onKeyDown={(e) => {
                  if (e.key === "Enter") e.currentTarget.blur();
                }}
              />
            </label>
          )}
          {["capacitor", "resistor"].includes(p.kind) && (
            <label>
              Tolerance (%)
              <input
                type="number"
                step="any"
                value={p.tolerance * 100}
                onChange={(e) => update({ tolerance: +e.target.value / 100 })}
              />
            </label>
          )}
          <div className="row">
            {(["x", "y"] as const).map((k) => (
              <label key={k}>
                Layout {k}
                <input
                  type="number"
                  value={p[k]}
                  onChange={(e) => update({ [k]: +e.target.value })}
                />
              </label>
            ))}
          </div>
          {lib.catalogue[p.kind].terminals.map((t) => {
            const pin = p.ref + "." + t;
            return (
              <label key={pin}>
                {pin} net
                <input
                  list="nets"
                  placeholder="Disconnected"
                  value={a.pins.find((c) => c.pin === pin)?.net || ""}
                  onChange={(e) => {
                    const net = e.target.value.toUpperCase(),
                      pins = a.pins.filter((c) => c.pin !== pin);
                    edit({ ...a, pins: net ? [...pins, { pin, net }] : pins });
                  }}
                />
              </label>
            );
          })}
          <datalist id="nets">
            {Array.from(new Set(a.pins.map((c) => c.net))).map((n) => (
              <option key={n}>{n}</option>
            ))}
          </datalist>
          <button
            onClick={() => {
              edit({
                ...a,
                parts: a.parts.filter((x) => x !== p),
                pins: a.pins.filter((c) => !c.pin.startsWith(p.ref + ".")),
              });
              select("");
            }}
          >
            Remove {p.ref}
          </button>
        </fieldset>
      )}
      {group("target", "Voltage target")}
      {!a.target && (
        <button onClick={() => edit({ ...a, target: lib.templates.rc.target })}>
          Add RC target
        </button>
      )}
      {group("board", "Board")}
      {group("enclosure", "Enclosure")}
      {!a.enclosure && (
        <button
          onClick={() =>
            edit({
              ...a,
              board: lib.templates.sensor.board,
              enclosure: lib.templates.sensor.enclosure,
            })
          }
        >
          Add enclosure and board
        </button>
      )}
      <p>
        Fixed orientation, centred on the floor. Synthetic dimensions exclude
        mounting, connector access, heat and cables.
      </p>
    </>
  );
}
