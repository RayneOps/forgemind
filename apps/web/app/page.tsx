"use client";
import { useEffect } from "react";
import { useRouter } from "next/navigation";
import { AuthProvider, useAuth } from "@/lib/auth-context";

function Root() {
  const { user, loading } = useAuth();
  const router = useRouter();

  useEffect(() => {
    if (!loading) {
      router.replace(user ? "/dashboard" : "/auth");
    }
  }, [user, loading, router]);

  return (
    <div className="flex items-center justify-center min-h-screen" style={{ background: "var(--bg-primary)" }}>
      <div className="text-center">
        <div className="text-2xl font-bold mb-2" style={{ color: "var(--accent-blue)" }}>ForgeMind AI</div>
        <div style={{ color: "var(--text-muted)" }}>Initializing…</div>
      </div>
    </div>
  );
}

export default function Home() {
  return <AuthProvider><Root /></AuthProvider>;
}
