"use client";

import Link from "next/link";
import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { FolderKanban, LogIn, Plus, Search, Trash2 } from "lucide-react";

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
  deleteProject,
  fetchRecentProjects,
  updateProject,
} from "@/lib/api-client";
import { useStudioStore } from "@/stores/studio-store";

export default function ProjectsPage() {
  const queryClient = useQueryClient();
  const { activeWorkspaceId, authToken, setNewProjectOpen } = useStudioStore();
  const hasSession = Boolean(activeWorkspaceId && authToken);
  const [search, setSearch] = useState("");

  const { data: projects = [], isLoading } = useQuery({
    queryKey: ["recent-projects", activeWorkspaceId],
    queryFn: () =>
      fetchRecentProjects(activeWorkspaceId as string, authToken as string),
    enabled: hasSession,
  });

  const statusMutation = useMutation({
    mutationFn: ({ id, status }: { id: string; status: string }) =>
      updateProject(
        id,
        { status },
        activeWorkspaceId as string,
        authToken as string,
      ),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["recent-projects"] });
    },
  });

  const deleteMutation = useMutation({
    mutationFn: (id: string) =>
      deleteProject(id, activeWorkspaceId as string, authToken as string),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["recent-projects"] });
    },
  });

  const filtered = projects.filter((project) =>
    project.name.toLowerCase().includes(search.toLowerCase()),
  );

  return (
    <div className="mx-auto max-w-6xl space-y-6">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight">My Projects</h1>
          <p className="mt-1 text-sm text-muted-foreground">
            Manage creative productions scoped to your active workspace.
          </p>
        </div>
        <Button onClick={() => setNewProjectOpen(true)}>
          <Plus className="h-4 w-4" />
          New Project
        </Button>
      </div>

      {!hasSession ? (
        <Card>
          <CardContent className="flex flex-col items-center justify-center py-12 text-center">
            <FolderKanban className="h-10 w-10 text-muted-foreground" />
            <p className="mt-3 text-base font-medium">Sign in to view projects</p>
            <p className="mt-1 max-w-md text-xs text-muted-foreground">
              Projects are strictly tenant-isolated per workspace in PostgreSQL.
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
        <>
          <div className="relative max-w-sm">
            <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-muted-foreground" />
            <Input
              className="pl-9"
              placeholder="Search projects..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
            />
          </div>

          {isLoading ? (
            <p className="text-sm text-muted-foreground">Loading projects...</p>
          ) : filtered.length === 0 ? (
            <Card>
              <CardContent className="py-10 text-center">
                <p className="text-sm font-medium">No matching projects</p>
                <p className="mt-1 text-xs text-muted-foreground">
                  Create a new project to start organizing scenes and assets.
                </p>
              </CardContent>
            </Card>
          ) : (
            <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
              {filtered.map((project) => (
                <Card key={project.id} className="flex flex-col justify-between">
                  <CardHeader>
                    <div className="flex items-start justify-between gap-2">
                      <CardTitle className="text-base">{project.name}</CardTitle>
                      <Badge variant="outline">{project.aspect_ratio}</Badge>
                    </div>
                    <CardDescription className="line-clamp-2">
                      {project.description || "No description provided."}
                    </CardDescription>
                  </CardHeader>
                  <CardContent className="flex items-center justify-between gap-2">
                    <select
                      aria-label={`Status for ${project.name}`}
                      value={project.status}
                      onChange={(e) =>
                        statusMutation.mutate({
                          id: project.id,
                          status: e.target.value,
                        })
                      }
                      className="h-8 rounded-md border border-input bg-background/70 px-2 text-xs text-foreground"
                    >
                      <option value="draft">Draft</option>
                      <option value="active">Active</option>
                      <option value="archived">Archived</option>
                    </select>

                    <Button
                      variant="ghost"
                      size="icon"
                      aria-label={`Delete ${project.name}`}
                      onClick={() => deleteMutation.mutate(project.id)}
                    >
                      <Trash2 className="h-4 w-4 text-muted-foreground hover:text-red-400" />
                    </Button>
                  </CardContent>
                </Card>
              ))}
            </div>
          )}
        </>
      )}
    </div>
  );
}
