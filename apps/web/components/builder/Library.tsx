import { useState } from "react";
import { Pencil, Trash2, Archive, Plus, LogOut } from "lucide-react";
import { Brand } from "../workspace/AppShell";
import { useAuth } from "@/lib/auth-context";
import { type Project, updateProject, deleteProject } from "@/lib/api";
import { Theme, Settings } from "./Settings";
export function Library({
  rows,
  active,
  go,
  refresh,
}: {
  rows: Project[];
  active: string;
  go: (p: string) => void;
  refresh: () => Promise<void>;
}) {
  const [search, filter] = useState(""),
    [all, expand] = useState(false),
    [error, warn] = useState("");
  const { user, logout } = useAuth();
  const visible = rows.filter(
    (p) =>
      (all || p.status !== "archived") &&
      p.title.toLowerCase().includes(search.toLowerCase()),
  );
  async function change(p: Project, action: string) {
    try {
      if (action === "Rename") {
        const title = prompt("Project title", p.title)?.trim();
        if (!title) return;
        await updateProject(p.id, { title });
      } else {
        if (!confirm(action + " " + p.title + "?")) return;
        if (action === "Delete") await deleteProject(p.id);
        else
          await updateProject(p.id, {
            status: action === "Archive" ? "archived" : "active",
          });
        if (active === p.id) go("");
      }
      await refresh();
    } catch (e) {
      warn(String(e));
    }
  }
  return (
    <aside className="rail">
      <Brand />
      <button onClick={() => go("")}>
        <Plus />
        New project
      </button>
      <input
        type="search"
        value={search}
        aria-label="Search projects"
        placeholder="Search projects"
        onChange={(e) => filter(e.target.value)}
      />
      <button onClick={() => expand(!all)}>
        {all ? "Recent conversations" : "All projects"}
      </button>
      <small>{all ? "LIBRARY" : "RECENT"}</small>
      <div className="recents">
        {visible.slice(0, all || search ? undefined : 12).map((p) => (
          <div key={p.id} className="recent">
            <button
              aria-pressed={active === p.id}
              title={p.title}
              onClick={() => go(p.id)}
            >
              {p.title}
              {p.status === "archived" ? " · Archived" : ""}
            </button>
            <details>
              <summary aria-label={"Manage " + p.title}>•••</summary>
              {[
                "Rename",
                p.status === "archived" ? "Restore" : "Archive",
                "Delete",
              ].map((action, i) => (
                <button key={action} onClick={() => change(p, action)}>
                  {
                    [
                      <Pencil key="p" />,
                      <Archive key="a" />,
                      <Trash2 key="d" />,
                    ][i]
                  }
                  {action}
                </button>
              ))}
            </details>
          </div>
        ))}
        {!visible.length && (
          <p>
            {search ? "No matches" : "Your conversations will appear here."}
          </p>
        )}
      </div>
      {error && <p role="alert">{error}</p>}
      <Settings />
      <Theme />
      <div className="account">
        <span>{user?.name}</span>
        <button onClick={logout}>
          <LogOut />
          Sign out
        </button>
      </div>
    </aside>
  );
}
