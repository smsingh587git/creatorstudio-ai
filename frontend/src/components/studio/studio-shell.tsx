"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useQuery } from "@tanstack/react-query";
import {
  Activity,
  ChevronRight,
  Menu,
  Plus,
  Sparkles,
  X,
} from "lucide-react";
import type { ReactNode } from "react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Separator } from "@/components/ui/separator";
import { fetchSystemHealth } from "@/lib/api-client";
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
  const {
    mobileNavOpen,
    setMobileNavOpen,
    setNewProjectOpen,
    activeWorkspaceName,
  } = useStudioStore();

  const { data: health, isError: healthError } = useQuery({
    queryKey: ["system-health"],
    queryFn: fetchSystemHealth,
    refetchInterval: 60_000,
  });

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
              Phase 0 Foundation
            </p>
          </div>
        </div>
        <Separator />
        <SidebarLinks />
        <Separator />
        <div className="p-3">
          <div className="rounded-lg border border-border bg-card/60 p-3">
            <div className="flex items-center justify-between">
              <span className="text-xs font-medium text-muted-foreground">
                Workspace
              </span>
              <Badge variant="outline" className="text-[10px]">
                Multi-Tenant
              </Badge>
            </div>
            <p className="mt-1 truncate text-sm font-medium">
              {activeWorkspaceName}
            </p>
          </div>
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
