// API client — all server communication goes through here

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api";

function getToken(): string | null {
  if (typeof window === "undefined") return null;
  return localStorage.getItem("forgemind_token");
}

export async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const token = getToken();
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
    ...(options.headers as Record<string, string>),
  };
  if (token) headers["Authorization"] = `Bearer ${token}`;

  const res = await fetch(`${API_BASE}${path}`, { ...options, headers });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(Array.isArray(err.detail) ? err.detail.map((x:{loc:string[],msg:string})=>x.loc.join('.')+' '+x.msg).join(', ') : err.detail || `HTTP ${res.status}`);
  }
  if (res.status === 204) return undefined as T;
  return res.json();
}

// ─── Auth ────────────────────────────────────────────────────────────────────

export async function register(name: string, email: string, password: string) {
  return request<{ access_token: string; user: User }>("/auth/register", {
    method: "POST",
    body: JSON.stringify({ name, email, password }),
  });
}

export async function login(email: string, password: string) {
  return request<{ access_token: string; user: User }>("/auth/login", {
    method: "POST",
    body: JSON.stringify({ email, password }),
  });
}

export async function getMe() {
  return request<User>("/auth/me");
}

// ─── Projects ────────────────────────────────────────────────────────────────

export async function listProjects() {
  return request<Project[]>("/projects");
}

export async function createProject(data: { title: string; description?: string; domain?: string }) {
  return request<Project>("/projects", { method: "POST", body: JSON.stringify(data) });
}

export async function getProject(id: string) {
  return request<Project>(`/projects/${id}`);
}

export async function updateProject(id: string, data: Partial<Project>) {
  return request<Project>(`/projects/${id}`, { method: "PATCH", body: JSON.stringify(data) });
}

export async function deleteProject(id: string) {
  return request<void>(`/projects/${id}`, { method: "DELETE" });
}

export async function listArtifacts(projectId: string) {
  return request<Artifact[]>(`/projects/${projectId}/artifacts`);
}

export async function listRequirements(projectId: string) {
  return request<Requirement[]>(`/projects/${projectId}/requirements`);
}

export async function addRequirement(projectId: string, data: { req_type: string; text: string; priority: string }) {
  return request<Requirement>(`/projects/${projectId}/requirements`, {
    method: "POST",
    body: JSON.stringify(data),
  });
}

// ─── Engineering ─────────────────────────────────────────────────────────────

export async function listDomains() {
  return request<Domain[]>("/engineering/domains");
}

export async function analyzeControlSystem(projectId: string, spec: ControlSpec) {
  return request<EngineeringJob>(`/engineering/projects/${projectId}/control/analyze`, {
    method: "POST",
    body: JSON.stringify(spec),
  });
}

export async function compileFirmware(projectId: string, spec: FirmwareSpec) {
  return request<EngineeringJob>(`/engineering/projects/${projectId}/firmware/compile`, {
    method: "POST",
    body: JSON.stringify(spec),
  });
}

export async function analyzeCircuit(projectId: string, spec: CircuitSpec) {
  return request<EngineeringJob>(`/engineering/projects/${projectId}/electronics/analyze`, {
    method: "POST",
    body: JSON.stringify(spec),
  });
}

export async function generateCAD(projectId: string, spec: CADSpec) {
  return request<EngineeringJob>(`/engineering/projects/${projectId}/cad/generate`, {
    method: "POST",
    body: JSON.stringify(spec),
  });
}

export async function listJobs(projectId: string) {
  return request<EngineeringJob[]>(`/engineering/projects/${projectId}/jobs`);
}

export async function getJob(jobId: string) {
  return request<EngineeringJob>(`/engineering/jobs/${jobId}`);
}

// ─── Agents ──────────────────────────────────────────────────────────────────

export async function createEngineeringPlan(projectId: string, objective: string, domainHints: string[] = []) {
  return request<AgentTask>(`/agents/projects/${projectId}/plan`, {
    method: "POST",
    body: JSON.stringify({ objective, domain_hints: domainHints }),
  });
}

export async function listAgentTasks(projectId: string) {
  return request<AgentTask[]>(`/agents/projects/${projectId}/tasks`);
}

export async function getAgentTask(taskId: string) {
  return request<AgentTask>(`/agents/tasks/${taskId}`);
}

// ─── Types ───────────────────────────────────────────────────────────────────

export interface User {
  id: string;
  name: string;
  email: string;
  created_at?: string;
}

export interface Project {
  id: string;
  title: string;
  description?: string;
  domain?: string;
  status: string;
  metadata_json?: Record<string, unknown>;
  created_at: string;
  updated_at: string;
  owner_id: string;
}

export interface Artifact {
  id: string;
  name: string;
  artifact_type: string;
  domain: string;
  version: number;
  verification_state: string;
  created_at: string;
}

export interface Requirement {
  id: string;
  req_type: string;
  text: string;
  priority: string;
}

export interface Domain {
  id: string;
  name: string;
  description: string;
  status: string;
  capabilities: string[];
  tools: string[];
}

export interface EngineeringJob {
  id: string;
  project_id: string;
  operation: string;
  domain: string;
  status: string;
  inputs_json?: Record<string, unknown>;
  outputs_json?: Record<string, unknown>;
  logs?: string;
  error_message?: string;
  started_at?: string;
  completed_at?: string;
  created_at: string;
}

export interface AgentTask {
  id: string;
  project_id: string;
  agent_type: string;
  task_description: string;
  status: string;
  inputs_json?: Record<string, unknown>;
  outputs_json?: Record<string, unknown>;
  reasoning?: string;
  created_at: string;
  updated_at: string;
  children?: AgentTask[];
}

export interface ControlSpec {
  numerator: number[];
  denominator: number[];
  t_end?: number;
  dt?: number;
  pid_kp?: number;
  pid_ki?: number;
  pid_kd?: number;
}

export interface FirmwareSpec {
  language: "c" | "cpp";
  board: string;
  description: string;
  peripherals?: string[];
  source_code?: string;
}

export interface CircuitSpec {
  circuit_type: string;
  components: Record<string, unknown>[];
  supply_voltage?: number;
  frequency?: number;
}

export interface CADSpec {
  geometry_type: string;
  units?: string;
  parameters: Record<string, unknown>;
  export_formats?: string[];
}
