"use client";
import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { AuthProvider, useAuth } from "@/lib/auth-context";
import { listProjects, createProject, type Project, type Domain, listDomains } from "@/lib/api";
import AppShell from "@/components/workspace/AppShell";

const DOMAIN_ICONS: Record<string, string> = {
  control_systems: "⚙️", firmware: "💾", electronics: "⚡",
  mechanical: "🔩", mobile_robotics: "🤖", robotic_arms: "🦾",
  simulation: "📊", mechatronics: "🔗", aerial_robotics: "🛸", manufacturing: "🏭",
};

const TEMPLATES = [
  { id: "embedded_controller", title: "Embedded Controller", description: "Microcontroller firmware with GPIO, UART, and I2C", domain: "firmware", icon: "💾" },
  { id: "pcb_prototype", title: "PCB Prototype", description: "Low-voltage circuit with schematic and BOM", domain: "electronics", icon: "⚡" },
  { id: "control_analysis", title: "Control System Analysis", description: "Transfer function, PID design, stability margins", domain: "control_systems", icon: "⚙️" },
  { id: "mechanical_enclosure", title: "Mechanical Enclosure", description: "Parametric enclosure with STEP/STL export", domain: "mechanical", icon: "🔩" },
  { id: "indoor_robot", title: "Indoor Mobile Robot", description: "Differential-drive robot with kinematics analysis", domain: "mobile_robotics", icon: "🤖" },
  { id: "robotic_arm", title: "Robotic Arm Concept", description: "6-DOF manipulator FK/IK workspace analysis", domain: "robotic_arms", icon: "🦾" },
];

function Dashboard() {
  const { user, logout } = useAuth();
  const router = useRouter();
  const [projects, setProjects] = useState<Project[]>([]);
  const [domains, setDomains] = useState<Domain[]>([]);
  const [creating, setCreating] = useState(false);
  const [objective, setObjective] = useState("");
  const [showNewProject, setShowNewProject] = useState(false);
  const [newTitle, setNewTitle] = useState("");
  const [newDesc, setNewDesc] = useState("");
  const [newDomain, setNewDomain] = useState("");

  useEffect(() => {
    if (!user) return;
    Promise.all([listProjects(), listDomains()])
      .then(([p, d]) => { setProjects(p); setDomains(d); })
      .catch(console.error);
  }, [user]);

  const startFromObjective = async () => {
    if (!objective.trim()) return;
    setCreating(true);
    try {
      const p = await createProject({ title: objective.trim().slice(0, 60), description: objective });
      router.push(`/workspace/${p.id}`);
    } catch (e) { console.error(e); setCreating(false); }
  };

  const startFromTemplate = async (template: typeof TEMPLATES[0]) => {
    setCreating(true);
    try {
      const p = await createProject({ title: template.title, description: template.description, domain: template.domain });
      router.push(`/workspace/${p.id}`);
    } catch (e) { console.error(e); setCreating(false); }
  };

  const createBlankProject = async () => {
    if (!newTitle.trim()) return;
    setCreating(true);
    try {
      const p = await createProject({ title: newTitle, description: newDesc, domain: newDomain || undefined });
      router.push(`/workspace/${p.id}`);
    } catch (e) { console.error(e); setCreating(false); }
  };

  return (
    <AppShell user={user} onLogout={logout} currentPage="dashboard">
      <div style={{ padding: "32px", maxWidth: "1200px", margin: "0 auto", overflowY: "auto", height: "100%" }}>

        {/* Hero input */}
        <div style={{ marginBottom: "40px" }}>
          <h1 style={{ fontSize: "24px", fontWeight: 700, marginBottom: "8px" }}>
            What are we engineering today?
          </h1>
          <p style={{ color: "var(--text-muted)", marginBottom: "20px" }}>
            Describe your objective and ForgeMind will assemble an AI engineering team and tools.
          </p>
          <div style={{ display: "flex", gap: "10px" }}>
            <input
              className="eng-input"
              placeholder="e.g. Design an embedded controller for a differential-drive robot with motor speed control via PID…"
              value={objective}
              onChange={e => setObjective(e.target.value)}
              onKeyDown={e => e.key === "Enter" && startFromObjective()}
              style={{ flex: 1, fontSize: "14px", padding: "12px 16px" }}
            />
            <button className="btn-primary" onClick={startFromObjective} disabled={creating || !objective.trim()} style={{ whiteSpace: "nowrap", padding: "12px 24px" }}>
              {creating ? "Starting…" : "Start Project →"}
            </button>
          </div>
        </div>

        {/* Domain status grid */}
        <div style={{ marginBottom: "40px" }}>
          <h2 style={{ fontSize: "13px", fontWeight: 600, color: "var(--text-muted)", textTransform: "uppercase", letterSpacing: "0.1em", marginBottom: "16px" }}>
            Engineering Domains
          </h2>
          <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fill, minmax(200px, 1fr))", gap: "10px" }}>
            {domains.map(d => (
              <div key={d.id} className="eng-card" style={{ padding: "14px" }}>
                <div style={{ display: "flex", alignItems: "center", gap: "8px", marginBottom: "6px" }}>
                  <span style={{ fontSize: "18px" }}>{DOMAIN_ICONS[d.id] || "🔧"}</span>
                  <span style={{ fontSize: "12px", fontWeight: 600 }}>{d.name.split(" & ")[0]}</span>
                </div>
                <div style={{
                  fontSize: "10px", fontWeight: 600, textTransform: "uppercase", letterSpacing: "0.05em",
                  color: d.status === "working" ? "var(--accent-green)" : d.status === "partial" ? "var(--accent-orange)" : d.status === "experimental" ? "var(--accent-cyan)" : "var(--text-muted)"
                }}>
                  ● {d.status}
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* Templates */}
        <div style={{ marginBottom: "40px" }}>
          <h2 style={{ fontSize: "13px", fontWeight: 600, color: "var(--text-muted)", textTransform: "uppercase", letterSpacing: "0.1em", marginBottom: "16px" }}>
            Start from a Template
          </h2>
          <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fill, minmax(280px, 1fr))", gap: "12px" }}>
            {TEMPLATES.map(t => (
              <button key={t.id} className="eng-card" style={{ textAlign: "left", cursor: "pointer", border: "1px solid var(--border)", background: "var(--bg-card)" }}
                onClick={() => startFromTemplate(t)}>
                <div style={{ fontSize: "24px", marginBottom: "10px" }}>{t.icon}</div>
                <div style={{ fontWeight: 600, marginBottom: "4px" }}>{t.title}</div>
                <div style={{ fontSize: "12px", color: "var(--text-muted)" }}>{t.description}</div>
              </button>
            ))}
          </div>
        </div>

        {/* Recent projects */}
        {projects.length > 0 && (
          <div>
            <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", marginBottom: "16px" }}>
              <h2 style={{ fontSize: "13px", fontWeight: 600, color: "var(--text-muted)", textTransform: "uppercase", letterSpacing: "0.1em" }}>
                Recent Projects
              </h2>
              <button onClick={() => setShowNewProject(true)} className="btn-ghost" style={{ fontSize: "12px" }}>
                + New Project
              </button>
            </div>
            <div style={{ display: "flex", flexDirection: "column", gap: "8px" }}>
              {projects.slice(0, 8).map(p => (
                <button key={p.id} onClick={() => router.push(`/workspace/${p.id}`)}
                  className="eng-card" style={{ textAlign: "left", cursor: "pointer", display: "flex", alignItems: "center", gap: "16px", padding: "14px 16px" }}>
                  <span style={{ fontSize: "20px" }}>{DOMAIN_ICONS[p.domain || ""] || "📐"}</span>
                  <div style={{ flex: 1 }}>
                    <div style={{ fontWeight: 600, fontSize: "14px" }}>{p.title}</div>
                    {p.description && <div style={{ fontSize: "12px", color: "var(--text-muted)", marginTop: "2px" }}>{p.description.slice(0, 80)}</div>}
                  </div>
                  <div style={{ fontSize: "11px", color: "var(--text-muted)" }}>
                    {new Date(p.updated_at).toLocaleDateString()}
                  </div>
                </button>
              ))}
            </div>
          </div>
        )}

        {/* New project modal */}
        {showNewProject && (
          <div style={{ position: "fixed", inset: 0, background: "rgba(0,0,0,0.7)", display: "flex", alignItems: "center", justifyContent: "center", zIndex: 50 }}>
            <div className="eng-card" style={{ width: "460px", padding: "28px" }}>
              <h3 style={{ fontSize: "16px", fontWeight: 700, marginBottom: "20px" }}>New Engineering Project</h3>
              <div style={{ display: "flex", flexDirection: "column", gap: "12px" }}>
                <input className="eng-input" placeholder="Project title *" value={newTitle} onChange={e => setNewTitle(e.target.value)} />
                <input className="eng-input" placeholder="Description (optional)" value={newDesc} onChange={e => setNewDesc(e.target.value)} />
                <select className="eng-input" value={newDomain} onChange={e => setNewDomain(e.target.value)}>
                  <option value="">Select primary domain (optional)</option>
                  {domains.map(d => <option key={d.id} value={d.id}>{d.name}</option>)}
                </select>
                <div style={{ display: "flex", gap: "10px", marginTop: "8px" }}>
                  <button className="btn-primary" onClick={createBlankProject} disabled={creating || !newTitle.trim()} style={{ flex: 1, justifyContent: "center" }}>
                    Create Project
                  </button>
                  <button className="btn-ghost" onClick={() => setShowNewProject(false)}>Cancel</button>
                </div>
              </div>
            </div>
          </div>
        )}
      </div>
    </AppShell>
  );
}

export default function DashboardPage() {
  return <AuthProvider><Dashboard /></AuthProvider>;
}
