"use client";

import Link from "next/link";
import { useState, type FormEvent } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { LogIn, Sparkles, Video } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import {
  executeVideoGeneration,
  fetchAIModels,
  fetchGenerationJob,
  fetchRecentAssets,
  fetchRecentProjects,
} from "@/lib/api-client";
import { useStudioStore } from "@/stores/studio-store";

export default function VideoStudioPage() {
  const queryClient = useQueryClient();
  const { activeWorkspaceId, authToken } = useStudioStore();
  const hasSession = Boolean(activeWorkspaceId && authToken);

  const [modelKey, setModelKey] = useState("gemini-omni-1.2-flash");
  const [aspectRatio, setAspectRatio] = useState("16:9");
  const [durationSeconds, setDurationSeconds] = useState("8");
  const [resolution, setResolution] = useState("720p");
  const [firstFrameAssetId, setFirstFrameAssetId] = useState("");
  const [projectId, setProjectId] = useState("");
  const [prompt, setPrompt] = useState("");
  const [activeJobId, setActiveJobId] = useState<string | null>(null);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  const { data: models = [] } = useQuery({
    queryKey: ["ai-models", authToken],
    queryFn: () => fetchAIModels(authToken as string),
    enabled: Boolean(authToken),
  });

  const { data: assets = [] } = useQuery({
    queryKey: ["recent-assets", activeWorkspaceId],
    queryFn: () =>
      fetchRecentAssets(activeWorkspaceId as string, authToken as string),
    enabled: hasSession,
  });

  const { data: projects = [] } = useQuery({
    queryKey: ["recent-projects", activeWorkspaceId],
    queryFn: () =>
      fetchRecentProjects(activeWorkspaceId as string, authToken as string),
    enabled: hasSession,
  });

  const videoModels = models.filter(
    (m) => m.modality === "video" && m.model_key !== "remotion-v4",
  );
  const imageAssets = assets.filter((a) => a.asset_type === "image");

  const { data: activeJob } = useQuery({
    queryKey: ["generation-job", activeJobId],
    queryFn: () =>
      fetchGenerationJob(
        activeJobId as string,
        activeWorkspaceId as string,
        authToken as string,
      ),
    enabled: Boolean(hasSession && activeJobId),
    refetchInterval: (query) => {
      const status = query.state.data?.status;
      if (!status || status === "queued" || status === "running" || status === "pending") {
        return 2500;
      }
      return false;
    },
  });

  const runMutation = useMutation({
    mutationFn: () =>
      executeVideoGeneration(
        {
          model_key: modelKey,
          prompt: prompt.trim(),
          aspect_ratio: aspectRatio,
          duration_seconds: Number(durationSeconds) || 10,
          resolution,
          first_frame_asset_id: firstFrameAssetId || null,
          project_id: projectId || null,
        },
        activeWorkspaceId as string,
        authToken as string,
      ),
    onSuccess: (job) => {
      setErrorMessage(null);
      setActiveJobId(job.id);
      queryClient.invalidateQueries({ queryKey: ["generation-jobs"] });
      queryClient.invalidateQueries({ queryKey: ["recent-assets"] });
    },
    onError: (err: Error) => setErrorMessage(err.message),
  });

  const handleSubmit = (event: FormEvent) => {
    event.preventDefault();
    if (!prompt.trim()) return;
    setErrorMessage(null);
    runMutation.mutate();
  };

  return (
    <div className="mx-auto max-w-6xl space-y-6">
      <div className="flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <div className="flex items-center gap-2.5">
            <h1 className="text-2xl font-semibold tracking-tight">
              Video Studio
            </h1>
            <Badge>Phase 4 Omni Video</Badge>
          </div>
          <p className="mt-1 text-sm text-muted-foreground">
            Generate AI video clips with Gemini Omni 1.2 Flash or stitch multi-scene
            productions using Remotion on the Storyboard page.
          </p>
        </div>
        <div className="flex gap-2">
          <Button variant="outline" size="sm" asChild>
            <Link href="/storyboard">Storyboard MP4 Render</Link>
          </Button>
          <Button variant="outline" size="sm" asChild>
            <Link href="/assets">My Assets</Link>
          </Button>
        </div>
      </div>

      {!hasSession ? (
        <Card>
          <CardContent className="flex flex-col items-center justify-center py-12 text-center">
            <Video className="h-10 w-10 text-cyan-400" />
            <p className="mt-3 text-base font-medium">
              Sign in to generate AI videos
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
        <div className="grid gap-6 lg:grid-cols-5">
          <Card className="lg:col-span-2">
            <CardHeader>
              <CardTitle>Video Prompt</CardTitle>
              <CardDescription>
                Dispatches POST /api/v1/video-generation/execute
              </CardDescription>
            </CardHeader>
            <CardContent>
              <form onSubmit={handleSubmit} className="space-y-4">
                <div className="space-y-1.5">
                  <label className="text-xs font-medium text-muted-foreground">
                    Model
                  </label>
                  <select
                    value={modelKey}
                    onChange={(e) => setModelKey(e.target.value)}
                    className="flex h-9 w-full rounded-lg border border-input bg-background/60 px-3 text-sm text-foreground"
                  >
                    {(videoModels.length > 0
                      ? videoModels
                      : [
                          {
                            id: "fallback",
                            model_key: "gemini-omni-1.2-flash",
                            display_name: "Gemini Omni 1.2 Flash",
                          },
                        ]
                    ).map((m) => (
                      <option key={m.id} value={m.model_key}>
                        {m.display_name} ({m.model_key})
                      </option>
                    ))}
                  </select>
                </div>

                <div className="grid grid-cols-3 gap-2">
                  <div className="space-y-1.5">
                    <label className="text-xs font-medium text-muted-foreground">
                      Aspect
                    </label>
                    <select
                      value={aspectRatio}
                      onChange={(e) => setAspectRatio(e.target.value)}
                      className="flex h-9 w-full rounded-lg border border-input bg-background/60 px-2.5 text-sm text-foreground"
                    >
                      <option value="16:9">16:9</option>
                      <option value="9:16">9:16</option>
                    </select>
                  </div>

                  <div className="space-y-1.5">
                    <label className="text-xs font-medium text-muted-foreground">
                      Resolution
                    </label>
                    <select
                      value={resolution}
                      onChange={(e) => setResolution(e.target.value)}
                      className="flex h-9 w-full rounded-lg border border-input bg-background/60 px-2.5 text-sm text-foreground"
                    >
                      <option value="360p">360p</option>
                      <option value="720p">720p</option>
                      <option value="1080p">1080p</option>
                    </select>
                  </div>

                  <div className="space-y-1.5">
                    <label className="text-xs font-medium text-muted-foreground">
                      Duration
                    </label>
                    <select
                      value={durationSeconds}
                      onChange={(e) => setDurationSeconds(e.target.value)}
                      className="flex h-9 w-full rounded-lg border border-input bg-background/60 px-2.5 text-sm text-foreground"
                    >
                      <option value="5">5s</option>
                      <option value="8">8s</option>
                      <option value="10">10s</option>
                      <option value="15">15s</option>
                    </select>
                  </div>
                </div>

                <div className="space-y-1.5">
                  <label className="text-xs font-medium text-muted-foreground">
                    Starting Frame (optional image asset)
                  </label>
                  <select
                    value={firstFrameAssetId}
                    onChange={(e) => setFirstFrameAssetId(e.target.value)}
                    className="flex h-9 w-full rounded-lg border border-input bg-background/60 px-3 text-sm text-foreground"
                  >
                    <option value="">Text-to-video only</option>
                    {imageAssets.map((a) => (
                      <option key={a.id} value={a.id}>
                        {a.name}
                      </option>
                    ))}
                  </select>
                </div>

                <div className="space-y-1.5">
                  <label className="text-xs font-medium text-muted-foreground">
                    Project
                  </label>
                  <select
                    value={projectId}
                    onChange={(e) => setProjectId(e.target.value)}
                    className="flex h-9 w-full rounded-lg border border-input bg-background/60 px-3 text-sm text-foreground"
                  >
                    <option value="">Workspace Default</option>
                    {projects.map((p) => (
                      <option key={p.id} value={p.id}>
                        {p.name}
                      </option>
                    ))}
                  </select>
                </div>

                <div className="space-y-1.5">
                  <label className="text-xs font-medium text-muted-foreground">
                    Motion Prompt
                  </label>
                  <textarea
                    rows={4}
                    required
                    placeholder="Slow cinematic tracking shot through a neon-lit rain street, reflections on wet asphalt..."
                    value={prompt}
                    onChange={(e) => setPrompt(e.target.value)}
                    className="w-full rounded-lg border border-input bg-background/60 p-3 text-sm text-foreground placeholder:text-muted-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
                  />
                </div>

                {errorMessage && (
                  <div className="rounded-lg border border-amber-500/40 bg-amber-500/10 px-3 py-2 text-xs text-amber-300">
                    {errorMessage}
                  </div>
                )}

                <Button
                  type="submit"
                  className="w-full"
                  disabled={runMutation.isPending || !prompt.trim()}
                >
                  <Sparkles className="h-4 w-4" />
                  {runMutation.isPending ? "Queueing..." : "Generate Video"}
                </Button>
              </form>
            </CardContent>
          </Card>

          <Card className="lg:col-span-3">
            <CardHeader className="flex flex-row items-center justify-between">
              <div>
                <CardTitle>Video Preview</CardTitle>
                <CardDescription>
                  Presigned S3 MP4 playback on job completion
                </CardDescription>
              </div>
              {activeJob && (
                <Badge
                  variant={
                    activeJob.status === "completed"
                      ? "success"
                      : activeJob.status === "failed"
                        ? "destructive"
                        : "warning"
                  }
                >
                  {activeJob.status}
                </Badge>
              )}
            </CardHeader>
            <CardContent>
              {!activeJob ? (
                <div className="flex h-80 items-center justify-center rounded-xl border border-dashed border-border text-xs text-muted-foreground">
                  Generated video clip will play here.
                </div>
              ) : activeJob.status === "failed" ? (
                <div className="rounded-lg border border-destructive/40 bg-destructive/10 p-4 text-xs text-red-300">
                  {activeJob.error_message || "Video generation failed."}
                </div>
              ) : activeJob.download_url ? (
                <div className="space-y-3">
                  <video
                    controls
                    src={activeJob.download_url}
                    className="max-h-[460px] w-full rounded-xl border border-border bg-black"
                  />
                  <Link
                    href="/assets"
                    className="inline-block text-xs font-medium text-primary hover:underline"
                  >
                    Saved to My Assets →
                  </Link>
                </div>
              ) : (
                <div className="flex h-80 items-center justify-center rounded-xl border border-border bg-background/40 text-xs text-muted-foreground">
                  Worker rendering job {activeJob.id} ({activeJob.status})...
                </div>
              )}
            </CardContent>
          </Card>
        </div>
      )}
    </div>
  );
}
