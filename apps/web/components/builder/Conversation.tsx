import { useCallback, useEffect, useRef, useState } from "react";
import {
  ArrowUp,
  Copy,
  Pencil,
  Square,
  Cuboid,
  Sun,
  CircuitBoard,
} from "lucide-react";
import {
  post,
  route,
  draftDigest,
  draftKey,
  type Thread,
  type Open,
} from "@/lib/builder";
import { request } from "@/lib/api";
import { Review, Changes } from "./Review";
import { Outputs } from "./Outputs";
import { useAuth } from "@/lib/auth-context";

export const sensor =
  "Build an open-top sensor enclosure 80 × 50 × 30 mm with 2 mm walls and floor, a centred 70 × 40 × 12 mm board with 2 mm side clearance, and an ideal 5 V RC circuit. Start at 0 V, use 10 µF and choose from 10, 12, 15 or 18 kΩ. Allow ±1% R and ±5% C. Target 3.00–3.30 V at 150 ms and simulate 600 ms.";
export const solar =
  "I need a step-down transistor so my small solar panel generates more electricity.";
type Props = {
  project: string;
  go: (id: string) => void;
  open: Open;
  refresh: () => Promise<void>;
  version: number;
  artifact: string;
  applied: () => void;
};
export function Conversation({
  project,
  go,
  open,
  refresh,
  version,
  artifact,
  applied,
}: Props) {
  const { user } = useAuth(),
    uid = user!.id;
  const key = "prompt:" + uid + ":" + project,
    draft = draftKey(uid, project);
  const [text, type] = useState(""),
    [mode, choose] = useState("offline"),
    [busy, wait] = useState(false),
    [error, warn] = useState("");
  const [thread, set] = useState<Thread>({
      parent: null,
      number: 0,
      turns: [],
    }),
    [ready, loaded] = useState(!project),
    [dirty, mark] = useState(false);
  const input = useRef<HTMLTextAreaElement>(null),
    log = useRef<HTMLDivElement>(null),
    controller = useRef<AbortController | null>(null);
  const token = useRef(""),
    [copied, copy] = useState("");
  const reload = useCallback(async () => {
    if (project) set(await request<Thread>(route(project)));
    loaded(true);
  }, [project]);
  useEffect(() => {
    let live = true;
    Promise.resolve().then(async () => {
      if (!live) return;
      type(sessionStorage.getItem(key) || "");
      choose(localStorage.getItem("builder-mode:" + uid) || "offline");
      mark(!!sessionStorage.getItem(draft));
      try {
        await reload();
        requestAnimationFrame(() => {
          if (log.current)
            log.current.scrollTop = Number(
              sessionStorage.getItem(key + ":scroll") ??
                log.current.scrollHeight,
            );
        });
      } catch (e) {
        warn(String(e));
      }
      requestAnimationFrame(() => input.current?.focus());
    });
    const listen = () => mark(!!sessionStorage.getItem(draft));
    window.addEventListener("assembly-edit", listen);
    return () => {
      live = false;
      window.removeEventListener("assembly-edit", listen);
      controller.current?.abort();
    };
  }, [key, draft, reload, uid, version]);
  function write(value: string) {
    type(value);
    sessionStorage.setItem(key, value);
    token.current = "";
    sessionStorage.removeItem(key + ":send");
  }
  function bottom() {
    requestAnimationFrame(() => {
      if (log.current) log.current.scrollTop = log.current.scrollHeight;
    });
  }
  const measured = useCallback(() => {
    if (
      log.current &&
      log.current.scrollHeight -
        log.current.scrollTop -
        log.current.clientHeight <
        540
    )
      bottom();
  }, []);
  async function send() {
    if (!text.trim() || busy || !ready) return;
    wait(true);
    warn("");
    const ctrl = new AbortController();
    const deadline = window.setTimeout(() => ctrl.abort("deadline"), 65000);
    controller.current = ctrl;
    try {
      token.current =
        token.current ||
        sessionStorage.getItem(key + ":send") ||
        crypto.randomUUID();
      sessionStorage.setItem(key + ":send", token.current);
      const result = await post<{ project: string }>(
        "/builder/turns",
        {
          key: token.current,
          text: text.trim(),
          mode,
          project: project || null,
          parent: thread.parent,
          draft: await draftDigest(draft),
          artifact: [
            "Bench",
            "Board",
            "Mechanical",
            "Evidence",
            "Simulation",
          ].includes(artifact)
            ? artifact
            : "Schematic",
        },
        ctrl.signal,
      );
      write("");
      await refresh();
      if (!project) go(result.project);
      else {
        await reload();
        bottom();
        applied();
      }
    } catch (e) {
      warn(
        ctrl.signal.reason === "deadline"
          ? "Inference timed out. Retry or select Offline."
          : ctrl.signal.aborted
            ? "Stopped. Reopen the project to check any submitted work."
            : String(e),
      );
    } finally {
      clearTimeout(deadline);
      wait(false);
      controller.current = null;
      requestAnimationFrame(() => input.current?.focus());
    }
  }
  const empty = thread.turns.length === 0 && !busy;
  return (
    <section className={"conversation " + (empty ? "empty" : "")}>
      {!empty && (
        <div
          className="thread"
          ref={log}
          onScroll={(e) =>
            sessionStorage.setItem(
              key + ":scroll",
              String(e.currentTarget.scrollTop),
            )
          }
        >
          <div className="measure">
            {thread.turns.map((t) => (
              <article key={t.id}>
                <p className="bubble">{t.text}</p>
                <div className="actions message-tools">
                  <button
                    onClick={() => {
                      void navigator.clipboard
                        .writeText(t.text)
                        .then(() => copy(t.id))
                        .catch(() => warn("Clipboard unavailable"));
                    }}
                  >
                    <Copy />
                    {copied === t.id ? "Copied" : "Copy"}
                  </button>
                  <button
                    onClick={() => {
                      write(t.text);
                      input.current?.focus();
                    }}
                  >
                    <Pencil />
                    Edit and resubmit
                  </button>
                </div>
                <strong className="signature">
                  <Cuboid />
                  ForgeMind ·{" "}
                  {t.metrics && (
                    <span>
                      {(t.metrics.elapsed_ms / 1000).toFixed(1)} s / 10 s goal ·{" "}
                      {t.metrics.repair ? "Repaired" : "First pass"} ·{" "}
                    </span>
                  )}
                  {t.mode === "offline" ? "Offline" : "Gateway plan"}
                </strong>
                <p>{t.message}</p>
                {t.comparison && <Changes diff={t.comparison} />}
                {t.state === "review" && (
                  <Review
                    turn={t}
                    project={project}
                    draft={draft}
                    refresh={async () => {
                      await reload();
                      applied();
                      bottom();
                    }}
                  />
                )}
                {t.revision && (
                  <Outputs
                    project={project}
                    sid={t.revision}
                    open={open}
                    updated={measured}
                  />
                )}
              </article>
            ))}
            {busy && (
              <p role="status">
                {mode === "offline"
                  ? "Validating the request…"
                  : "Checking Gateway permissions and structured plan…"}
              </p>
            )}
          </div>
        </div>
      )}
      <div className="measure compose">
        {empty && (
          <h1>
            {project
              ? "What would you like to change?"
              : "What do you want to build?"}
          </h1>
        )}
        {error && (
          <p role="alert">
            {error}{" "}
            <button
              onClick={() => {
                if (ready) void send();
                else void reload();
              }}
            >
              Retry
            </button>
          </p>
        )}
        {project && (
          <small>
            Using{" "}
            {thread.number
              ? "saved revision " + thread.number
              : "the saved project"}
            {dirty ? " · Unsaved workspace draft kept separately" : ""}
          </small>
        )}
        {mode === "gateway" && <GatewayInfo key={thread.turns.length} />}
        <form
          onSubmit={(e) => {
            e.preventDefault();
            void send();
          }}
        >
          <textarea
            ref={input}
            aria-label="Describe your project"
            placeholder="Describe your device, circuit or enclosure…"
            value={text}
            disabled={!ready}
            readOnly={busy}
            maxLength={2000}
            onChange={(e) => write(e.target.value)}
            onKeyDown={(e) => {
              if (
                e.key === "Enter" &&
                !e.shiftKey &&
                !e.nativeEvent.isComposing &&
                e.keyCode !== 229
              ) {
                e.preventDefault();
                void send();
              }
            }}
          />
          <div className="actions">
            <select
              disabled={busy}
              aria-label="Builder mode"
              value={mode}
              onChange={(e) => {
                choose(e.target.value);
                localStorage.setItem("builder-mode:" + uid, e.target.value);
                write(text);
                warn("");
              }}
            >
              <option value="offline">Offline · local tools</option>
              <option value="gateway">RayneOps Gateway</option>
            </select>
            {busy ? (
              <button type="button" onClick={() => controller.current?.abort()}>
                <Square />
                Stop
              </button>
            ) : (
              <button
                className="primary"
                aria-label="Send"
                disabled={!ready || !text.trim()}
              >
                <ArrowUp />
              </button>
            )}
          </div>
        </form>
        {empty && (
          <div className="actions samples">
            {[
              ["Classroom sensor", sensor],
              ["Solar panel", solar],
              [
                "Loaded divider",
                "Build a loaded divider with a 5 V source, 1 kΩ upper resistor, 1 kΩ lower resistor and 1 kΩ load.",
              ],
            ].map(([name, message], i) => (
              <button
                key={name}
                onClick={() => {
                  write(message);
                  input.current?.focus();
                }}
              >
                {
                  [
                    <Cuboid key="c" />,
                    <Sun key="s" />,
                    <CircuitBoard key="b" />,
                  ][i]
                }
                {name}
              </button>
            ))}
          </div>
        )}
      </div>
    </section>
  );
}

function GatewayInfo() {
  const [status, set] = useState<import("@/lib/builder").Status | null>();
  useEffect(() => {
    void request<import("@/lib/builder").Status>("/builder/status?probe=true")
      .then(set)
      .catch(() => set(null));
  }, []);
  if (status === undefined) return <small>Gateway · Checking configuration…</small>;
  if (!status) return <small>Gateway · Status unavailable. Retry or use Offline.</small>;
  return (
    <small>
      Gateway · {status?.model || "Checking configuration"} ·{" "}
      {status?.configured ? "Configured" : "Setup required"} ·{" "}
      {status?.alias ? "Visible" : "Visibility unverified"} ·{" "}
      {status?.structured ? "Completion received" : "Completion unverified"} ·{" "}
      {status?.accepted ? "Plan accepted" : "Plan unverified"} · 55 s inference
      budget
    </small>
  );
}
