"use client";

import Link from "next/link";
import { useState, type FormEvent } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  AudioLines,
  Clapperboard,
  Film,
  ImageIcon,
  LogIn,
  Plus,
  Trash2,
} from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import {
  addStoryboardScene,
  createStoryboard,
  deleteStoryboard,
  deleteStoryboardScene,
  executeAudioGeneration,
  executeImageGeneration,
  executeStoryboardRender,
  fetchCharacters,
  fetchGenerationJob,
  fetchRecentProjects,
  fetchStoryboards,
  fetchWorkflowRun,
  launchConceptToStoryboardWorkflow,
  updateStoryboardScene,
  type StoryboardSceneSummary,
} from "@/lib/api-client";
import { useStudioModels } from "@/lib/use-preferred-model";
import { useStudioStore } from "@/stores/studio-store";

export default function StoryboardPage() {
  const queryClient = useQueryClient();
  const { activeWorkspaceId, authToken } = useStudioStore();
  const hasSession = Boolean(activeWorkspaceId && authToken);

  const { modelKey: workflowLlmModelKey } = useStudioModels(
    "llm",
    "mock-llm-free",
    activeWorkspaceId,
    authToken,
  );
  const { modelKey: sceneImageModelKey } = useStudioModels(
    "image",
    "pollinations-free-image",
    activeWorkspaceId,
    authToken,
  );
  const { modelKey: sceneAudioModelKey } = useStudioModels(
    "audio",
    "mock-tts-free",
    activeWorkspaceId,
    authToken,
  );

  const [selectedStoryboardId, setSelectedStoryboardId] = useState<string>("");
  const [sbTitle, setSbTitle] = useState("");
  const [sbConcept, setSbConcept] = useState("");
  const [sbProjectId, setSbProjectId] = useState("");
  const [sbAspectRatio, setSbAspectRatio] = useState("16:9");

  const [sceneTitle, setSceneTitle] = useState("");
  const [sceneVisual, setSceneVisual] = useState("");
  const [sceneNarration, setSceneNarration] = useState("");
  const [sceneCharacterId, setSceneCharacterId] = useState("");
  const [sceneDuration, setSceneDuration] = useState("4");
  const [renderJobId, setRenderJobId] = useState<string | null>(null);
  const [workflowId, setWorkflowId] = useState<string | null>(null);
  const [actionError, setActionError] = useState<string | null>(null);

  const { data: storyboards = [], isLoading } = useQuery({
    queryKey: ["storyboards", activeWorkspaceId],
    queryFn: () =>
      fetchStoryboards(activeWorkspaceId as string, authToken as string),
    enabled: hasSession,
  });

  const { data: projects = [] } = useQuery({
    queryKey: ["recent-projects", activeWorkspaceId],
    queryFn: () =>
      fetchRecentProjects(activeWorkspaceId as string, authToken as string),
    enabled: hasSession,
  });

  const { data: characters = [] } = useQuery({
    queryKey: ["characters", activeWorkspaceId],
    queryFn: () =>
      fetchCharacters(activeWorkspaceId as string, authToken as string),
    enabled: hasSession,
  });

  const activeStoryboard =
    storyboards.find((s) => s.id === selectedStoryboardId) ??
    storyboards[0] ??
    null;

  const { data: renderJob } = useQuery({
    queryKey: ["generation-job", renderJobId],
    queryFn: () =>
      fetchGenerationJob(
        renderJobId as string,
        activeWorkspaceId as string,
        authToken as string,
      ),
    enabled: Boolean(hasSession && renderJobId),
    refetchInterval: (query) => {
      const status = query.state.data?.status;
      if (!status || status === "queued" || status === "running" || status === "pending") {
        return 2000;
      }
      return false;
    },
  });

  const renderStoryboardMutation = useMutation({
    mutationFn: () =>
      executeStoryboardRender(
        { storyboard_id: activeStoryboard!.id, fps: 30 },
        activeWorkspaceId as string,
        authToken as string,
      ),
    onSuccess: (job) => {
      setActionError(null);
      setRenderJobId(job.id);
      queryClient.invalidateQueries({ queryKey: ["generation-jobs"] });
    },
    onError: (err: Error) => setActionError(err.message),
  });

  const { data: activeWorkflow } = useQuery({
    queryKey: ["workflow-run", workflowId],
    queryFn: async () => {
      const wf = await fetchWorkflowRun(
        workflowId as string,
        activeWorkspaceId as string,
        authToken as string,
      );
      if (wf.status === "completed" && wf.storyboard_id) {
        setSelectedStoryboardId(wf.storyboard_id);
        queryClient.invalidateQueries({ queryKey: ["storyboards"] });
      }
      return wf;
    },
    enabled: Boolean(hasSession && workflowId),
    refetchInterval: (query) => {
      const status = query.state.data?.status;
      if (!status || status === "queued" || status === "running") {
        return 1500;
      }
      return false;
    },
  });

  const conceptWorkflowMutation = useMutation({
    mutationFn: () =>
      launchConceptToStoryboardWorkflow(
        {
          title: sbTitle.trim(),
          concept: sbConcept.trim(),
          scene_count: 3,
          aspect_ratio: sbAspectRatio,
          llm_model_key: workflowLlmModelKey,
          project_id: sbProjectId || null,
        },
        activeWorkspaceId as string,
        authToken as string,
      ),
    onSuccess: (wf) => {
      setActionError(null);
      setWorkflowId(wf.id);
    },
    onError: (err: Error) => setActionError(err.message),
  });

  const createSbMutation = useMutation({
    mutationFn: () =>
      createStoryboard(
        {
          title: sbTitle.trim(),
          concept: sbConcept.trim() || undefined,
          aspect_ratio: sbAspectRatio,
          project_id: sbProjectId || null,
        },
        activeWorkspaceId as string,
        authToken as string,
      ),
    onSuccess: (created) => {
      setSbTitle("");
      setSbConcept("");
      setSelectedStoryboardId(created.id);
      setActionError(null);
      queryClient.invalidateQueries({ queryKey: ["storyboards"] });
    },
    onError: (err: Error) => setActionError(err.message),
  });

  const deleteSbMutation = useMutation({
    mutationFn: (id: string) =>
      deleteStoryboard(id, activeWorkspaceId as string, authToken as string),
    onSuccess: () => {
      setSelectedStoryboardId("");
      queryClient.invalidateQueries({ queryKey: ["storyboards"] });
    },
  });

  const addSceneMutation = useMutation({
    mutationFn: () =>
      addStoryboardScene(
        activeStoryboard!.id,
        {
          title: sceneTitle.trim(),
          visual_prompt: sceneVisual.trim(),
          narration_text: sceneNarration.trim() || undefined,
          duration_seconds: Number(sceneDuration) || 4,
          character_id: sceneCharacterId || null,
        },
        activeWorkspaceId as string,
        authToken as string,
      ),
    onSuccess: () => {
      setSceneTitle("");
      setSceneVisual("");
      setSceneNarration("");
      setActionError(null);
      queryClient.invalidateQueries({ queryKey: ["storyboards"] });
    },
    onError: (err: Error) => setActionError(err.message),
  });

  const deleteSceneMutation = useMutation({
    mutationFn: ({
      storyboardId,
      sceneId,
    }: {
      storyboardId: string;
      sceneId: string;
    }) =>
      deleteStoryboardScene(
        storyboardId,
        sceneId,
        activeWorkspaceId as string,
        authToken as string,
      ),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["storyboards"] });
    },
  });

  const waitForAssetAndLink = async (
    jobId: string,
    storyboardId: string,
    sceneId: string,
    kind: "image" | "audio",
  ) => {
    const wsId = activeWorkspaceId as string;
    const token = authToken as string;
    for (let i = 0; i < 30; i += 1) {
      await new Promise((r) => setTimeout(r, 1500));
      const job = await fetchGenerationJob(jobId, wsId, token);
      if (job.status === "completed" && typeof job.output_payload?.asset_id === "string") {
        await updateStoryboardScene(
          storyboardId,
          sceneId,
          kind === "image"
            ? { image_asset_id: job.output_payload.asset_id }
            : { audio_asset_id: job.output_payload.asset_id },
          wsId,
          token,
        );
        queryClient.invalidateQueries({ queryKey: ["storyboards"] });
        return;
      }
      if (job.status === "failed") {
        throw new Error(job.error_message || "Scene generation failed");
      }
    }
  };

  const generateSceneMediaMutation = useMutation({
    mutationFn: async ({
      scene,
      kind,
    }: {
      scene: StoryboardSceneSummary;
      kind: "image" | "audio";
    }) => {
      const wsId = activeWorkspaceId as string;
      const token = authToken as string;
      const char = characters.find((c) => c.id === scene.character_id);

      if (kind === "image") {
        const combinedPrompt = [char?.visual_prompt, scene.visual_prompt]
          .filter(Boolean)
          .join(". ");
        const job = await executeImageGeneration(
          {
            model_key: sceneImageModelKey,
            prompt: combinedPrompt || scene.title,
            aspect_ratio: activeStoryboard?.aspect_ratio || "16:9",
            project_id: activeStoryboard?.project_id || null,
          },
          wsId,
          token,
        );
        await waitForAssetAndLink(job.id, scene.storyboard_id, scene.id, "image");
      } else {
        const job = await executeAudioGeneration(
          {
            model_key: sceneAudioModelKey,
            prompt: scene.narration_text || scene.title,
            voice: char?.voice_name || "Kore",
            project_id: activeStoryboard?.project_id || null,
          },
          wsId,
          token,
        );
        await waitForAssetAndLink(job.id, scene.storyboard_id, scene.id, "audio");
      }
    },
    onError: (err: Error) => setActionError(err.message),
  });

  const handleCreateSb = (event: FormEvent) => {
    event.preventDefault();
    if (!sbTitle.trim()) return;
    setActionError(null);
    createSbMutation.mutate();
  };

  const handleAddScene = (event: FormEvent) => {
    event.preventDefault();
    if (!activeStoryboard || !sceneTitle.trim()) return;
    setActionError(null);
    addSceneMutation.mutate();
  };

  return (
    <div className="mx-auto max-w-6xl space-y-6">
      <div>
        <div className="flex items-center gap-2.5">
          <h1 className="text-2xl font-semibold tracking-tight">
            AI Storyboard
          </h1>
          <Badge>Phase 3 Scene Sequencer</Badge>
        </div>
        <p className="mt-1 text-sm text-muted-foreground">
          Organize ordered shots, assign Characters, and trigger scene image or
          voiceover generation backed by PostgreSQL and Celery.
        </p>
      </div>

      {actionError && (
        <div className="rounded-lg border border-amber-500/40 bg-amber-500/10 px-4 py-2.5 text-xs text-amber-300">
          {actionError}
        </div>
      )}

      {!hasSession ? (
        <Card>
          <CardContent className="flex flex-col items-center justify-center py-12 text-center">
            <Clapperboard className="h-10 w-10 text-amber-400" />
            <p className="mt-3 text-base font-medium">
              Sign in to build storyboards
            </p>
            <Button className="mt-4" asChild>
              <Link href="/login">
                <LogIn className="h-4 w-4" />
                Sign In
              </Link>
            </Button>
          </CardContent>
        </Card>
      ) : (
        <div className="grid gap-6 lg:grid-cols-3">
          <div className="space-y-4">
            <Card>
              <CardHeader>
                <CardTitle>New Storyboard</CardTitle>
              </CardHeader>
              <CardContent>
                <form onSubmit={handleCreateSb} className="space-y-3">
                  <Input
                    required
                    placeholder="Storyboard title"
                    value={sbTitle}
                    onChange={(e) => setSbTitle(e.target.value)}
                  />
                  <Input
                    placeholder="Concept / logline (optional)"
                    value={sbConcept}
                    onChange={(e) => setSbConcept(e.target.value)}
                  />
                  <div className="grid grid-cols-2 gap-2">
                    <select
                      value={sbAspectRatio}
                      onChange={(e) => setSbAspectRatio(e.target.value)}
                      className="flex h-9 w-full rounded-lg border border-input bg-background/60 px-2.5 text-sm text-foreground"
                    >
                      <option value="16:9">16:9</option>
                      <option value="9:16">9:16</option>
                      <option value="1:1">1:1</option>
                    </select>
                    <select
                      value={sbProjectId}
                      onChange={(e) => setSbProjectId(e.target.value)}
                      className="flex h-9 w-full rounded-lg border border-input bg-background/60 px-2.5 text-sm text-foreground"
                    >
                      <option value="">No project</option>
                      {projects.map((p) => (
                        <option key={p.id} value={p.id}>
                          {p.name}
                        </option>
                      ))}
                    </select>
                  </div>
                  <Button
                    type="submit"
                    className="w-full"
                    disabled={createSbMutation.isPending || !sbTitle.trim()}
                  >
                    <Plus className="h-4 w-4" />
                    Create Storyboard
                  </Button>
                  <Button
                    type="button"
                    variant="secondary"
                    className="w-full"
                    disabled={
                      conceptWorkflowMutation.isPending ||
                      !sbTitle.trim() ||
                      sbConcept.trim().length < 5
                    }
                    onClick={() => conceptWorkflowMutation.mutate()}
                  >
                    Generate 3 Scenes via AI Workflow
                  </Button>
                  {activeWorkflow && (
                    <p className="text-[11px] text-muted-foreground">
                      Workflow status:{" "}
                      <span className="font-medium text-foreground">
                        {activeWorkflow.status}
                      </span>
                      {activeWorkflow.error_message
                        ? ` — ${activeWorkflow.error_message}`
                        : ""}
                    </p>
                  )}
                </form>
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle>Storyboards</CardTitle>
              </CardHeader>
              <CardContent className="space-y-2">
                {isLoading ? (
                  <p className="text-xs text-muted-foreground">Loading...</p>
                ) : storyboards.length === 0 ? (
                  <p className="text-xs text-muted-foreground">
                    Create your first storyboard above.
                  </p>
                ) : (
                  storyboards.map((sb) => (
                    <div
                      key={sb.id}
                      className={`flex items-center justify-between rounded-lg border px-3 py-2 text-sm ${
                        activeStoryboard?.id === sb.id
                          ? "border-primary/50 bg-primary/10"
                          : "border-border bg-background/40"
                      }`}
                    >
                      <button
                        type="button"
                        onClick={() => setSelectedStoryboardId(sb.id)}
                        className="flex-1 text-left cursor-pointer"
                      >
                        <p className="font-medium">{sb.title}</p>
                        <p className="text-xs text-muted-foreground">
                          {sb.scenes.length} scenes · {sb.aspect_ratio}
                        </p>
                      </button>
                      <Button
                        variant="ghost"
                        size="icon"
                        onClick={() => deleteSbMutation.mutate(sb.id)}
                      >
                        <Trash2 className="h-4 w-4 text-muted-foreground hover:text-red-400" />
                      </Button>
                    </div>
                  ))
                )}
              </CardContent>
            </Card>
          </div>

          <div className="space-y-6 lg:col-span-2">
            {!activeStoryboard ? (
              <Card>
                <CardContent className="py-12 text-center text-sm text-muted-foreground">
                  Select or create a storyboard to start adding scenes.
                </CardContent>
              </Card>
            ) : (
              <>
                <Card>
                  <CardHeader className="flex flex-row items-center justify-between gap-2">
                    <CardTitle>
                      Add Scene to &ldquo;{activeStoryboard.title}&rdquo;
                    </CardTitle>
                    <Button
                      size="sm"
                      disabled={
                        activeStoryboard.scenes.length === 0 ||
                        renderStoryboardMutation.isPending
                      }
                      onClick={() => renderStoryboardMutation.mutate()}
                    >
                      <Film className="h-4 w-4" />
                      {renderStoryboardMutation.isPending
                        ? "Queueing..."
                        : "Render MP4 (Remotion)"}
                    </Button>
                  </CardHeader>
                  <CardContent>
                    <form onSubmit={handleAddScene} className="space-y-3">
                      <div className="grid gap-3 sm:grid-cols-3">
                        <Input
                          required
                          placeholder="Scene title"
                          value={sceneTitle}
                          onChange={(e) => setSceneTitle(e.target.value)}
                          className="sm:col-span-2"
                        />
                        <Input
                          type="number"
                          step="0.5"
                          min="0.5"
                          placeholder="Seconds"
                          value={sceneDuration}
                          onChange={(e) => setSceneDuration(e.target.value)}
                        />
                      </div>

                      <div className="grid gap-3 sm:grid-cols-2">
                        <textarea
                          rows={2}
                          placeholder="Visual shot description..."
                          value={sceneVisual}
                          onChange={(e) => setSceneVisual(e.target.value)}
                          className="w-full rounded-lg border border-input bg-background/60 p-2.5 text-sm text-foreground placeholder:text-muted-foreground"
                        />
                        <textarea
                          rows={2}
                          placeholder="Narration / dialogue script..."
                          value={sceneNarration}
                          onChange={(e) => setSceneNarration(e.target.value)}
                          className="w-full rounded-lg border border-input bg-background/60 p-2.5 text-sm text-foreground placeholder:text-muted-foreground"
                        />
                      </div>

                      <div className="flex flex-wrap items-center gap-3">
                        <select
                          value={sceneCharacterId}
                          onChange={(e) => setSceneCharacterId(e.target.value)}
                          className="flex h-9 rounded-lg border border-input bg-background/60 px-3 text-sm text-foreground"
                        >
                          <option value="">No character assigned</option>
                          {characters.map((c) => (
                            <option key={c.id} value={c.id}>
                              {c.name}
                            </option>
                          ))}
                        </select>
                        <Button
                          type="submit"
                          disabled={
                            addSceneMutation.isPending || !sceneTitle.trim()
                          }
                        >
                          <Plus className="h-4 w-4" />
                          Add Scene
                        </Button>
                      </div>
                    </form>
                  </CardContent>
                </Card>

                {renderJob && (
                  <Card>
                    <CardHeader className="flex flex-row items-center justify-between pb-3">
                      <CardTitle className="text-base">
                        Remotion Storyboard Render
                      </CardTitle>
                      <Badge
                        variant={
                          renderJob.status === "completed"
                            ? "success"
                            : renderJob.status === "failed"
                              ? "destructive"
                              : "warning"
                        }
                      >
                        {renderJob.status}
                      </Badge>
                    </CardHeader>
                    <CardContent>
                      {renderJob.status === "failed" ? (
                        <p className="text-xs text-red-300">
                          {renderJob.error_message || "Storyboard render failed."}
                        </p>
                      ) : renderJob.download_url ? (
                        <div className="space-y-2">
                          <video
                            controls
                            src={renderJob.download_url}
                            className="max-h-80 w-full rounded-lg border border-border bg-black"
                          />
                          <Link
                            href="/assets"
                            className="inline-block text-xs font-medium text-primary hover:underline"
                          >
                            Saved MP4 in My Assets →
                          </Link>
                        </div>
                      ) : (
                        <p className="text-xs text-muted-foreground">
                          Rendering MP4 via Remotion service ({renderJob.status})...
                        </p>
                      )}
                    </CardContent>
                  </Card>
                )}

                <div className="space-y-4">
                  {activeStoryboard.scenes.map((scene) => (
                    <Card key={scene.id}>
                      <CardHeader className="flex flex-row items-start justify-between pb-3">
                        <div>
                          <div className="flex items-center gap-2">
                            <Badge variant="outline">
                              Scene {scene.scene_number}
                            </Badge>
                            <CardTitle className="text-base">
                              {scene.title}
                            </CardTitle>
                            <Badge variant="secondary">
                              {scene.duration_seconds}s
                            </Badge>
                          </div>
                        </div>
                        <Button
                          variant="ghost"
                          size="icon"
                          onClick={() =>
                            deleteSceneMutation.mutate({
                              storyboardId: activeStoryboard.id,
                              sceneId: scene.id,
                            })
                          }
                        >
                          <Trash2 className="h-4 w-4 text-muted-foreground hover:text-red-400" />
                        </Button>
                      </CardHeader>
                      <CardContent className="space-y-3">
                        <div className="grid gap-3 md:grid-cols-2">
                          <div className="space-y-1 text-xs">
                            <p className="font-medium text-muted-foreground">
                              Visual Prompt
                            </p>
                            <p className="text-foreground">
                              {scene.visual_prompt || "—"}
                            </p>
                          </div>
                          <div className="space-y-1 text-xs">
                            <p className="font-medium text-muted-foreground">
                              Narration
                            </p>
                            <p className="text-foreground">
                              {scene.narration_text || "—"}
                            </p>
                          </div>
                        </div>

                        {scene.image_url && (
                          // eslint-disable-next-line @next/next/no-img-element
                          <img
                            src={scene.image_url}
                            alt={scene.title}
                            className="max-h-56 w-full rounded-lg border border-border object-cover"
                          />
                        )}
                        {scene.audio_url && (
                          <audio controls src={scene.audio_url} className="w-full" />
                        )}

                        <div className="flex flex-wrap gap-2">
                          <Button
                            size="sm"
                            variant="secondary"
                            disabled={generateSceneMediaMutation.isPending}
                            onClick={() =>
                              generateSceneMediaMutation.mutate({
                                scene,
                                kind: "image",
                              })
                            }
                          >
                            <ImageIcon className="h-3.5 w-3.5" />
                            Generate Scene Image
                          </Button>
                          <Button
                            size="sm"
                            variant="secondary"
                            disabled={generateSceneMediaMutation.isPending}
                            onClick={() =>
                              generateSceneMediaMutation.mutate({
                                scene,
                                kind: "audio",
                              })
                            }
                          >
                            <AudioLines className="h-3.5 w-3.5" />
                            Generate Scene Voiceover
                          </Button>
                        </div>
                      </CardContent>
                    </Card>
                  ))}
                </div>
              </>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
