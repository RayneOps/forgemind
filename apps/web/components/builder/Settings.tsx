import { useState, useEffect } from "react";
import { request } from "@/lib/api";
import type { Status } from "@/lib/builder";
export function Theme() {
  const [choice, set] = useState("light");
  useEffect(() => {
    queueMicrotask(() => set(localStorage.getItem("forge-theme") || "light"));
  }, []);
  return (
    <label className="theme">
      Theme
      <select
        aria-label="Theme"
        value={choice}
        onChange={(e) => {
          const v = e.target.value;
          localStorage.setItem("forge-theme", v);
          document.documentElement.dataset.theme = v;
          set(v);
        }}
      >
        <option value="light">Light</option>
        <option value="dark">Dark</option>
        <option value="system">System</option>
      </select>
    </label>
  );
}
export function Settings() {
  const [status, set] = useState<Status>(),
    [error, warn] = useState("");
  async function check(probe: boolean) {
    try {
      set(await request<Status>("/builder/status?probe=" + probe));
      warn("");
    } catch (err) {
      warn(String(err));
    }
  }
  const value = (v?: boolean | null) =>
    v == null ? "Unchecked" : v ? "Yes" : "No";
  return (
    <details
      onToggle={(e) => {
        if (e.currentTarget.open) void check(false);
      }}
    >
      <summary>Gateway settings</summary>
      <p>Server configured · {value(status?.configured)}</p>
      <p>Key accepted · {value(status?.key)}</p>
      <p>Alias visible · {value(status?.alias)}</p>
      <p>
        Structured completion · {status?.structured ? "Received" : "Unverified"}
      </p>
      <p>
        {status?.model} ·{" "}
        {status?.accepted ? "Plan validated" : "Plan unverified"} · Live
        provider identity requires Gateway audit
      </p>
      <button onClick={() => check(true)}>Check permissions</button>
      {error && <p role="alert">{error}</p>}
    </details>
  );
}
