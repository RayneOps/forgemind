"use client";
import Link from "next/link";
import { Cuboid, LogOut } from "lucide-react";
import { useEffect } from "react";
import { useRouter } from "next/navigation";
import { AuthProvider, useAuth } from "@/lib/auth-context";

export function Brand() {
  return (
    <Link className="brand" href="/">
      <Cuboid size={24} />
      ForgeMind
    </Link>
  );
}
function Session({ children }: { children: React.ReactNode }) {
  const { loading, user } = useAuth(),
    router = useRouter();
  useEffect(() => {
    if (!loading && !user) router.replace("/auth");
  }, [user, loading, router]);
  return user ? children : <p className="pad">Opening workspace…</p>;
}
export default function AppShell({ children }: { children: React.ReactNode }) {
  return (
    <AuthProvider>
      <Session>{children}</Session>
    </AuthProvider>
  );
}
export function Account() {
  const { user, logout } = useAuth();
  return (
    <header className="line">
      <Brand />
      <span className="push">{user?.name}</span>
      <button onClick={logout}>
        <LogOut />
        Sign out
      </button>
    </header>
  );
}
