"use client";
import { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { Pencil, Trash2, ArrowUpRight } from "lucide-react";
import AppShell, { Account } from "@/components/workspace/AppShell";
import {
  listProjects,
  listDomains,
  createProject,
  updateProject,
  deleteProject,
  type Domain,
  type Project,
} from "@/lib/api";

function Projects() {
  const router = useRouter();
  const [rows, set] = useState<Project[]>([]),
    [domains, load] = useState<Domain[]>([]),
    [error, warn] = useState("");
  const [search, filter] = useState(""),
    [sort, order] = useState("Recent"),
    [busy, wait] = useState(false);
  const [title, name] = useState(""),
    [sample, choose] = useState(false),
    [ready, done] = useState(false);
  useEffect(() => {
    listProjects()
      .then(set)
      .catch((e) => warn(e.message))
      .finally(() => done(true));
    listDomains()
      .then(load)
      .catch((e) => warn(e.message));
  }, []);
  const visible = rows
    .filter((p) => p.title.toLowerCase().includes(search.toLowerCase()))
    .sort((a, b) =>
      sort === "Recent"
        ? Date.parse(b.updated_at) - Date.parse(a.updated_at)
        : a.title.localeCompare(b.title),
    );
  async function change(p: Project, remove = false) {
    try {
      if (remove) {
        if (!confirm("Delete " + p.title + " from projects?")) return;
        await deleteProject(p.id);
        set(rows.filter((x) => x.id !== p.id));
      } else {
        const title = prompt("Rename project", p.title)?.trim();
        if (!title) return;
        const updated = await updateProject(p.id, { title });
        set(rows.map((x) => (x.id === p.id ? updated : x)));
      }
    } catch (e) {
      warn(String(e));
    }
  }
  return (
    <main className="site">
      <Account />
      <div className="wrap stack">
        <h1>Projects</h1>
        {error && <p role="alert">{error}</p>}
        <section className="columns">
          <div className="stack">
            <div className="row">
              <input
                aria-label="Search projects"
                placeholder="Search projects"
                value={search}
                onChange={(e) => filter(e.target.value)}
              />
              <select
                aria-label="Sort projects"
                value={sort}
                onChange={(e) => order(e.target.value)}
              >
                <option>Recent</option>
                <option>Name</option>
              </select>
            </div>
            {!visible.length && (
              <p className="pad">
                {!ready
                  ? "Loading projects…"
                  : search
                    ? "No matching projects."
                    : "Start your first project with a goal or explore the classroom example."}
              </p>
            )}
            {visible.map((p) => (
              <div className="line" key={p.id}>
                <Link href={"/workspace/" + p.id} className="grow">
                  <strong>
                    {p.title} <ArrowUpRight size={14} />
                  </strong>
                  <p>
                    {p.status} · Modified{" "}
                    {new Date(p.updated_at).toLocaleString()}
                  </p>
                </Link>
                <button
                  aria-label={"Rename " + p.title}
                  onClick={() => change(p)}
                >
                  <Pencil />
                </button>
                <button
                  aria-label={"Delete " + p.title}
                  onClick={() => change(p, true)}
                >
                  <Trash2 />
                </button>
              </div>
            ))}
          </div>
          <form
            className="panel stack"
            onSubmit={async (e) => {
              e.preventDefault();
              wait(true);
              const f = new FormData(e.currentTarget);
              try {
                const p = await createProject({
                  title: title.trim(),
                  description: String(f.get("goal")),
                  domain: String(f.get("domain")) || undefined,
                });
                router.push("/workspace/" + p.id + (sample ? "?sample=1" : ""));
              } catch (err) {
                warn(String(err));
                wait(false);
              }
            }}
          >
            <h2>New project</h2>
            <div className="row">
              {["Blank", "Classroom example"].map((v, i) => (
                <button
                  type="button"
                  key={v}
                  aria-pressed={sample === !!i}
                  onClick={() => {
                    choose(!!i);
                    name(i ? "Classroom sensor" : "");
                  }}
                >
                  {v}
                </button>
              ))}
            </div>
            {sample && (
              <p>
                Synthetic RC circuit and board envelope. Review dimensions and
                assumptions before saving.
              </p>
            )}
            <label>
              Project name
              <input
                required
                placeholder="e.g. Design a sensor"
                value={title}
                onChange={(e) => name(e.target.value)}
              />
            </label>
            <label>
              Goal (optional)
              <textarea name="goal" placeholder="What do you want to check?" />
            </label>
            <label>
              Domain (optional)
              <select name="domain">
                <option value="">Multidisciplinary</option>
                {domains.map((d) => (
                  <option key={d.id} value={d.id}>
                    {d.name} · {d.status}
                  </option>
                ))}
              </select>
            </label>
            <button className="primary" disabled={!title.trim() || busy}>
              {busy ? "Creating…" : "Start Project"}
            </button>
          </form>
        </section>
      </div>
    </main>
  );
}
export default function Dashboard() {
  return (
    <AppShell>
      <Projects />
    </AppShell>
  );
}
