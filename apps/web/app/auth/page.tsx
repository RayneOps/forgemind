"use client";
import { useState } from "react";
import { useRouter } from "next/navigation";
import { AuthProvider, useAuth } from "@/lib/auth-context";

function AuthPage() {
  const [mode, setMode] = useState<"login" | "register">("login");
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const { login, register } = useAuth();
  const router = useRouter();

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      if (mode === "login") {
        await login(email, password);
      } else {
        await register(name, email, password);
      }
      router.replace("/dashboard");
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Authentication failed");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center engineering-grid" style={{ background: "var(--bg-primary)" }}>
      <div style={{ width: "100%", maxWidth: 420 }}>
        {/* Logo */}
        <div className="text-center mb-8">
          <div style={{ display: "inline-flex", alignItems: "center", gap: "10px", marginBottom: "8px" }}>
            <svg width="32" height="32" viewBox="0 0 32 32" fill="none">
              <polygon points="16,2 30,26 2,26" fill="none" stroke="#3b82f6" strokeWidth="2"/>
              <polygon points="16,8 26,24 6,24" fill="rgba(59,130,246,0.15)"/>
              <circle cx="16" cy="20" r="2" fill="#3b82f6"/>
            </svg>
            <span style={{ fontSize: "22px", fontWeight: 800, color: "var(--text-primary)" }}>ForgeMind AI</span>
          </div>
          <div style={{ color: "var(--text-muted)", fontSize: "13px" }}>AI-Native Engineering Workstation</div>
        </div>

        <div className="eng-card" style={{ padding: "32px" }}>
          <h2 style={{ fontSize: "18px", fontWeight: 700, marginBottom: "24px", color: "var(--text-primary)" }}>
            {mode === "login" ? "Sign in to your workspace" : "Create your workspace"}
          </h2>

          {error && (
            <div style={{ background: "rgba(239,68,68,0.1)", border: "1px solid rgba(239,68,68,0.3)", color: "#ef4444", padding: "10px 14px", borderRadius: "6px", marginBottom: "16px", fontSize: "13px" }}>
              {error}
            </div>
          )}

          <form onSubmit={submit} style={{ display: "flex", flexDirection: "column", gap: "14px" }}>
            {mode === "register" && (
              <div>
                <label style={{ display: "block", fontSize: "12px", color: "var(--text-secondary)", marginBottom: "6px" }}>Full Name</label>
                <input className="eng-input" type="text" value={name} onChange={e => setName(e.target.value)} placeholder="Your name" required />
              </div>
            )}
            <div>
              <label style={{ display: "block", fontSize: "12px", color: "var(--text-secondary)", marginBottom: "6px" }}>Email address</label>
              <input className="eng-input" type="email" value={email} onChange={e => setEmail(e.target.value)} placeholder="you@example.com" required />
            </div>
            <div>
              <label style={{ display: "block", fontSize: "12px", color: "var(--text-secondary)", marginBottom: "6px" }}>Password</label>
              <input className="eng-input" type="password" value={password} onChange={e => setPassword(e.target.value)} placeholder="Min 8 characters" required minLength={8} />
            </div>
            <button className="btn-primary" type="submit" disabled={loading} style={{ justifyContent: "center", padding: "10px", marginTop: "8px" }}>
              {loading ? "Please wait…" : mode === "login" ? "Sign In" : "Create Account"}
            </button>
          </form>

          <div style={{ textAlign: "center", marginTop: "20px", fontSize: "13px", color: "var(--text-muted)" }}>
            {mode === "login" ? (
              <>New to ForgeMind? <button onClick={() => setMode("register")} style={{ color: "var(--accent-blue)", background: "none", border: "none", cursor: "pointer" }}>Create account</button></>
            ) : (
              <>Already have an account? <button onClick={() => setMode("login")} style={{ color: "var(--accent-blue)", background: "none", border: "none", cursor: "pointer" }}>Sign in</button></>
            )}
          </div>
        </div>

        <div style={{ textAlign: "center", marginTop: "16px", fontSize: "11px", color: "var(--text-muted)" }}>
          Private Alpha · All engineering operations run real tools
        </div>
      </div>
    </div>
  );
}

export default function Auth() {
  return <AuthProvider><AuthPage /></AuthProvider>;
}
