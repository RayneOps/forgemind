"use client";
import { useEffect, useState, useCallback } from "react";
import { PanelLeft, Columns2 } from "lucide-react";
import { listProjects, type Project } from "@/lib/api";
import AppShell from "@/components/workspace/AppShell";
import Studio from "@/components/workspace/Studio";
import { Library } from "@/components/builder/Library";
import { Conversation } from "@/components/builder/Conversation";
import { useAuth } from "@/lib/auth-context";

function Home() {
  const { user } = useAuth();
  const [rows, set] = useState<Project[]>([]),
    [project, select] = useState(""),
    [rail, toggle] = useState(false),
    [error, warn] = useState("");
  const [view, show] = useState("chat"),
    [artifact, focus] = useState("Schematic"),
    [sid, revision] = useState(""),
    [version, update] = useState(0),
    [chatRevision, reloadEditor] = useState(0),
    [epoch, reset] = useState(0);
  const [width, resize] = useState(38);
  const refresh = useCallback(async () => {
    set(await listProjects());
  }, []);
  const key = "builder-view:" + user?.id + ":";
  useEffect(() => {
    const restore = () => {
      const q = new URLSearchParams(location.search),
        id = q.get("project") || "";
      select(id);
      show(q.has("view") ? "work" : "chat");
      focus(q.get("view") || sessionStorage.getItem(key + id) || "Schematic");
      revision(q.get("revision") || "");
      toggle(
        window.innerWidth > 900 &&
          !q.has("view") &&
          localStorage.getItem(key + "rail") !== "closed",
      );
    };
    Promise.resolve().then(() => {
      restore();
      refresh().catch((e) => warn(String(e)));
    });
    window.addEventListener("popstate", restore);
    const narrow = () => {
      if (window.innerWidth < 1150) show((v) => (v === "split" ? "chat" : v));
      if (window.innerWidth < 900) toggle(false);
    };
    window.addEventListener("resize", narrow);
    return () => {
      window.removeEventListener("popstate", restore);
      window.removeEventListener("resize", narrow);
    };
  }, [refresh, key]);
  function go(id: string) {
    if (!id) {
      const promptKey = "prompt:" + user?.id + ":";
      sessionStorage.removeItem(promptKey);
      sessionStorage.removeItem(promptKey + ":send");
    }
    select(id);
    show("chat");
    reset((n) => n + 1);
    revision("");
    focus(sessionStorage.getItem(key + id) || "Schematic");
    toggle(
      window.innerWidth > 900 &&
        localStorage.getItem(key + "rail") !== "closed",
    );
    history.pushState(
      null,
      "",
      "/dashboard" + (id ? "?project=" + encodeURIComponent(id) : ""),
    );
  }
  function open(name: string, id = "") {
    toggle(false);
    focus(name);
    revision(id);
    show("work");
    sessionStorage.setItem(key + project, name);
    history.pushState(
      null,
      "",
      "/dashboard?" +
        new URLSearchParams({
          project,
          view: name,
          ...(id ? { revision: id } : {}),
        }),
    );
  }
  const current = rows.find((r) => r.id === project);
  return (
    <main className="builder">
      {rail && (
        <Library rows={rows} active={project} go={go} refresh={refresh} />
      )}
      <div className="stage">
        <header className="builder-head">
          <button
            aria-label="Projects menu"
            onClick={() => {
              toggle(!rail);
              localStorage.setItem(key + "rail", rail ? "closed" : "open");
            }}
          >
            <PanelLeft />
          </button>
          {project ? (
            <>
              <strong title={current?.title}>
                {current?.title || "Project"}
              </strong>
              <button
                aria-pressed={view === "chat"}
                onClick={() => go(project)}
              >
                Conversation
              </button>
              <button
                aria-pressed={view === "work"}
                onClick={() => open(artifact)}
              >
                Workspace
              </button>
              <button
                className="split-button"
                aria-label="Split view"
                aria-pressed={view === "split"}
                onClick={() => {
                  toggle(false);
                  revision("");
                  show("split");
                }}
              >
                <Columns2 />
              </button>
            </>
          ) : (
            !rail && <strong>ForgeMind</strong>
          )}
        </header>
        {error && <p role="alert">{error}</p>}
        <div className={"panes " + view}>
          {view !== "work" && (
            <div style={{ width: view === "split" ? width + "%" : "100%" }}>
              <Conversation
                key={project + epoch}
                project={project}
                go={go}
                open={open}
                refresh={refresh}
                version={version}
                artifact={artifact}
                applied={() => {
                  reloadEditor((n) => n + 1);
                  update((n) => n + 1);
                }}
              />
            </div>
          )}
          {view === "split" && (
            <div
              role="separator"
              tabIndex={0}
              aria-label="Resize conversation"
              aria-orientation="vertical"
              onKeyDown={(e) => {
                if (e.key.startsWith("Arrow"))
                  resize(
                    Math.min(
                      58,
                      Math.max(28, width + (e.key === "ArrowLeft" ? -2 : 2)),
                    ),
                  );
              }}
              onPointerDown={(e) =>
                e.currentTarget.setPointerCapture(e.pointerId)
              }
              onPointerMove={(e) => {
                if (e.currentTarget.hasPointerCapture(e.pointerId))
                  resize(
                    Math.min(
                      58,
                      Math.max(28, (e.clientX / window.innerWidth) * 100),
                    ),
                  );
              }}
            />
          )}
          {view !== "chat" && project && (
            <Studio
              key={project + artifact + sid + chatRevision}
              project={project}
              initial={artifact}
              revision={sid}
              embedded
              onView={(name) => {
                sessionStorage.setItem(key + project, name);
                if (view === "work")
                  history.replaceState(
                    null,
                    "",
                    "/dashboard?" +
                      new URLSearchParams({ project, view: name }),
                  );
              }}
              onSave={() => {
                update((n) => n + 1);
                void refresh();
              }}
            />
          )}
        </div>
      </div>
    </main>
  );
}
export default function Dashboard() {
  return (
    <AppShell>
      <Home />
    </AppShell>
  );
}
