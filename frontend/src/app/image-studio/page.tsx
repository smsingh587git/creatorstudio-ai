"use client";

import Link from "next/link";
import { useState, type FormEvent } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { ImageIcon, LogIn, Sparkles } from "lucide-react";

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
  executeImageGeneration,
  fetchAIModels,
  fetchGenerationJob,
  fetchRecentProjects,
} from "@/lib/api-client";
import { useStudioStore } from "@/stores/studio-store";

export default function ImageStudioPage() {
  const queryClient = useQueryClient();
  const { activeWorkspaceId, authToken } = useStudioStore();
  const hasSession = Boolean(activeWorkspaceId && authToken);

  const [modelKey, setModelKey] = useState("gemini-nano-banana-2.1");
  const [aspectRatio, setAspectRatio] = useState("1:1");
  const [projectId, setProjectId] = useState("");
  const [prompt, setPrompt] = useState("");
  const [activeJobId, setActiveJobId] = useState<string | null>(null);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  const { data: models = [] } = useQuery({
    queryKey: ["ai-models", authToken],
    queryFn: () => fetchAIModels(authToken as string),
    enabled: Boolean(authToken),
  });

  const { data: projects = [] } = useQuery({
    queryKey: ["recent-projects", activeWorkspaceId],
    queryFn: () =>
      fetchRecentProjects(activeWorkspaceId as string, authToken as string),
    enabled: hasSession,
  });

  const imageModels = models.filter((m) => m.modality === "image");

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
        return 1500;
      }
      return false;
    },
  });

  const runMutation = useMutation({
    mutationFn: () =>
      executeImageGeneration(
        {
          model_key: modelKey,
          prompt: prompt.trim(),
          aspect_ratio: aspectRatio,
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
              Image Studio
            </h1>
            <Badge>Phase 2 Async Image</Badge>
          </div>
          <p className="mt-1 text-sm text-muted-foreground">
            Generate studio images asynchronously via Celery and automatically
            save outputs into your workspace S3 asset vault.
          </p>
        </div>
        <div className="flex gap-2">
          <Button variant="outline" size="sm" asChild>
            <Link href="/assets">My Assets</Link>
          </Button>
          <Button variant="outline" size="sm" asChild>
            <Link href="/settings">API Keys</Link>
          </Button>
        </div>
      </div>

      {!hasSession ? (
        <Card>
          <CardContent className="flex flex-col items-center justify-center py-12 text-center">
            <ImageIcon className="h-10 w-10 text-violet-400" />
            <p className="mt-3 text-base font-medium">
              Sign in to generate images
            </p>
            <p className="mt-1 max-w-md text-xs text-muted-foreground">
              Generated images are stored privately in your workspace S3 prefix.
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
              <CardTitle>Image Prompt</CardTitle>
              <CardDescription>
                Dispatches POST /api/v1/image-generation/execute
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
                    {(imageModels.length > 0
                      ? imageModels
                      : [
                          {
                            id: "fallback",
                            model_key: "gemini-nano-banana-2.1",
                            display_name: "Gemini Nano Banana 2.1",
                          },
                        ]
                    ).map((m) => (
                      <option key={m.id} value={m.model_key}>
                        {m.display_name} ({m.model_key})
                      </option>
                    ))}
                  </select>
                </div>

                <div className="grid grid-cols-2 gap-3">
                  <div className="space-y-1.5">
                    <label className="text-xs font-medium text-muted-foreground">
                      Aspect Ratio
                    </label>
                    <select
                      value={aspectRatio}
                      onChange={(e) => setAspectRatio(e.target.value)}
                      className="flex h-9 w-full rounded-lg border border-input bg-background/60 px-3 text-sm text-foreground"
                    >
                      <option value="1:1">1:1 Square</option>
                      <option value="16:9">16:9 Landscape</option>
                      <option value="9:16">9:16 Vertical</option>
                      <option value="4:3">4:3 Standard</option>
                      <option value="3:4">3:4 Portrait</option>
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
                </div>

                <div className="space-y-1.5">
                  <label className="text-xs font-medium text-muted-foreground">
                    Prompt
                  </label>
                  <textarea
                    rows={5}
                    required
                    placeholder="Cinematic editorial studio shot of a matte-black wireless synthesizer on a slate desk, soft rim lighting..."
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
                  {runMutation.isPending ? "Queueing..." : "Generate Image"}
                </Button>
              </form>
            </CardContent>
          </Card>

          <Card className="lg:col-span-3">
            <CardHeader className="flex flex-row items-center justify-between">
              <div>
                <CardTitle>Render Canvas</CardTitle>
                <CardDescription>
                  Presigned S3 asset preview on job completion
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
                  Generated image preview will appear here.
                </div>
              ) : activeJob.status === "failed" ? (
                <div className="rounded-lg border border-destructive/40 bg-destructive/10 p-4 text-xs text-red-300">
                  {activeJob.error_message || "Image generation failed."}
                </div>
              ) : activeJob.download_url ? (
                <div className="space-y-3">
                  {/* eslint-disable-next-line @next/next/no-img-element */}
                  <img
                    src={activeJob.download_url}
                    alt="Generated studio output"
                    className="max-h-[460px] w-full rounded-xl border border-border object-contain bg-black/40"
                  />
                  <div className="flex items-center justify-between text-xs text-muted-foreground">
                    <span>Saved to workspace asset library</span>
                    <Link
                      href="/assets"
                      className="font-medium text-primary hover:underline"
                    >
                      View in My Assets
                    </Link>
                  </div>
                </div>
              ) : (
                <div className="flex h-80 items-center justify-center rounded-xl border border-border bg-background/40 text-xs text-muted-foreground">
                  Worker processing job {activeJob.id} ({activeJob.status})...
                </div>
              )}
            </CardContent>
          </Card>
        </div>
      )}
    </div>
  );
}
