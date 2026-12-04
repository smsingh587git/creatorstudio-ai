"use client";

import Link from "next/link";
import { useState, type FormEvent } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { AudioLines, LogIn, Sparkles } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import {
  executeAudioGeneration,
  fetchAIModels,
  fetchCharacters,
  fetchGenerationJob,
  fetchRecentProjects,
} from "@/lib/api-client";
import { useStudioStore } from "@/stores/studio-store";

export default function AudioStudioPage() {
  const queryClient = useQueryClient();
  const { activeWorkspaceId, authToken } = useStudioStore();
  const hasSession = Boolean(activeWorkspaceId && authToken);

  const [modelKey, setModelKey] = useState("gemini-3.8-flash-tts");
  const [voice, setVoice] = useState("Kore");
  const [style, setStyle] = useState("");
  const [projectId, setProjectId] = useState("");
  const [prompt, setPrompt] = useState("");
  const [activeJobId, setActiveJobId] = useState<string | null>(null);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  const { data: models = [] } = useQuery({
    queryKey: ["ai-models", authToken],
    queryFn: () => fetchAIModels(authToken as string),
    enabled: Boolean(authToken),
  });

  const { data: characters = [] } = useQuery({
    queryKey: ["characters", activeWorkspaceId],
    queryFn: () =>
      fetchCharacters(activeWorkspaceId as string, authToken as string),
    enabled: hasSession,
  });

  const { data: projects = [] } = useQuery({
    queryKey: ["recent-projects", activeWorkspaceId],
    queryFn: () =>
      fetchRecentProjects(activeWorkspaceId as string, authToken as string),
    enabled: hasSession,
  });

  const audioModels = models.filter((m) => m.modality === "audio");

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
      executeAudioGeneration(
        {
          model_key: modelKey,
          prompt: prompt.trim(),
          voice: voice.trim() || undefined,
          style: style.trim() || undefined,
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
              Audio Studio
            </h1>
            <Badge>Phase 3 TTS & Music</Badge>
          </div>
          <p className="mt-1 text-sm text-muted-foreground">
            Synthesize character voiceovers and soundtrack clips asynchronously
            via Celery and store audio files in S3.
          </p>
        </div>
        <div className="flex gap-2">
          <Button variant="outline" size="sm" asChild>
            <Link href="/characters">Characters</Link>
          </Button>
          <Button variant="outline" size="sm" asChild>
            <Link href="/assets">My Assets</Link>
          </Button>
        </div>
      </div>

      {!hasSession ? (
        <Card>
          <CardContent className="flex flex-col items-center justify-center py-12 text-center">
            <AudioLines className="h-10 w-10 text-emerald-400" />
            <p className="mt-3 text-base font-medium">
              Sign in to generate voiceovers and music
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
          <Card className="lg:col-span-3">
            <CardHeader>
              <CardTitle>Speech & Music Generation</CardTitle>
              <CardDescription>
                Dispatches POST /api/v1/audio-generation/execute
              </CardDescription>
            </CardHeader>
            <CardContent>
              <form onSubmit={handleSubmit} className="space-y-4">
                <div className="grid gap-3 sm:grid-cols-2">
                  <div className="space-y-1.5">
                    <label className="text-xs font-medium text-muted-foreground">
                      Model
                    </label>
                    <select
                      value={modelKey}
                      onChange={(e) => setModelKey(e.target.value)}
                      className="flex h-9 w-full rounded-lg border border-input bg-background/60 px-3 text-sm text-foreground"
                    >
                      {(audioModels.length > 0
                        ? audioModels
                        : [
                            {
                              id: "fallback",
                              model_key: "gemini-3.8-flash-tts",
                              display_name: "Gemini 3.8 Flash TTS",
                            },
                          ]
                      ).map((m) => (
                        <option key={m.id} value={m.model_key}>
                          {m.display_name} ({m.model_key})
                        </option>
                      ))}
                    </select>
                  </div>

                  <div className="space-y-1.5">
                    <label className="text-xs font-medium text-muted-foreground">
                      Character Voice Preset
                    </label>
                    <select
                      defaultValue=""
                      onChange={(e) => {
                        const selected = characters.find(
                          (c) => c.id === e.target.value,
                        );
                        if (selected?.voice_name) {
                          setVoice(selected.voice_name);
                        }
                      }}
                      className="flex h-9 w-full rounded-lg border border-input bg-background/60 px-3 text-sm text-foreground"
                    >
                      <option value="">Custom voice</option>
                      {characters.map((c) => (
                        <option key={c.id} value={c.id}>
                          {c.name} ({c.voice_name || "default"})
                        </option>
                      ))}
                    </select>
                  </div>
                </div>

                <div className="grid gap-3 sm:grid-cols-3">
                  <div className="space-y-1.5">
                    <label className="text-xs font-medium text-muted-foreground">
                      Voice Name / ID
                    </label>
                    <Input
                      placeholder="Kore"
                      value={voice}
                      onChange={(e) => setVoice(e.target.value)}
                    />
                  </div>
                  <div className="space-y-1.5">
                    <label className="text-xs font-medium text-muted-foreground">
                      Style (TTS)
                    </label>
                    <Input
                      placeholder="warm cinematic narrator"
                      value={style}
                      onChange={(e) => setStyle(e.target.value)}
                    />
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
                    Script / Music Prompt
                  </label>
                  <textarea
                    rows={4}
                    required
                    placeholder="Welcome to CreatorStudio AI — where your storyboard turns into cinema."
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
                  disabled={runMutation.isPending || !prompt.trim()}
                >
                  <Sparkles className="h-4 w-4" />
                  {runMutation.isPending ? "Queueing..." : "Generate Audio"}
                </Button>
              </form>
            </CardContent>
          </Card>

          <Card className="lg:col-span-2">
            <CardHeader className="flex flex-row items-center justify-between">
              <div>
                <CardTitle>Audio Playback</CardTitle>
                <CardDescription>Presigned S3 audio output</CardDescription>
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
            <CardContent className="space-y-3">
              {!activeJob ? (
                <p className="text-xs text-muted-foreground">
                  Submit narration text or a music prompt to render audio.
                </p>
              ) : activeJob.status === "failed" ? (
                <div className="rounded-lg border border-destructive/40 bg-destructive/10 p-3 text-xs text-red-300">
                  {activeJob.error_message || "Audio generation failed."}
                </div>
              ) : activeJob.download_url ? (
                <div className="space-y-3">
                  <audio controls src={activeJob.download_url} className="w-full" />
                  <Link
                    href="/assets"
                    className="inline-block text-xs font-medium text-primary hover:underline"
                  >
                    Saved to My Assets →
                  </Link>
                </div>
              ) : (
                <p className="text-xs text-muted-foreground">
                  Worker rendering job {activeJob.id} ({activeJob.status})...
                </p>
              )}
            </CardContent>
          </Card>
        </div>
      )}
    </div>
  );
}
