"use client";
import { useState } from "react";
import { useRouter } from "next/navigation";
import type { User } from "@/lib/api";

interface Props {
  user: User | null;
  onLogout: () => void;
  currentPage: string;
  children: React.ReactNode;
}

const NAV_ITEMS = [
  { id: "dashboard", label: "Dashboard", icon: "⊞", href: "/dashboard" },
  { id: "projects", label: "Projects", icon: "📁", href: "/dashboard" },
  { id: "workspace", label: "Workspaces", icon: "⚙", href: "/dashboard" },
  { id: "agents", label: "AI Team", icon: "🤖", href: "/dashboard" },
  { id: "simulation", label: "Sim Lab", icon: "📊", href: "/dashboard" },
  { id: "bom", label: "BOM", icon: "📋", href: "/dashboard" },
  { id: "docs", label: "Documents", icon: "📄", href: "/dashboard" },
];

export default function AppShell({ user, onLogout, currentPage, children }: Props) {
  const router = useRouter();
  const [navCollapsed, setNavCollapsed] = useState(false);

  return (
    <div style={{ display: "flex", height: "100vh", overflow: "hidden", background: "var(--bg-primary)" }}>
      {/* Sidebar */}
      <div style={{
        width: navCollapsed ? "50px" : "200px",
        background: "var(--bg-panel)",
        borderRight: "1px solid var(--border)",
        display: "flex",
        flexDirection: "column",
        transition: "width 0.2s",
        flexShrink: 0,
      }}>
        {/* Logo */}
        <div style={{ padding: "16px 12px", borderBottom: "1px solid var(--border)", display: "flex", alignItems: "center", gap: "8px" }}>
          <svg width="24" height="24" viewBox="0 0 32 32" fill="none" style={{ flexShrink: 0 }}>
            <polygon points="16,2 30,26 2,26" fill="none" stroke="#3b82f6" strokeWidth="2"/>
            <polygon points="16,8 26,24 6,24" fill="rgba(59,130,246,0.15)"/>
            <circle cx="16" cy="20" r="2" fill="#3b82f6"/>
          </svg>
          {!navCollapsed && <span style={{ fontWeight: 800, fontSize: "14px", whiteSpace: "nowrap" }}>ForgeMind AI</span>}
        </div>

        {/* Nav */}
        <nav style={{ flex: 1, padding: "8px", overflowY: "auto" }}>
          {NAV_ITEMS.map(item => (
            <button
              key={item.id}
              onClick={() => router.push(item.href)}
              style={{
                display: "flex",
                alignItems: "center",
                gap: "10px",
                padding: "8px 10px",
                borderRadius: "6px",
                width: "100%",
                background: currentPage === item.id ? "rgba(59,130,246,0.15)" : "transparent",
                color: currentPage === item.id ? "var(--accent-blue)" : "var(--text-secondary)",
                border: currentPage === item.id ? "1px solid rgba(59,130,246,0.3)" : "1px solid transparent",
                cursor: "pointer",
                fontSize: "13px",
                marginBottom: "2px",
                textAlign: "left",
                transition: "all 0.15s",
              }}
            >
              <span style={{ fontSize: "14px", flexShrink: 0 }}>{item.icon}</span>
              {!navCollapsed && <span style={{ whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis" }}>{item.label}</span>}
            </button>
          ))}
        </nav>

        {/* User section */}
        <div style={{ padding: "12px", borderTop: "1px solid var(--border)" }}>
          {user && !navCollapsed && (
            <div style={{ marginBottom: "8px" }}>
              <div style={{ fontSize: "12px", fontWeight: 600, color: "var(--text-primary)" }}>{user.name}</div>
              <div style={{ fontSize: "11px", color: "var(--text-muted)", overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>{user.email}</div>
            </div>
          )}
          <button onClick={onLogout} style={{
            width: "100%", padding: "6px", borderRadius: "6px", background: "transparent",
            border: "1px solid var(--border)", color: "var(--text-muted)", cursor: "pointer", fontSize: "12px",
          }}>
            {navCollapsed ? "↩" : "Sign out"}
          </button>
        </div>

        {/* Collapse toggle */}
        <button
          onClick={() => setNavCollapsed(!navCollapsed)}
          style={{ padding: "8px", background: "transparent", border: "none", color: "var(--text-muted)", cursor: "pointer", borderTop: "1px solid var(--border)" }}
        >
          {navCollapsed ? "→" : "←"}
        </button>
      </div>

      {/* Main content */}
      <div style={{ flex: 1, overflow: "hidden", display: "flex", flexDirection: "column" }}>
        {children}
      </div>
    </div>
  );
}
