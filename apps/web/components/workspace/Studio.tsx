"use client";
import { useState, useEffect, useRef } from "react";
import {
  PanelLeft,
  PanelRight,
  Undo2,
  Redo2,
  Play,
  CircuitBoard,
  Box,
  Activity,
  Files,
  ChevronDown,
} from "lucide-react";
import Link from "next/link";
import { draftKey } from "@/lib/builder";
import { useAuth } from "@/lib/auth-context";
import { request, getProject, type Project } from "@/lib/api";
import { client } from "@/lib/core";
import {
  download,
  type Assembly,
  type Snapshot,
  type Library,
  type Draft,
  type Diff,
} from "@/lib/assembly";
import Legacy from "./Legacy";
import { Inspector, Differences } from "./Inspector";
import { Bench } from "./Bench";
import { BoardView } from "./BoardView";
import { Schematic } from "./Schematic";
import { Evidence, Checks } from "./Evidence";

const tools = {
  core: "Experiments",
  overview: "Overview",
  requirements: "Requirements",
  control: "Control",
  firmware: "Firmware",
  electronics: "Electronics",
  cad: "Legacy CAD estimates",
  agents: "AI Team",
  artifacts: "Artifacts",
};
const views = {
  Schematic: CircuitBoard,
  Board: CircuitBoard,
  Bench: Activity,
  Mechanical: Box,
  Simulation: Activity,
  Evidence: Files,
};
const examples = [
  "Change only the enclosure length to 90 mm",
  "Tighten the voltage range to 3.15–3.17 V",
  "Use RC template",
  "Use divider template",
  "Use sensor template",
];
const running = ["waiting", "queued", "running"];

export default function Studio({
  project,
  initial,
  revision,
  embedded,
  onView,
  onSave,
}: {
  project: string;
  initial?: string;
  revision?: string;
  embedded?: boolean;
  onView?: (name: string) => void;
  onSave?: () => void;
}) {
  const { user } = useAuth(),
    base = "/projects/" + project + "/snapshots",
    prefs = "studio-" + user?.id;
  const draftStorage = draftKey(user!.id, project);
  const [conflict, flagConflict] = useState(false);
  const [info, setInfo] = useState<Project>(),
    [lib, set] = useState<Library>(),
    [draft, change] = useState<Assembly>();
  const [before, undoStack] = useState<Assembly[]>([]),
    [after, redoStack] = useState<Assembly[]>([]);
  const [error, warn] = useState(""),
    [busy, wait] = useState(false),
    [selected, select] = useState("");
  const [view, show] = useState("Schematic"),
    [left, explore] = useState(true),
    [right, dock] = useState(true),
    [tray, toggle] = useState(true);
  const [assistant, assist] = useState(false),
    [text, type] = useState(examples[0]),
    [proposal, review] = useState<Draft>();
  const [past, reopen] = useState<Snapshot>(),
    [diff, compare] = useState<Diff>({});
  const [validation, diagnose] = useState("");
  const panel = useRef<HTMLDivElement>(null);
  const current = lib?.current,
    snapshot = past || current;
  const active = Object.values(current?.checks || {}).some((c) =>
    running.includes(c.state),
  );
  const a = draft || snapshot?.assembly || lib?.templates.blank;
  const visible = draft ? undefined : snapshot;
  const legacy = view in tools;
  const small = () => window.innerWidth <= 1000;
  useEffect(() => {
    const saved = JSON.parse(localStorage.getItem(prefs) || "{}");
    Promise.all([getProject(project), request<Library>(base)])
      .then(([p, l]) => {
        setInfo(p);
        set(l);
        explore(!small() && (saved.left ?? true));
        dock(!small() && (saved.right ?? true));
        toggle(saved.tray ?? true);
        const pending = sessionStorage.getItem(draftStorage);
        if (
          initial &&
          (initial in views ||
            initial in tools ||
            ["Parts", "Connections"].includes(initial))
        )
          show(initial);
        if (revision && revision !== l.current?.id) {
          request<Snapshot>(base + "/" + revision)
            .then(reopen)
            .catch((e) => warn(e.message));
        } else if (pending) {
          const local = JSON.parse(pending);
          change(local.assembly);
          flagConflict(local.parent !== (l.current?.id || null));
        } else if (
          !l.current &&
          new URLSearchParams(location.search).has("sample")
        )
          change(l.templates.sensor);
        if (location.hash === "#core") show("core");
      })
      .catch((e) => warn(e.message));
  }, [base, project, prefs, draftStorage, initial, revision]);
  useEffect(() => {
    if (!lib || past || !draft || conflict) return;
    sessionStorage.setItem(
      draftStorage,
      JSON.stringify({ parent: lib.current?.id || null, assembly: draft }),
    );
    window.dispatchEvent(new Event("assembly-edit"));
  }, [lib, draft, draftStorage, past, conflict]);
  useEffect(() => {
    if (lib && !small())
      localStorage.setItem(prefs, JSON.stringify({ left, right, tray }));
  }, [left, right, tray, prefs, lib]);
  useEffect(() => {
    if (!active) return;
    let live = true;
    let timer: ReturnType<typeof setTimeout>;
    async function poll() {
      try {
        const state = await request<Library>(base);
        if (live) set(state);
      } catch (err) {
        if (live) warn(String(err));
      }
      if (live) timer = setTimeout(poll, 1100);
    }
    timer = setTimeout(poll, 1100);
    return () => {
      live = false;
      clearTimeout(timer);
    };
  }, [active, base]);
  useEffect(() => {
    let live = true;
    const timer = setTimeout(() => {
      if (draft)
        request<{ errors: Record<string, string> }>(base + "/validate", {
          method: "POST",
          body: JSON.stringify(draft),
        })
          .then((r) => {
            if (live) diagnose(Object.values(r.errors).join(" "));
          })
          .catch((e) => {
            if (live) diagnose(e.message);
          });
    }, 300);
    return () => {
      live = false;
      clearTimeout(timer);
    };
  }, [base, draft]);
  function edit(next: Assembly) {
    if (!a) return;
    undoStack([...before.slice(-59), a]);
    redoStack([]);
    change(next);
    review(undefined);
    warn("");
  }
  function undo() {
    if (!before.length || !a) return;
    change(before.at(-1));
    undoStack(before.slice(0, -1));
    redoStack([...after, a]);
  }
  function redo() {
    if (!after.length || !a) return;
    change(after.at(-1));
    redoStack(after.slice(0, -1));
    undoStack([...before, a]);
  }
  function reset() {
    if (draft) {
      sessionStorage.removeItem(draftStorage);
      window.dispatchEvent(new Event("assembly-edit"));
    }
    flagConflict(false);
    change(undefined);
    review(undefined);
    reopen(undefined);
    undoStack([]);
    redoStack([]);
    diagnose("");
    warn("");
  }
  function open(name: string) {
    show(name);
    if (small()) {
      explore(false);
      dock(false);
    }
    onView?.(name);
    if (!embedded)
      history.replaceState(
        null,
        "",
        location.pathname + (name === "core" ? "#core" : ""),
      );
  }
  function inspect(id: string) {
    select(id);
    assist(false);
    dock(true);
    if (small()) explore(false);
  }
  async function act(fn: () => Promise<void>) {
    wait(true);
    warn("");
    try {
      await fn();
    } catch (e) {
      warn(String(e));
    } finally {
      wait(false);
    }
  }
  const parent = current?.id || null;
  async function save(q?: Draft) {
    await request(base, {
      method: "PATCH",
      body: JSON.stringify({
        parent,
        key: crypto.randomUUID(),
        approved: true,
        assembly: q?.assembly || a,
        request: q?.request,
        issued: q?.issued,
        token: q?.token,
      }),
    });
    set(await request<Library>(base));
    reset();
    onSave?.();
    if (small()) dock(false);
  }
  async function run(only?: string) {
    await request(base + "/" + parent + "/runs", {
      method: "POST",
      body: JSON.stringify({ key: crypto.randomUUID(), only }),
    });
    set(await request<Library>(base));
    toggle(true);
  }
  async function archive() {
    const response = await fetch(
      (process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000/api") +
        base +
        "/" +
        visible?.id +
        "/export",
      {
        headers: {
          Authorization: "Bearer " + localStorage.getItem("forgemind_token"),
        },
      },
    );
    if (!response.ok)
      throw Error("Export unavailable. Check saved files and permissions.");
    download(await response.blob(), "project-r" + visible?.number + ".zip");
  }
  if (!lib || !a)
    return (
      <main className="site pad">
        {!embedded && (
          <Link href={"/dashboard?project=" + project}>Conversation</Link>
        )}
        <p role="status">{error || "Loading workspace…"}</p>
      </main>
    );
  const editor = { a, lib, edit, selected, select: inspect };
  const pending = Object.values(current?.checks || {}).some((c) =>
    ["never run", "failed", "cancelled"].includes(c.state),
  );
  return (
    <main
      className="studio"
      onKeyDown={(e) => {
        if (
          (e.ctrlKey || e.metaKey) &&
          e.key === "z" &&
          !["INPUT", "TEXTAREA"].includes((e.target as HTMLElement).tagName)
        ) {
          e.preventDefault();
          if (e.shiftKey) redo();
          else undo();
        }
        if (e.key === "Escape") {
          dock(false);
          explore(false);
        }
      }}
    >
      <header className="line">
        <button
          aria-label="Explorer"
          onClick={() => {
            explore(!left);
            if (small()) dock(false);
          }}
        >
          <PanelLeft />
        </button>
        {!embedded && (
          <Link href={"/dashboard?project=" + project}>Conversation</Link>
        )}
        <span className="grow">{embedded ? "" : info?.title}</span>
        <small>
          {snapshot ? "r" + snapshot.number : "New"} ·{" "}
          {past
            ? "History"
            : draft
              ? "Draft"
              : active
                ? "Running"
                : current
                  ? "Saved"
                  : "Empty"}
        </small>
        {!legacy &&
          (past ? (
            <button
              onClick={() => {
                reopen(undefined);
                change(past.assembly);
              }}
            >
              Restore as draft
            </button>
          ) : draft ? (
            <button
              className="primary"
              disabled={busy || active || conflict}
              onClick={() => act(() => save())}
            >
              Save revision
            </button>
          ) : (
            <button
              className="primary"
              disabled={busy || active || !pending}
              onClick={() => act(() => run())}
            >
              <Play />
              {active ? "Running…" : "Run checks"}
            </button>
          ))}
        <button
          aria-label="Inspector panel"
          onClick={() => {
            dock(!right);
            if (small()) explore(false);
          }}
        >
          <PanelRight />
        </button>
      </header>
      {error && <div role="alert">{error}</div>}
      {conflict && (
        <div role="alert">
          Saved revision changed. Your local draft is preserved. Review it
          before replacing the newer design.{" "}
          <button onClick={() => flagConflict(false)}>
            Use draft as replacement
          </button>
        </div>
      )}
      <div className="work">
        {left && (
          <aside className="explorer stack">
            <small>PROJECT</small>
            <nav>
              <details open={legacy}>
                <summary>Project tools</summary>
                {Object.entries(tools).map(([id, label]) => (
                  <button
                    key={id}
                    aria-pressed={id === view}
                    onClick={() => open(id)}
                  >
                    {label}
                  </button>
                ))}
              </details>
            </nav>
            <small>ASSEMBLY</small>
            <nav>
              {["Parts", "Connections"].map((n) => (
                <button
                  key={n}
                  onClick={() => open(n === "Results & files" ? "Evidence" : n)}
                >
                  {n}
                </button>
              ))}
            </nav>
            <small>HISTORY</small>
            <nav>
              {lib.history.map((h) => (
                <button
                  key={h.id}
                  disabled={!!draft}
                  onClick={() =>
                    act(async () => {
                      reset();
                      if (h.id !== parent) {
                        const r = await request<Snapshot>(base + "/" + h.id);
                        compare(
                          await request<Diff>(
                            base + "/" + h.id + "/compare/" + parent,
                          ),
                        );
                        reopen(r);
                      }
                      open("Evidence");
                    })
                  }
                >
                  Revision {h.number}
                  {parent === h.id ? " · Current" : ""}
                </button>
              ))}
            </nav>
          </aside>
        )}
        <section className="middle">
          {!legacy && (
            <nav className="line tabs">
              {Object.entries(views).map(([name, Icon]) => (
                <button
                  aria-pressed={view === name}
                  key={name}
                  onClick={() => open(name)}
                >
                  <Icon />
                  {name}
                </button>
              ))}
              <button
                className="push"
                disabled={!before.length}
                aria-label="Undo"
                onClick={undo}
              >
                <Undo2 />
              </button>
              <button disabled={!after.length} aria-label="Redo" onClick={redo}>
                <Redo2 />
              </button>
              {draft && <button onClick={reset}>Discard</button>}
            </nav>
          )}
          <div className="canvas" key={view}>
            {legacy ? (
              <div className="legacy">
                {view === "agents" && (
                  <p>
                    Local task planning only. No execution or provider calls.
                  </p>
                )}
                <Legacy
                  projectId={project}
                  activeTab={view as keyof typeof tools}
                />
              </div>
            ) : view === "Bench" ? (
              visible ? (
                <Bench
                  key={visible.id}
                  base={base}
                  sid={visible.id}
                  history={!!past}
                />
              ) : (
                <p>Save a revision before recording evidence.</p>
              )
            ) : view === "Board" ? (
              <BoardView a={a} edit={edit} base={base} sid={visible?.id} />
            ) : view === "Schematic" ? (
              a.parts.length ? (
                <Schematic {...editor} />
              ) : (
                <div className="stack pad">
                  <h2>Choose a starting point</h2>
                  <p>
                    {info?.description ||
                      "Start with ideal components or review a synthetic example."}
                  </p>
                  {["sensor", "rc", "divider"].map((k) => (
                    <button
                      key={k}
                      onClick={() =>
                        edit({
                          ...lib.templates[k],
                          ...(k !== "sensor"
                            ? { board: a.board, enclosure: a.enclosure }
                            : {}),
                        })
                      }
                    >
                      {k === "sensor"
                        ? "Classroom sensor"
                        : k.toUpperCase() + " circuit"}
                    </button>
                  ))}
                  <button onClick={() => inspect("")}>
                    Add parts manually
                  </button>
                </div>
              )
            ) : ["Parts", "Connections"].includes(view) ? (
              <div className="stack pad">
                <h2>{view}</h2>
                {view === "Connections" && (
                  <table>
                    <thead>
                      <tr>
                        <th>Net</th>
                        <th>Junction members</th>
                      </tr>
                    </thead>
                    <tbody>
                      {Array.from(new Set(a.pins.map((c) => c.net))).map(
                        (net) => (
                          <tr key={net}>
                            <td>{net}</td>
                            <td>
                              {a.pins
                                .filter((c) => c.net === net)
                                .map((c) => c.pin)
                                .join(" ↔ ")}
                            </td>
                          </tr>
                        ),
                      )}
                    </tbody>
                  </table>
                )}
                {a.parts.map((p) => (
                  <button key={p.ref} onClick={() => inspect(p.ref)}>
                    {p.ref} · {p.kind} ·{" "}
                    {view === "Parts"
                      ? p.values.join(", ") + " " + lib.catalogue[p.kind].unit
                      : lib.catalogue[p.kind].terminals
                          .map(
                            (t) =>
                              t +
                              " → " +
                              (a.pins.find((c) => c.pin === p.ref + "." + t)
                                ?.net || "open"),
                          )
                          .join(" / ")}
                  </button>
                ))}
              </div>
            ) : (
              <>
                <Evidence
                  key={visible?.id || "draft"}
                  view={view}
                  a={a}
                  project={project}
                  snapshot={visible}
                />
                {past && (
                  <div className="pad">
                    <h3>Changes to current revision</h3>
                    <Differences diff={diff} />
                    <button onClick={reset}>Return to current</button>
                  </div>
                )}
                {visible && (
                  <div className="row wraprow pad">
                    {!past && view === "Evidence" && (
                      <button
                        disabled={active || busy}
                        onClick={() => act(() => run())}
                      >
                        Run system checks
                      </button>
                    )}
                    <button onClick={() => act(archive)}>Export project</button>
                    {!past &&
                      Object.keys(visible.designs).map((k) => (
                        <button
                          disabled={active || busy}
                          key={k}
                          onClick={() => act(() => run(k))}
                        >
                          Rerun {k}
                        </button>
                      ))}
                  </div>
                )}
              </>
            )}
          </div>
          {!legacy && (
            <footer>
              <button aria-expanded={tray} onClick={() => toggle(!tray)}>
                <ChevronDown />
                Diagnostics & results
              </button>
              {tray && (
                <div aria-live="polite">
                  {draft && (
                    <p>
                      {validation ||
                        "Unsaved changes · Review dimensions, tolerances and connections."}
                    </p>
                  )}
                  <Checks snapshot={visible} />
                  {Object.values(current?.checks || {})
                    .filter((c) => running.includes(c.state))
                    .map((c) => (
                      <button
                        key={c.job}
                        onClick={() =>
                          act(async () => {
                            await client(project).post(
                              "/runs/" + c.job + "/cancel",
                              {},
                            );
                            set(await request<Library>(base));
                          })
                        }
                      >
                        Cancel {c.state} job
                      </button>
                    ))}
                </div>
              )}
            </footer>
          )}
        </section>
        {right && !legacy && (
          <aside className="dock" ref={panel}>
            <div className="stack">
              <div className="row">
                <button aria-pressed={!assistant} onClick={() => assist(false)}>
                  Inspector
                </button>
                <button aria-pressed={assistant} onClick={() => assist(true)}>
                  AI assistant
                </button>
                <button
                  className="push"
                  onClick={() => dock(false)}
                  aria-label="Close panel"
                >
                  ×
                </button>
              </div>
              {past ? (
                <p>Historical revision · Restore to edit.</p>
              ) : assistant ? (
                <>
                  <h3>Offline instructions</h3>
                  <p>
                    Gateway ·{" "}
                    {lib.gateway === "unconfigured"
                      ? "Unavailable"
                      : lib.gateway}
                    . Live unverified. Open Experiments for Gateway extraction.
                  </p>
                  {draft ? (
                    <p>Save or discard your draft first.</p>
                  ) : (
                    <>
                      {examples.map((s) => (
                        <button
                          key={s}
                          onClick={() => {
                            type(s);
                            review(undefined);
                          }}
                        >
                          {s}
                        </button>
                      ))}
                      <textarea
                        aria-label="Instruction"
                        value={text}
                        onChange={(e) => {
                          type(e.target.value);
                          review(undefined);
                        }}
                      />
                      <button
                        disabled={busy}
                        onClick={() =>
                          act(async () =>
                            review(
                              await request<Draft>(base + "/proposals", {
                                method: "POST",
                                body: JSON.stringify({ request: text, parent }),
                              }),
                            ),
                          )
                        }
                      >
                        Draft from request
                      </button>
                      {proposal && (
                        <>
                          <p>
                            {proposal.warning} Templates replace existing values
                            with synthetic defaults.
                          </p>
                          <Differences diff={proposal.diff} />
                          <div className="row">
                            <button
                              disabled={busy || active || conflict}
                              onClick={() => act(() => save(proposal))}
                            >
                              Apply
                            </button>
                            <button onClick={() => review(undefined)}>
                              Discard
                            </button>
                          </div>
                        </>
                      )}
                    </>
                  )}
                </>
              ) : (
                <Inspector {...editor} />
              )}
            </div>
          </aside>
        )}
      </div>
    </main>
  );
}
