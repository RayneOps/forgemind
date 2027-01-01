"use client";
import { useState, useEffect } from "react";
import { useRouter } from "next/navigation";
import { Eye, EyeOff } from "lucide-react";
import { AuthProvider, useAuth } from "@/lib/auth-context";
import { Brand } from "@/components/workspace/AppShell";

function Form() {
  const { login, register, user, loading } = useAuth(),
    router = useRouter();
  const [create, toggle] = useState(false),
    [visible, show] = useState(false),
    [busy, wait] = useState(false),
    [error, warn] = useState("");
  useEffect(() => {
    if (user) router.replace("/dashboard");
  }, [user, router]);
  return (
    <main className="site center">
      <form
        className="panel stack auth"
        onSubmit={async (e) => {
          e.preventDefault();
          const f = new FormData(e.currentTarget),
            email = String(f.get("email")),
            password = String(f.get("password"));
          wait(true);
          warn("");
          try {
            if (create) await register(String(f.get("name")), email, password);
            else await login(email, password);
          } catch (err) {
            warn(String(err));
            wait(false);
          }
        }}
      >
        <Brand />
        <h2>{create ? "Create your account" : "Sign in to your workspace"}</h2>
        {create && (
          <label>
            Name
            <input
              name="name"
              placeholder="Your name"
              autoComplete="name"
              required
            />
          </label>
        )}
        <label>
          Email address
          <input
            name="email"
            placeholder="you@example.com"
            type="email"
            autoComplete="email"
            required
          />
        </label>
        <label>
          Password
          <span className="row">
            <input
              name="password"
              type={visible ? "text" : "password"}
              placeholder="Min 8 characters"
              autoComplete={create ? "new-password" : "current-password"}
              required
              minLength={8}
            />
            <button
              type="button"
              aria-label={visible ? "Hide password" : "Show password"}
              onClick={() => show(!visible)}
            >
              {visible ? <EyeOff /> : <Eye />}
            </button>
          </span>
        </label>
        {error && <p role="alert">{error}</p>}
        <button className="primary" disabled={busy || loading}>
          {busy ? "Opening…" : create ? "Create Account" : "Sign In"}
        </button>
        <button
          type="button"
          disabled={busy}
          onClick={() => {
            toggle(!create);
            warn("");
          }}
        >
          {create ? "Back to sign in" : "Create account"}
        </button>
      </form>
    </main>
  );
}
export default function Auth() {
  return (
    <AuthProvider>
      <Form />
    </AuthProvider>
  );
}
