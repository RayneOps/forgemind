"use client";
import { useParams } from "next/navigation";
import AppShell from "@/components/workspace/AppShell";
import Studio from "@/components/workspace/Studio";
export default function Page() {
  const { projectId } = useParams<{ projectId: string }>();
  return (
    <AppShell>
      <Studio key={projectId} project={projectId} />
    </AppShell>
  );
}
