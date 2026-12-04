"use client";

import Link from "next/link";
import { useState, type FormEvent } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Cpu, Lock, LogIn, Send, Sparkles } from "lucide-react";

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
  executeLLMGeneration,
  fetchAIModels,
  fetchAIProviders,
  fetchGenerationJob,
  fetchRecentProjects,
} from "@/lib/api-client";
import { useStudioStore } from "@/stores/studio-store";

export default function PlaygroundPage() {
  const queryClient = useQueryClient();
  const { activeWorkspaceId, authToken } = useStudioStore();
  const hasSession = Boolean(activeWorkspaceId && authToken);

  const [modelKey, setModelKey] = useState("gemini-4-hydrogen");
  const [projectId, setProjectId] = useState("");
  const [systemInstruction, setSystemInstruction] = useState("");
  const [prompt, setPrompt] = useState("");
  const [activeJobId, setActiveJobId] = useState<string | null>(null);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  const { data: providers = [] } = useQuery({
    queryKey: ["ai-providers", authToken],
    queryFn: () => fetchAIProviders(authToken as string),
    enabled: Boolean(authToken),
  });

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

  const llmModels = models.filter((m) => m.modality === "llm");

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
      executeLLMGeneration(
        {
          model_key: modelKey,
          prompt: prompt.trim(),
          system_instruction: systemInstruction.trim() || undefined,
          project_id: projectId || null,
        },
        activeWorkspaceId as string,
        authToken as string,
      ),
    onSuccess: (job) => {
      setErrorMessage(null);
      setActiveJobId(job.id);
      queryClient.invalidateQueries({ queryKey: ["generation-jobs"] });
    },
    onError: (err: Error) => setErrorMessage(err.message),
  });

  const handleSubmit = (event: FormEvent) => {
    event.preventDefault();
    if (!prompt.trim()) return;
    setErrorMessage(null);
    runMutation.mutate();
  };

  const outputText =
    typeof activeJob?.output_payload?.text === "string"
      ? activeJob.output_payload.text
      : null;

  return (
    <div className="mx-auto max-w-6xl space-y-6">
      <div className="flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <div className="flex items-center gap-2.5">
            <h1 className="text-2xl font-semibold tracking-tight">
              AI Playground
            </h1>
            <Badge>Phase 2 Async LLM</Badge>
          </div>
          <p className="mt-1 text-sm text-muted-foreground">
            Run asynchronous LLM prompts through Celery workers using your
            workspace&apos;s encrypted provider keys.
          </p>
        </div>
        <Button variant="outline" size="sm" asChild>
          <Link href="/settings">Configure API Keys</Link>
        </Button>
      </div>

      {!hasSession ? (
        <Card>
          <CardContent className="flex flex-col items-center justify-center py-12 text-center">
            <Sparkles className="h-10 w-10 text-primary" />
            <p className="mt-3 text-base font-medium">
              Sign in to run LLM generations
            </p>
            <p className="mt-1 max-w-md text-xs text-muted-foreground">
              Jobs execute asynchronously via Celery workers and store results
              scoped to your active workspace.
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
              <CardTitle>Prompt Execution</CardTitle>
              <CardDescription>
                Dispatches POST /api/v1/llm/execute to the Celery generation
                queue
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
                      {(llmModels.length > 0
                        ? llmModels
                        : [
                            {
                              id: "fallback",
                              model_key: "gemini-4-hydrogen",
                              display_name: "Gemini 4 Hydrogen",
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
                      Project (optional)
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
                    System Instruction (optional)
                  </label>
                  <Input
                    placeholder="e.g. You are a cinematic storyboard director."
                    value={systemInstruction}
                    onChange={(e) => setSystemInstruction(e.target.value)}
                  />
                </div>

                <div className="space-y-1.5">
                  <label className="text-xs font-medium text-muted-foreground">
                    Prompt
                  </label>
                  <textarea
                    rows={5}
                    required
                    placeholder="Write a 3-scene visual concept for a product launch teaser..."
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
                  <Send className="h-4 w-4" />
                  {runMutation.isPending ? "Queueing..." : "Run Prompt"}
                </Button>
              </form>
            </CardContent>
          </Card>

          <Card className="lg:col-span-2">
            <CardHeader className="flex flex-row items-center justify-between">
              <div>
                <CardTitle>Job Output</CardTitle>
                <CardDescription>Live Celery worker status</CardDescription>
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
                  Submit a prompt to dispatch an asynchronous generation job.
                </p>
              ) : activeJob.status === "failed" ? (
                <div className="rounded-lg border border-destructive/40 bg-destructive/10 p-3 text-xs text-red-300">
                  {activeJob.error_message || "Generation job failed."}
                </div>
              ) : outputText ? (
                <div className="max-h-96 overflow-y-auto whitespace-pre-wrap rounded-lg border border-border bg-background/60 p-3 text-sm leading-relaxed">
                  {outputText}
                </div>
              ) : (
                <p className="text-xs text-muted-foreground">
                  Job <code className="font-mono">{activeJob.id}</code> is{" "}
                  {activeJob.status}...
                </p>
              )}
            </CardContent>
          </Card>
        </div>
      )}

      {authToken && providers.length > 0 && (
        <div className="space-y-3">
          <h2 className="text-sm font-semibold uppercase tracking-wider text-muted-foreground">
            Registered AI Provider Catalog ({providers.length} providers ·{" "}
            {models.length} models)
          </h2>
          <div className="grid gap-4 md:grid-cols-2">
            {providers.map((provider) => {
              const providerModels = models.filter(
                (m) => m.provider_id === provider.id,
              );
              return (
                <Card key={provider.id}>
                  <CardHeader>
                    <div className="flex items-center justify-between">
                      <CardTitle className="flex items-center gap-2 text-base">
                        <Cpu className="h-4 w-4 text-primary" />
                        {provider.name}
                      </CardTitle>
                      <Badge variant="outline">{provider.provider_type}</Badge>
                    </div>
                    <CardDescription className="flex items-center gap-1.5">
                      <Lock className="h-3 w-3" />
                      {provider.requires_api_key
                        ? "Workspace encrypted API key"
                        : "Local container engine"}
                    </CardDescription>
                  </CardHeader>
                  <CardContent className="flex flex-wrap gap-2">
                    {providerModels.map((model) => (
                      <Badge key={model.id} variant="secondary">
                        {model.display_name} ({model.modality})
                      </Badge>
                    ))}
                  </CardContent>
                </Card>
              );
            })}
          </div>
        </div>
      )}
    </div>
  );
}
