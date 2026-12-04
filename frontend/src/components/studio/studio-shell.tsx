"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  Activity,
  ChevronRight,
  LogIn,
  LogOut,
  Menu,
  Plus,
  Sparkles,
  X,
} from "lucide-react";
import { useState, type ReactNode } from "react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Separator } from "@/components/ui/separator";
import {
  createWorkspace,
  fetchSystemHealth,
  fetchWorkspaces,
} from "@/lib/api-client";
import { cn } from "@/lib/utils";
import { useStudioStore } from "@/stores/studio-store";
import { STUDIO_NAV_ITEMS, type NavItem } from "./navigation";

const SECTION_TITLES: Record<NavItem["section"], string> = {
  core: "Overview",
  studios: "Creative Studios",
  library: "Workspace",
};

function SidebarLinks({ onNavigate }: { onNavigate?: () => void }) {
  const pathname = usePathname();
  const sections: NavItem["section"][] = ["core", "studios", "library"];

  return (
    <nav className="flex-1 space-y-5 overflow-y-auto px-3 py-4">
      {sections.map((section) => {
        const items = STUDIO_NAV_ITEMS.filter((item) => item.section === section);
        return (
          <div key={section} className="space-y-1">
            <p className="px-2.5 pb-1 text-[11px] font-semibold uppercase tracking-wider text-muted-foreground/70">
              {SECTION_TITLES[section]}
            </p>
            {items.map((item) => {
              const Icon = item.icon;
              const isActive =
                item.href === "/"
                  ? pathname === "/"
                  : pathname.startsWith(item.href);
              return (
                <Link
                  key={item.href}
                  href={item.href}
                  onClick={onNavigate}
                  className={cn(
                    "group flex items-center justify-between rounded-lg px-2.5 py-2 text-sm font-medium transition-colors",
                    isActive
                      ? "bg-primary/15 text-foreground ring-1 ring-primary/30"
                      : "text-muted-foreground hover:bg-secondary/70 hover:text-foreground",
                  )}
                >
                  <span className="flex items-center gap-2.5">
                    <Icon
                      className={cn(
                        "h-4 w-4 shrink-0 transition-colors",
                        isActive
                          ? "text-primary"
                          : "text-muted-foreground group-hover:text-foreground",
                      )}
                    />
                    <span>{item.label}</span>
                  </span>
                  {isActive && (
                    <ChevronRight className="h-3.5 w-3.5 text-primary/70" />
                  )}
                </Link>
              );
            })}
          </div>
        );
      })}
    </nav>
  );
}

export function StudioShell({ children }: { children: ReactNode }) {
  const pathname = usePathname();
  const queryClient = useQueryClient();
  const {
    mobileNavOpen,
    setMobileNavOpen,
    setNewProjectOpen,
    activeWorkspaceId,
    activeWorkspaceName,
    authToken,
    user,
    setActiveWorkspace,
    signOut,
  } = useStudioStore();

  const [creatingWs, setCreatingWs] = useState(false);
  const [newWsName, setNewWsName] = useState("");

  const { data: health, isError: healthError } = useQuery({
    queryKey: ["system-health"],
    queryFn: fetchSystemHealth,
    refetchInterval: 60_000,
  });

  const { data: workspaces = [] } = useQuery({
    queryKey: ["workspaces", authToken],
    queryFn: () => fetchWorkspaces(authToken as string),
    enabled: Boolean(authToken),
  });

  const createWsMutation = useMutation({
    mutationFn: () => createWorkspace(newWsName.trim(), authToken as string),
    onSuccess: (created) => {
      queryClient.invalidateQueries({ queryKey: ["workspaces"] });
      setActiveWorkspace(created.id, created.name);
      setNewWsName("");
      setCreatingWs(false);
    },
  });

  if (pathname === "/login" || pathname === "/register") {
    return <>{children}</>;
  }

  const apiHealthy = health?.status === "ok";

  return (
    <div className="flex min-h-screen bg-background text-foreground">
      {/* Desktop Sidebar */}
      <aside className="hidden w-64 shrink-0 flex-col border-r border-border bg-[#0b0c12] lg:flex">
        <div className="flex h-15 items-center gap-2.5 px-4">
          <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-primary/20 text-primary ring-1 ring-primary/40">
            <Sparkles className="h-4 w-4" />
          </div>
          <div>
            <p className="text-sm font-semibold tracking-tight">
              CreatorStudio AI
            </p>
            <p className="text-[11px] text-muted-foreground">
              Phase 1 Studio
            </p>
          </div>
        </div>
        <Separator />
        <SidebarLinks />
        <Separator />
        <div className="space-y-2.5 p-3">
          <div className="rounded-lg border border-border bg-card/60 p-3">
            <div className="flex items-center justify-between">
              <span className="text-xs font-medium text-muted-foreground">
                Workspace
              </span>
              <Badge variant="outline" className="text-[10px]">
                Multi-Tenant
              </Badge>
            </div>
            {authToken && workspaces.length > 0 ? (
              <select
                aria-label="Select active workspace"
                value={activeWorkspaceId ?? ""}
                onChange={(e) => {
                  const selected = workspaces.find(
                    (ws) => ws.id === e.target.value,
                  );
                  if (selected) {
                    setActiveWorkspace(selected.id, selected.name);
                  }
                }}
                className="mt-2 flex h-8 w-full rounded-md border border-input bg-background/70 px-2 text-xs font-medium text-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
              >
                {workspaces.map((ws) => (
                  <option key={ws.id} value={ws.id}>
                    {ws.name} ({ws.role ?? "member"})
                  </option>
                ))}
              </select>
            ) : (
              <p className="mt-1 truncate text-sm font-medium">
                {activeWorkspaceName}
              </p>
            )}

            {authToken && (
              <div className="mt-2">
                {creatingWs ? (
                  <div className="flex gap-1.5">
                    <Input
                      className="h-7 text-xs"
                      placeholder="Workspace name"
                      value={newWsName}
                      onChange={(e) => setNewWsName(e.target.value)}
                    />
                    <Button
                      size="sm"
                      className="h-7 px-2 text-xs"
                      disabled={
                        !newWsName.trim() || createWsMutation.isPending
                      }
                      onClick={() => createWsMutation.mutate()}
                    >
                      Add
                    </Button>
                  </div>
                ) : (
                  <button
                    type="button"
                    onClick={() => setCreatingWs(true)}
                    className="text-[11px] text-primary hover:underline cursor-pointer"
                  >
                    + New workspace
                  </button>
                )}
              </div>
            )}
          </div>

          {user ? (
            <div className="flex items-center justify-between rounded-lg border border-border bg-card/40 px-3 py-2">
              <div className="min-w-0">
                <p className="truncate text-xs font-medium">{user.full_name}</p>
                <p className="truncate text-[11px] text-muted-foreground">
                  {user.email}
                </p>
              </div>
              <Button
                variant="ghost"
                size="icon"
                className="h-7 w-7 shrink-0"
                onClick={() => signOut()}
                title="Sign out"
                aria-label="Sign out"
              >
                <LogOut className="h-3.5 w-3.5" />
              </Button>
            </div>
          ) : (
            <Button variant="secondary" size="sm" className="w-full" asChild>
              <Link href="/login">
                <LogIn className="h-3.5 w-3.5" />
                Sign In / Register
              </Link>
            </Button>
          )}
        </div>
      </aside>

      {/* Mobile Navigation Drawer */}
      {mobileNavOpen && (
        <div className="fixed inset-0 z-50 flex lg:hidden">
          <div
            className="fixed inset-0 bg-black/70 backdrop-blur-xs"
            onClick={() => setMobileNavOpen(false)}
          />
          <aside className="relative z-10 flex w-72 flex-col border-r border-border bg-[#0b0c12]">
            <div className="flex h-15 items-center justify-between px-4">
              <div className="flex items-center gap-2">
                <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-primary/20 text-primary">
                  <Sparkles className="h-4 w-4" />
                </div>
                <span className="text-sm font-semibold">CreatorStudio AI</span>
              </div>
              <Button
                variant="ghost"
                size="icon"
                onClick={() => setMobileNavOpen(false)}
                aria-label="Close navigation"
              >
                <X className="h-4 w-4" />
              </Button>
            </div>
            <Separator />
            <SidebarLinks onNavigate={() => setMobileNavOpen(false)} />
          </aside>
        </div>
      )}

      {/* Main Content Area */}
      <div className="flex min-w-0 flex-1 flex-col">
        <header className="sticky top-0 z-30 flex h-15 items-center justify-between border-b border-border bg-background/85 px-4 backdrop-blur-md sm:px-6">
          <div className="flex items-center gap-3">
            <Button
              variant="ghost"
              size="icon"
              className="lg:hidden"
              onClick={() => setMobileNavOpen(true)}
              aria-label="Open navigation"
            >
              <Menu className="h-5 w-5" />
            </Button>
            <div className="hidden items-center gap-2 sm:flex">
              <span className="text-xs text-muted-foreground">Workspace:</span>
              <Badge variant="secondary">{activeWorkspaceName}</Badge>
            </div>
          </div>

          <div className="flex items-center gap-3">
            <Badge
              variant={
                healthError ? "warning" : apiHealthy ? "success" : "outline"
              }
              className="hidden sm:inline-flex"
            >
              <Activity className="h-3 w-3" />
              {healthError
                ? "API Offline"
                : apiHealthy
                  ? "API & Infra Healthy"
                  : "Checking API..."}
            </Badge>
            {!user && (
              <Button variant="outline" size="sm" asChild>
                <Link href="/login">Sign In</Link>
              </Button>
            )}
            <Button size="sm" onClick={() => setNewProjectOpen(true)}>
              <Plus className="h-4 w-4" />
              New Project
            </Button>
          </div>
        </header>

        <main className="flex-1 p-4 sm:p-6 lg:p-8">{children}</main>
      </div>
    </div>
  );
}
