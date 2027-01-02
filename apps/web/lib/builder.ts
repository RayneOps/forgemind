import { request } from "./api";
import { download, type Diff } from "./assembly";

export type Impact = {
  candidate?: import("./assembly").Assembly;
  digest?: string;
  changes: Diff;
  affected: string[];
  reuse: string[];
  warnings: string[];
  stale: string[];
};
export type Turn = {
  candidate?: import("./assembly").Assembly;
  digest?: string;
  checks?: string[];
  rationale?: string;
  assumptions?: string[];
  metrics?: { elapsed_ms: number; repair: string };
  id: string;
  key: string;
  text: string;
  mode: string;
  state: string;
  parent: string | null;
  revision: string | null;
  message: string;
  impact?: Impact;
  partial?: boolean;
  comparison?: Diff;
  draft?: string;
};
export type Thread = { parent: string | null; number: number; turns: Turn[] };
export type EventRow = { name: string; state: string; job?: string };
export type Result = {
  message: string;
  events: EventRow[];
  evidence: { trace?: number[]; resistance?: number; count?: number };
};
export type Status = {
  state: string;
  configured: boolean;
  alias: boolean | null;
  key: boolean | null;
  model: string;
  accepted: boolean;
  structured: boolean;
  inference: string;
};
export type Open = (view: string, revision?: string) => void;
export const route = (project: string) =>
  "/projects/" + project + "/conversation";
export const post = <T>(path: string, data: unknown, signal?: AbortSignal) =>
  request<T>(path, { method: "POST", body: JSON.stringify(data), signal });
export const draftKey = (user: string, project: string) =>
  "assembly:" + user + ":" + project;
export async function draftDigest(key: string) {
  const bytes = sessionStorage.getItem(key);
  if (!bytes) return "";
  const digest = await crypto.subtle.digest(
    "SHA-256",
    new TextEncoder().encode(bytes),
  );
  return Array.from(new Uint8Array(digest), (v) =>
    v.toString(16).padStart(2, "0"),
  ).join("");
}
export async function bundle(project: string, sid: string) {
  const res = await fetch(
    (process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000/api") +
      "/projects/" +
      project +
      "/snapshots/" +
      sid +
      "/export",
    {
      headers: {
        Authorization: "Bearer " + localStorage.getItem("forgemind_token"),
      },
    },
  );
  if (!res.ok)
    throw Error(
      "Package unavailable. Recheck permissions and saved artifacts.",
    );
  download(await res.blob(), "project-" + sid.slice(0, 8) + ".zip");
}
