"use client";

import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import {
  Activity,
  AudioLines,
  Clapperboard,
  FolderKanban,
  ImageIcon,
  Layers3,
  Plus,
  Sparkles,
  Video,
} from "lucide-react";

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
  fetchBillingSummary,
  fetchGenerationJobs,
  fetchRecentAssets,
  fetchRecentProjects,
  fetchSystemHealth,
} from "@/lib/api-client";
import { useStudioStore } from "@/stores/studio-store";

const QUICK_SHORTCUTS = [
  {
    title: "Image Studio",
    description: "Text-to-image, style presets, and upscaling contracts",
    href: "/image-studio",
    icon: ImageIcon,
    accent: "text-violet-400 bg-violet-500/10 border-violet-500/20",
  },
  {
    title: "Video Studio",
    description: "Scene generation and Remotion timeline composition",
    href: "/video-studio",
    icon: Video,
    accent: "text-cyan-400 bg-cyan-500/10 border-cyan-500/20",
  },
  {
    title: "Audio Studio",
    description: "Voiceovers, narration sync, and music tracks",
    href: "/audio-studio",
    icon: AudioLines,
    accent: "text-emerald-400 bg-emerald-500/10 border-emerald-500/20",
  },
  {
    title: "AI Storyboard",
    description: "Multi-scene visual continuity and prompt planning",
    href: "/storyboard",
    icon: Clapperboard,
    accent: "text-amber-400 bg-amber-500/10 border-amber-500/20",
  },
];

export function DashboardView() {
  const { setNewProjectOpen, activeWorkspaceId, authToken } = useStudioStore();
  const hasWorkspaceSession = Boolean(activeWorkspaceId && authToken);

  const { data: health, isError: healthError } = useQuery({
    queryKey: ["system-health"],
    queryFn: fetchSystemHealth,
  });

  const { data: projects = [] } = useQuery({
    queryKey: ["recent-projects", activeWorkspaceId],
    queryFn: () =>
      fetchRecentProjects(activeWorkspaceId as string, authToken as string),
    enabled: hasWorkspaceSession,
  });

  const { data: assets = [] } = useQuery({
    queryKey: ["recent-assets", activeWorkspaceId],
    queryFn: () =>
      fetchRecentAssets(activeWorkspaceId as string, authToken as string),
    enabled: hasWorkspaceSession,
  });

  const { data: jobs = [] } = useQuery({
    queryKey: ["generation-jobs", activeWorkspaceId],
    queryFn: () =>
      fetchGenerationJobs(activeWorkspaceId as string, authToken as string),
    enabled: hasWorkspaceSession,
  });

  const { data: billing } = useQuery({
    queryKey: ["billing-summary", activeWorkspaceId],
    queryFn: () =>
      fetchBillingSummary(activeWorkspaceId as string, authToken as string),
    enabled: hasWorkspaceSession,
  });

  return (
    <div className="mx-auto max-w-7xl space-y-8">
      {/* Welcome Section */}
      <section className="relative overflow-hidden rounded-2xl border border-border bg-gradient-to-br from-[#141625] via-card to-[#0c0d14] p-6 sm:p-8">
        <div className="flex flex-col gap-6 lg:flex-row lg:items-center lg:justify-between">
          <div className="max-w-2xl space-y-2.5">
            <div className="flex flex-wrap items-center gap-2">
              <Badge>
                <Sparkles className="h-3 w-3" />
                CreatorStudio AI
              </Badge>
              <Badge
                variant={
                  healthError
                    ? "warning"
                    : health?.status === "ok"
                      ? "success"
                      : "outline"
                }
              >
                {healthError
                  ? "Backend Offline"
                  : health?.status === "ok"
                    ? `PostgreSQL & Redis Connected`
                    : "Connecting to Backend..."}
              </Badge>
              {billing && (
                <Badge variant="secondary">
                  {billing.balance_credits} credits ({billing.plan_tier})
                </Badge>
              )}
            </div>
            <h1 className="text-2xl font-semibold tracking-tight sm:text-3xl">
              Welcome to your AI Creative Studio
            </h1>
            <p className="text-sm leading-relaxed text-muted-foreground">
              Orchestrate multi-modal generation pipelines, character identity
              assets, storyboards, and Remotion video compositions inside an
              isolated workspace environment.
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-3">
            <Button size="lg" onClick={() => setNewProjectOpen(true)}>
              <Plus className="h-4 w-4" />
              New Project
            </Button>
            <Button variant="secondary" size="lg" asChild>
              <Link href="/playground">Open AI Playground</Link>
            </Button>
          </div>
        </div>
      </section>

      {/* Quick AI Generation Shortcuts */}
      <section className="space-y-3">
        <div className="flex items-center justify-between">
          <h2 className="text-sm font-semibold uppercase tracking-wider text-muted-foreground">
            Quick AI Generation Shortcuts
          </h2>
          <span className="text-xs text-muted-foreground">
            Provider-abstracted studios
          </span>
        </div>
        <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
          {QUICK_SHORTCUTS.map((item) => {
            const Icon = item.icon;
            return (
              <Link key={item.href} href={item.href} className="group">
                <Card className="h-full transition-colors hover:border-primary/50 hover:bg-card/90">
                  <CardHeader className="space-y-3">
                    <div
                      className={`inline-flex h-10 w-10 items-center justify-center rounded-lg border ${item.accent}`}
                    >
                      <Icon className="h-5 w-5" />
                    </div>
                    <div className="space-y-1">
                      <CardTitle className="text-base group-hover:text-primary">
                        {item.title}
                      </CardTitle>
                      <CardDescription>{item.description}</CardDescription>
                    </div>
                  </CardHeader>
                </Card>
              </Link>
            );
          })}
        </div>
      </section>

      {/* Recent Projects, Recent Assets, and Generation Activity */}
      <section className="grid gap-6 lg:grid-cols-3">
        {/* Recent Projects */}
        <Card>
          <CardHeader className="flex flex-row items-center justify-between">
            <div>
              <CardTitle className="flex items-center gap-2">
                <FolderKanban className="h-4 w-4 text-primary" />
                Recent Projects
              </CardTitle>
              <CardDescription>Active workspace productions</CardDescription>
            </div>
            <Button variant="ghost" size="sm" asChild>
              <Link href="/projects">View all</Link>
            </Button>
          </CardHeader>
          <CardContent>
            {projects.length === 0 ? (
              <div className="rounded-lg border border-dashed border-border p-5 text-center">
                <p className="text-sm font-medium">No projects yet</p>
                <p className="mt-1 text-xs text-muted-foreground">
                  {hasWorkspaceSession
                    ? "Create your first project to organize scenes and assets."
                    : "Sign in to load or create workspace projects."}
                </p>
              </div>
            ) : (
              <ul className="space-y-2.5">
                {projects.slice(0, 5).map((project) => (
                  <li
                    key={project.id}
                    className="flex items-center justify-between rounded-lg border border-border bg-background/50 px-3 py-2.5"
                  >
                    <div className="min-w-0">
                      <p className="truncate text-sm font-medium">
                        {project.name}
                      </p>
                      <p className="text-xs text-muted-foreground">
                        {project.project_type} · {project.aspect_ratio}
                      </p>
                    </div>
                    <Badge variant="outline">{project.status}</Badge>
                  </li>
                ))}
              </ul>
            )}
          </CardContent>
        </Card>

        {/* Recent Assets */}
        <Card>
          <CardHeader className="flex flex-row items-center justify-between">
            <div>
              <CardTitle className="flex items-center gap-2">
                <Layers3 className="h-4 w-4 text-cyan-400" />
                Recent Assets
              </CardTitle>
              <CardDescription>S3-compatible media storage</CardDescription>
            </div>
            <Button variant="ghost" size="sm" asChild>
              <Link href="/assets">Browse</Link>
            </Button>
          </CardHeader>
          <CardContent>
            {assets.length === 0 ? (
              <div className="rounded-lg border border-dashed border-border p-5 text-center">
                <p className="text-sm font-medium">Asset library empty</p>
                <p className="mt-1 text-xs text-muted-foreground">
                  Generated media and uploaded references will appear here.
                </p>
              </div>
            ) : (
              <ul className="space-y-2.5">
                {assets.slice(0, 5).map((asset) => (
                  <li
                    key={asset.id}
                    className="flex items-center justify-between rounded-lg border border-border bg-background/50 px-3 py-2.5"
                  >
                    <div className="min-w-0">
                      <p className="truncate text-sm font-medium">
                        {asset.name}
                      </p>
                      <p className="text-xs text-muted-foreground">
                        {asset.mime_type}
                      </p>
                    </div>
                    <Badge variant="secondary">{asset.asset_type}</Badge>
                  </li>
                ))}
              </ul>
            )}
          </CardContent>
        </Card>

        {/* Generation Activity */}
        <Card>
          <CardHeader className="flex flex-row items-center justify-between">
            <div>
              <CardTitle className="flex items-center gap-2">
                <Activity className="h-4 w-4 text-emerald-400" />
                Generation Activity
              </CardTitle>
              <CardDescription>Celery asynchronous job queue</CardDescription>
            </div>
            <Badge variant="outline">Phase 0</Badge>
          </CardHeader>
          <CardContent>
            {jobs.length === 0 ? (
              <div className="rounded-lg border border-dashed border-border p-5 text-center">
                <p className="text-sm font-medium">No generation jobs queued</p>
                <p className="mt-1 text-xs text-muted-foreground">
                  Celery workers and job tracking tables are initialized and
                  ready for Phase 1 provider adapters.
                </p>
              </div>
            ) : (
              <ul className="space-y-2.5">
                {jobs.slice(0, 5).map((job) => (
                  <li
                    key={job.id}
                    className="flex items-center justify-between rounded-lg border border-border bg-background/50 px-3 py-2.5"
                  >
                    <span className="text-sm font-medium capitalize">
                      {job.job_type}
                    </span>
                    <Badge variant="outline">{job.status}</Badge>
                  </li>
                ))}
              </ul>
            )}
          </CardContent>
        </Card>
      </section>
    </div>
  );
}
