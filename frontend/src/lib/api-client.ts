import { useStudioStore, type StudioUser } from "@/stores/studio-store";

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

export interface TokenResponse {
  access_token: string;
  token_type: string;
  default_workspace_id: string | null;
}

export interface WorkspaceSummary {
  id: string;
  name: string;
  slug: string;
  owner_id: string;
  plan_tier: string;
  is_active: boolean;
  role?: string;
  created_at: string;
}

export interface ProjectSummary {
  id: string;
  workspace_id: string;
  name: string;
  description: string | null;
  project_type: string;
  status: string;
  aspect_ratio: string;
  created_at: string;
  updated_at: string;
}

export interface AssetSummary {
  id: string;
  workspace_id: string;
  project_id: string | null;
  name: string;
  asset_type: string;
  mime_type: string;
  storage_bucket: string;
  storage_key: string;
  size_bytes: number;
  download_url: string | null;
  created_at: string;
}

export interface AssetUploadUrlResponse {
  upload_url: string;
  storage_key: string;
  bucket: string;
  expires_in_seconds: number;
}

export interface GenerationJobSummary {
  id: string;
  workspace_id: string;
  project_id: string | null;
  job_type: string;
  status: string;
  celery_task_id: string | null;
  input_payload: Record<string, unknown>;
  output_payload: Record<string, unknown>;
  error_message: string | null;
  download_url: string | null;
  started_at: string | null;
  completed_at: string | null;
  created_at: string;
}

export interface ProviderCredentialStatusSummary {
  provider_id: string;
  provider_slug: string;
  provider_name: string;
  requires_api_key: boolean;
  is_configured: boolean;
  key_hint: string | null;
  updated_at: string | null;
}

export interface CharacterSummary {
  id: string;
  workspace_id: string;
  reference_asset_id: string | null;
  reference_image_url: string | null;
  name: string;
  description: string | null;
  visual_prompt: string;
  voice_name: string | null;
  created_at: string;
  updated_at: string;
}

export interface StoryboardSceneSummary {
  id: string;
  storyboard_id: string;
  scene_number: number;
  title: string;
  visual_prompt: string;
  narration_text: string | null;
  camera_notes: string | null;
  duration_seconds: number;
  character_id: string | null;
  image_asset_id: string | null;
  audio_asset_id: string | null;
  image_url: string | null;
  audio_url: string | null;
  created_at: string;
}

export interface StoryboardSummary {
  id: string;
  workspace_id: string;
  project_id: string | null;
  title: string;
  concept: string | null;
  aspect_ratio: string;
  status: string;
  scenes: StoryboardSceneSummary[];
  created_at: string;
  updated_at: string;
}

export interface CreditLedgerEntrySummary {
  id: string;
  generation_job_id: string | null;
  entry_type: string;
  amount_credits: number;
  balance_after: number;
  description: string;
  created_at: string;
}

export interface BillingSummary {
  workspace_id: string;
  plan_tier: string;
  balance_credits: number;
  lifetime_granted: number;
  lifetime_spent: number;
  cost_schedule: Record<string, number>;
  recent_entries: CreditLedgerEntrySummary[];
}

export interface WorkflowRunSummary {
  id: string;
  workspace_id: string;
  storyboard_id: string | null;
  name: string;
  workflow_type: string;
  status: string;
  error_message: string | null;
  output_payload: Record<string, unknown>;
  created_at: string;
}

export interface AIProviderSummary {
  id: string;
  slug: string;
  name: string;
  provider_type: string;
  base_url: string | null;
  is_enabled: boolean;
  requires_api_key: boolean;
}

export interface AIModelSummary {
  id: string;
  provider_id: string;
  model_key: string;
  display_name: string;
  modality: string;
  capabilities_json: Record<string, unknown>;
  is_active: boolean;
}

async function apiFetch<T>(
  path: string,
  options: RequestInit & { workspaceId?: string | null; token?: string | null } = {},
): Promise<T> {
  const { workspaceId, token, headers, ...rest } = options;
  const requestHeaders = new Headers(headers);
  if (!requestHeaders.has("Content-Type") && rest.body) {
    requestHeaders.set("Content-Type", "application/json");
  }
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
    if (response.status === 401 && token) {
      useStudioStore.getState().signOut();
    }
    const body = await response.json().catch(() => null);
    const message =
      body?.error?.message ?? `Request failed with status ${response.status}`;
    throw new Error(message);
  }

  if (response.status === 204) {
    return undefined as T;
  }

  return (await response.json()) as T;
}

export async function fetchSystemHealth(): Promise<SystemHealthResponse> {
  return apiFetch<SystemHealthResponse>("/api/v1/health");
}

export async function loginUser(payload: {
  email: string;
  password: string;
}): Promise<TokenResponse> {
  return apiFetch<TokenResponse>("/api/v1/auth/login", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function registerUser(payload: {
  email: string;
  full_name: string;
  password: string;
  workspace_name?: string;
}): Promise<TokenResponse> {
  return apiFetch<TokenResponse>("/api/v1/auth/register", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function fetchCurrentUser(token: string): Promise<StudioUser> {
  return apiFetch<StudioUser>("/api/v1/auth/me", { token });
}

export async function fetchWorkspaces(
  token: string,
): Promise<WorkspaceSummary[]> {
  return apiFetch<WorkspaceSummary[]>("/api/v1/workspaces", { token });
}

export async function createWorkspace(
  name: string,
  token: string,
): Promise<WorkspaceSummary> {
  return apiFetch<WorkspaceSummary>("/api/v1/workspaces", {
    method: "POST",
    body: JSON.stringify({ name }),
    token,
  });
}

export async function fetchRecentProjects(
  workspaceId: string,
  token: string,
): Promise<ProjectSummary[]> {
  return apiFetch<ProjectSummary[]>("/api/v1/projects", { workspaceId, token });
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

export async function updateProject(
  projectId: string,
  payload: {
    name?: string;
    description?: string;
    status?: string;
    aspect_ratio?: string;
  },
  workspaceId: string,
  token: string,
): Promise<ProjectSummary> {
  return apiFetch<ProjectSummary>(`/api/v1/projects/${projectId}`, {
    method: "PATCH",
    body: JSON.stringify(payload),
    workspaceId,
    token,
  });
}

export async function deleteProject(
  projectId: string,
  workspaceId: string,
  token: string,
): Promise<void> {
  return apiFetch<void>(`/api/v1/projects/${projectId}`, {
    method: "DELETE",
    workspaceId,
    token,
  });
}

export async function fetchRecentAssets(
  workspaceId: string,
  token: string,
): Promise<AssetSummary[]> {
  return apiFetch<AssetSummary[]>("/api/v1/assets", { workspaceId, token });
}

export async function requestAssetUploadUrl(
  payload: {
    filename: string;
    asset_type: string;
    mime_type: string;
    size_bytes: number;
    project_id?: string | null;
  },
  workspaceId: string,
  token: string,
): Promise<AssetUploadUrlResponse> {
  return apiFetch<AssetUploadUrlResponse>("/api/v1/assets/upload-url", {
    method: "POST",
    body: JSON.stringify(payload),
    workspaceId,
    token,
  });
}

export async function uploadFileToPresignedUrl(
  uploadUrl: string,
  file: File,
): Promise<void> {
  const response = await fetch(uploadUrl, {
    method: "PUT",
    headers: {
      "Content-Type": file.type || "application/octet-stream",
    },
    body: file,
  });
  if (!response.ok) {
    throw new Error(`Object storage upload failed with status ${response.status}`);
  }
}

export async function registerAsset(
  payload: {
    name: string;
    asset_type: string;
    mime_type: string;
    storage_key: string;
    size_bytes: number;
    project_id?: string | null;
  },
  workspaceId: string,
  token: string,
): Promise<AssetSummary> {
  return apiFetch<AssetSummary>("/api/v1/assets", {
    method: "POST",
    body: JSON.stringify(payload),
    workspaceId,
    token,
  });
}

export async function deleteAsset(
  assetId: string,
  workspaceId: string,
  token: string,
): Promise<void> {
  return apiFetch<void>(`/api/v1/assets/${assetId}`, {
    method: "DELETE",
    workspaceId,
    token,
  });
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

export async function fetchGenerationJob(
  jobId: string,
  workspaceId: string,
  token: string,
): Promise<GenerationJobSummary> {
  return apiFetch<GenerationJobSummary>(`/api/v1/generation-jobs/${jobId}`, {
    workspaceId,
    token,
  });
}

export async function executeLLMGeneration(
  payload: {
    model_key: string;
    prompt: string;
    system_instruction?: string;
    project_id?: string | null;
  },
  workspaceId: string,
  token: string,
): Promise<GenerationJobSummary> {
  return apiFetch<GenerationJobSummary>("/api/v1/llm/execute", {
    method: "POST",
    body: JSON.stringify(payload),
    workspaceId,
    token,
  });
}

export async function executeImageGeneration(
  payload: {
    model_key: string;
    prompt: string;
    aspect_ratio: string;
    project_id?: string | null;
  },
  workspaceId: string,
  token: string,
): Promise<GenerationJobSummary> {
  return apiFetch<GenerationJobSummary>("/api/v1/image-generation/execute", {
    method: "POST",
    body: JSON.stringify(payload),
    workspaceId,
    token,
  });
}

export async function fetchProviderCredentials(
  workspaceId: string,
  token: string,
): Promise<ProviderCredentialStatusSummary[]> {
  return apiFetch<ProviderCredentialStatusSummary[]>(
    "/api/v1/ai-providers/credentials",
    { workspaceId, token },
  );
}

export async function saveProviderCredential(
  providerSlug: string,
  apiKey: string,
  workspaceId: string,
  token: string,
): Promise<ProviderCredentialStatusSummary> {
  return apiFetch<ProviderCredentialStatusSummary>(
    `/api/v1/ai-providers/credentials/${providerSlug}`,
    {
      method: "PUT",
      body: JSON.stringify({ api_key: apiKey }),
      workspaceId,
      token,
    },
  );
}

export async function deleteProviderCredential(
  providerSlug: string,
  workspaceId: string,
  token: string,
): Promise<void> {
  return apiFetch<void>(`/api/v1/ai-providers/credentials/${providerSlug}`, {
    method: "DELETE",
    workspaceId,
    token,
  });
}

export async function executeAudioGeneration(
  payload: {
    model_key: string;
    prompt: string;
    voice?: string;
    style?: string;
    project_id?: string | null;
  },
  workspaceId: string,
  token: string,
): Promise<GenerationJobSummary> {
  return apiFetch<GenerationJobSummary>("/api/v1/audio-generation/execute", {
    method: "POST",
    body: JSON.stringify(payload),
    workspaceId,
    token,
  });
}

export async function fetchCharacters(
  workspaceId: string,
  token: string,
): Promise<CharacterSummary[]> {
  return apiFetch<CharacterSummary[]>("/api/v1/characters", {
    workspaceId,
    token,
  });
}

export async function createCharacter(
  payload: {
    name: string;
    description?: string;
    visual_prompt: string;
    voice_name?: string;
    reference_asset_id?: string | null;
  },
  workspaceId: string,
  token: string,
): Promise<CharacterSummary> {
  return apiFetch<CharacterSummary>("/api/v1/characters", {
    method: "POST",
    body: JSON.stringify(payload),
    workspaceId,
    token,
  });
}

export async function deleteCharacter(
  characterId: string,
  workspaceId: string,
  token: string,
): Promise<void> {
  return apiFetch<void>(`/api/v1/characters/${characterId}`, {
    method: "DELETE",
    workspaceId,
    token,
  });
}

export async function fetchStoryboards(
  workspaceId: string,
  token: string,
): Promise<StoryboardSummary[]> {
  return apiFetch<StoryboardSummary[]>("/api/v1/storyboards", {
    workspaceId,
    token,
  });
}

export async function createStoryboard(
  payload: {
    title: string;
    concept?: string;
    aspect_ratio: string;
    project_id?: string | null;
  },
  workspaceId: string,
  token: string,
): Promise<StoryboardSummary> {
  return apiFetch<StoryboardSummary>("/api/v1/storyboards", {
    method: "POST",
    body: JSON.stringify(payload),
    workspaceId,
    token,
  });
}

export async function deleteStoryboard(
  storyboardId: string,
  workspaceId: string,
  token: string,
): Promise<void> {
  return apiFetch<void>(`/api/v1/storyboards/${storyboardId}`, {
    method: "DELETE",
    workspaceId,
    token,
  });
}

export async function addStoryboardScene(
  storyboardId: string,
  payload: {
    title: string;
    visual_prompt: string;
    narration_text?: string;
    camera_notes?: string;
    duration_seconds: number;
    character_id?: string | null;
  },
  workspaceId: string,
  token: string,
): Promise<StoryboardSceneSummary> {
  return apiFetch<StoryboardSceneSummary>(
    `/api/v1/storyboards/${storyboardId}/scenes`,
    {
      method: "POST",
      body: JSON.stringify(payload),
      workspaceId,
      token,
    },
  );
}

export async function updateStoryboardScene(
  storyboardId: string,
  sceneId: string,
  payload: {
    title?: string;
    visual_prompt?: string;
    narration_text?: string;
    camera_notes?: string;
    duration_seconds?: number;
    character_id?: string | null;
    image_asset_id?: string | null;
    audio_asset_id?: string | null;
  },
  workspaceId: string,
  token: string,
): Promise<StoryboardSceneSummary> {
  return apiFetch<StoryboardSceneSummary>(
    `/api/v1/storyboards/${storyboardId}/scenes/${sceneId}`,
    {
      method: "PATCH",
      body: JSON.stringify(payload),
      workspaceId,
      token,
    },
  );
}

export async function deleteStoryboardScene(
  storyboardId: string,
  sceneId: string,
  workspaceId: string,
  token: string,
): Promise<void> {
  return apiFetch<void>(
    `/api/v1/storyboards/${storyboardId}/scenes/${sceneId}`,
    {
      method: "DELETE",
      workspaceId,
      token,
    },
  );
}

export async function executeVideoGeneration(
  payload: {
    model_key: string;
    prompt: string;
    aspect_ratio: string;
    duration_seconds: number;
    resolution: string;
    first_frame_asset_id?: string | null;
    project_id?: string | null;
  },
  workspaceId: string,
  token: string,
): Promise<GenerationJobSummary> {
  return apiFetch<GenerationJobSummary>("/api/v1/video-generation/execute", {
    method: "POST",
    body: JSON.stringify(payload),
    workspaceId,
    token,
  });
}

export async function executeStoryboardRender(
  payload: {
    storyboard_id: string;
    fps?: number;
  },
  workspaceId: string,
  token: string,
): Promise<GenerationJobSummary> {
  return apiFetch<GenerationJobSummary>("/api/v1/rendering/execute", {
    method: "POST",
    body: JSON.stringify(payload),
    workspaceId,
    token,
  });
}

export async function fetchBillingSummary(
  workspaceId: string,
  token: string,
): Promise<BillingSummary> {
  return apiFetch<BillingSummary>("/api/v1/billing/summary", {
    workspaceId,
    token,
  });
}

export async function launchConceptToStoryboardWorkflow(
  payload: {
    title: string;
    concept: string;
    scene_count: number;
    aspect_ratio: string;
    llm_model_key?: string;
    project_id?: string | null;
  },
  workspaceId: string,
  token: string,
): Promise<WorkflowRunSummary> {
  return apiFetch<WorkflowRunSummary>(
    "/api/v1/workflows/concept-to-storyboard",
    {
      method: "POST",
      body: JSON.stringify(payload),
      workspaceId,
      token,
    },
  );
}

export async function fetchWorkflowRun(
  workflowId: string,
  workspaceId: string,
  token: string,
): Promise<WorkflowRunSummary> {
  return apiFetch<WorkflowRunSummary>(`/api/v1/workflows/${workflowId}`, {
    workspaceId,
    token,
  });
}

export async function fetchAIProviders(
  token: string,
): Promise<AIProviderSummary[]> {
  return apiFetch<AIProviderSummary[]>("/api/v1/ai-providers", { token });
}

export async function fetchAIModels(token: string): Promise<AIModelSummary[]> {
  return apiFetch<AIModelSummary[]>("/api/v1/ai-providers/models", { token });
}
