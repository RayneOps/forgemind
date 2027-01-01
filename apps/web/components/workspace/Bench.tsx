import { useEffect, useState } from "react";
import { post } from "@/lib/builder";
import { request } from "@/lib/api";
type Entry = {
  id: string;
  kind: string;
  prediction_V?: number;
  node?: string;
  low?: number;
  high?: number;
  state?: string;
  delta_V?: number;
  margin_V?: number;
  explanation?: string;
};
export function Bench({
  base,
  sid,
  history,
}: {
  base: string;
  sid: string;
  history: boolean;
}) {
  const url = base + "/" + sid + "/bench";
  const [rows, set] = useState<Entry[]>([]),
    [error, warn] = useState(""),
    [busy, wait] = useState(false);
  const [text, write] = useState(""),
    [kind, choose] = useState("synthetic");
  useEffect(() => {
    let alive = true;
    request<Entry[]>(url)
      .then((data) => {
        if (alive) set(data);
      })
      .catch((err) => warn(String(err)));
    return () => {
      alive = false;
    };
  }, [url]);
  async function submit(data: unknown) {
    wait(true);
    warn("");
    try {
      const item = await post<Entry>(url, data);
      set((prev) => [...prev, item]);
      write("");
    } catch (err) {
      warn(String(err));
    } finally {
      wait(false);
    }
  }
  function worksheet(row: Entry) {
    write(
      JSON.stringify(
        {
          revision: sid,
          plan: row.id,
          kind: row.kind,
          unit: "V",
          instrument: "",
          calibration: row.kind === "physical" ? "unknown" : "synthetic",
          operator: "",
          conditions: "",
          time: new Date().toISOString(),
          uncertainty: null,
          readings: [],
        },
        null,
        2,
      ),
    );
  }
  return (
    <section className="stack report">
      <h3>Bench · DC output voltage</h3>
      <p>
        Record limits before observation. Physical entries are operator reports.
        Supply uncertainty in V and a time with timezone.
      </p>
      {error && <p role="alert">{error}</p>}
      {!history && (
        <form
          onSubmit={(ev) => {
            ev.preventDefault();
            const values = new FormData(ev.currentTarget);
            void submit({
              revision: sid,
              kind,
              unit: "V",
              low: Number(values.get("low")),
              high: Number(values.get("high")),
            });
          }}
        >
          <label>
            Evidence type
            <select value={kind} onChange={(e) => choose(e.target.value)}>
              <option>synthetic</option>
              <option>physical</option>
            </select>
          </label>
          <label>
            Lower limit V<input required type="number" step="any" name="low" />
          </label>
          <label>
            Upper limit V<input required type="number" step="any" name="high" />
          </label>
          <button disabled={busy}>Declare limits</button>
        </form>
      )}
      {rows.map((r) => (
        <article key={r.id}>
          <strong>
            {r.kind} · {r.state || "Plan"}
          </strong>
          {r.prediction_V != null ? (
            <>
              <p>
                {r.node} prediction {r.prediction_V} V · limits {r.low}–{r.high}{" "}
                V
              </p>
              {!history && (
                <button onClick={() => worksheet(r)}>Fill worksheet</button>
              )}
            </>
          ) : (
            <p>
              Deviation {r.delta_V} V · margin {r.margin_V} V. {r.explanation}
            </p>
          )}
          <details>
            <summary>Audit record</summary>
            <pre style={{ whiteSpace: "pre-wrap", overflowWrap: "anywhere" }}>
              {JSON.stringify(r, null, 2)}
            </pre>
          </details>
        </article>
      ))}
      {!history && (
        <>
          <label>
            Import JSON
            <input
              type="file"
              accept=".json"
              onChange={async (e) => {
                const f = e.target.files?.[0];
                if (f && f.size <= 16384) write(await f.text());
                else warn("Choose a JSON record up to 16 KB");
              }}
            />
          </label>
          <label>
            Observation JSON
            <textarea
              rows={13}
              value={text}
              onChange={(e) => write(e.target.value)}
            />
          </label>
          <button
            disabled={busy || !text}
            onClick={() => {
              try {
                const obj = JSON.parse(text);
                if (!obj.plan) throw Error();
                void submit(obj);
              } catch {
                warn("Use the worksheet JSON with a declared plan.");
              }
            }}
          >
            Record observation
          </button>
        </>
      )}
    </section>
  );
}
