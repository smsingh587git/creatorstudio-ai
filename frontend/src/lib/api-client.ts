export const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export interface HealthDependencyCheck {
  status: "ok" | "error";
  latency_ms: number;
  detail?: string;
}

export interface SystemHealthResponse {
  status: "ok" | "degraded";
  service: string;
  version: string;
  environment: string;
  timestamp: string;
  checks: {
    postgresql: HealthDependencyCheck;
    redis: HealthDependencyCheck;
  };
}

export interface ProjectSummary {
  id: string;
  workspace_id: string;
  name: string;
  description: string | null;
  project_type: string;
  status: string;
  aspect_ratio: string;
  updated_at: string;
}

export interface AssetSummary {
  id: string;
  name: string;
  asset_type: string;
  mime_type: string;
  size_bytes: number;
  created_at: string;
}

export interface GenerationJobSummary {
  id: string;
  job_type: string;
  status: string;
  created_at: string;
}

async function apiFetch<T>(
  path: string,
  options: RequestInit & { workspaceId?: string | null; token?: string | null } = {},
): Promise<T> {
  const { workspaceId, token, headers, ...rest } = options;
  const requestHeaders = new Headers(headers);
  requestHeaders.set("Content-Type", "application/json");
  if (workspaceId) {
    requestHeaders.set("X-Workspace-ID", workspaceId);
  }
  if (token) {
    requestHeaders.set("Authorization", `Bearer ${token}`);
  }

  const response = await fetch(`${API_BASE_URL}${path}`, {
    ...rest,
    headers: requestHeaders,
  });

  if (!response.ok) {
    const body = await response.json().catch(() => null);
    const message =
      body?.error?.message ?? `Request failed with status ${response.status}`;
    throw new Error(message);
  }

  return (await response.json()) as T;
}

export async function fetchSystemHealth(): Promise<SystemHealthResponse> {
  return apiFetch<SystemHealthResponse>("/api/v1/health");
}

export async function fetchRecentProjects(
  workspaceId: string,
  token: string,
): Promise<ProjectSummary[]> {
  return apiFetch<ProjectSummary[]>("/api/v1/projects", { workspaceId, token });
}

export async function fetchRecentAssets(
  workspaceId: string,
  token: string,
): Promise<AssetSummary[]> {
  return apiFetch<AssetSummary[]>("/api/v1/assets", { workspaceId, token });
}

export async function fetchGenerationJobs(
  workspaceId: string,
  token: string,
): Promise<GenerationJobSummary[]> {
  return apiFetch<GenerationJobSummary[]>("/api/v1/generation-jobs", {
    workspaceId,
    token,
  });
}

export async function createProject(
  payload: {
    name: string;
    description?: string;
    project_type: string;
    aspect_ratio: string;
  },
  workspaceId: string,
  token: string,
): Promise<ProjectSummary> {
  return apiFetch<ProjectSummary>("/api/v1/projects", {
    method: "POST",
    body: JSON.stringify(payload),
    workspaceId,
    token,
  });
}
