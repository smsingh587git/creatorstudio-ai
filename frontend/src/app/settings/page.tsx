"use client";

import { useQuery } from "@tanstack/react-query";
import { Database, Lock, Server } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { fetchSystemHealth } from "@/lib/api-client";

export default function SettingsPage() {
  const { data: health, isError } = useQuery({
    queryKey: ["system-health"],
    queryFn: fetchSystemHealth,
  });

  return (
    <div className="mx-auto max-w-5xl space-y-6">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight">Settings</h1>
        <p className="mt-1 text-sm text-muted-foreground">
          Workspace configuration, backend infrastructure telemetry, and
          security posture.
        </p>
      </div>

      <div className="grid gap-4 md:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Server className="h-4 w-4 text-primary" />
              Infrastructure Health
            </CardTitle>
            <CardDescription>
              Live check from GET /api/v1/health
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-3 text-sm">
            <div className="flex items-center justify-between rounded-lg border border-border px-3 py-2">
              <span className="flex items-center gap-2 text-muted-foreground">
                <Database className="h-4 w-4" />
                PostgreSQL
              </span>
              <Badge
                variant={
                  isError
                    ? "warning"
                    : health?.checks.postgresql.status === "ok"
                      ? "success"
                      : "destructive"
                }
              >
                {isError
                  ? "Unreachable"
                  : health?.checks.postgresql.status === "ok"
                    ? `Connected (${health.checks.postgresql.latency_ms}ms)`
                    : "Error"}
              </Badge>
            </div>
            <div className="flex items-center justify-between rounded-lg border border-border px-3 py-2">
              <span className="text-muted-foreground">Redis & Celery Broker</span>
              <Badge
                variant={
                  isError
                    ? "warning"
                    : health?.checks.redis.status === "ok"
                      ? "success"
                      : "destructive"
                }
              >
                {isError
                  ? "Unreachable"
                  : health?.checks.redis.status === "ok"
                    ? `Connected (${health.checks.redis.latency_ms}ms)`
                    : "Error"}
              </Badge>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Lock className="h-4 w-4 text-emerald-400" />
              Security Boundaries
            </CardTitle>
            <CardDescription>
              Phase 0 multi-tenant security guarantees
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-2 text-sm text-muted-foreground">
            <p>
              External AI provider API keys are strictly server-side and never
              bundled into browser environment variables or returned in API
              responses.
            </p>
            <p>
              Passwords are hashed with Argon2id, and workspace access is
              enforced per request via bearer JWT + workspace membership checks.
            </p>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
