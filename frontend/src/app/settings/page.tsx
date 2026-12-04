"use client";

import Link from "next/link";
import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Coins, Database, KeyRound, Lock, Server, Trash2 } from "lucide-react";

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
  deleteProviderCredential,
  fetchBillingSummary,
  fetchProviderCredentials,
  fetchSystemHealth,
  saveProviderCredential,
} from "@/lib/api-client";
import { useStudioStore } from "@/stores/studio-store";

export default function SettingsPage() {
  const queryClient = useQueryClient();
  const { activeWorkspaceId, authToken } = useStudioStore();
  const hasSession = Boolean(activeWorkspaceId && authToken);

  const [keyInputs, setKeyInputs] = useState<Record<string, string>>({});
  const [vaultError, setVaultError] = useState<string | null>(null);

  const { data: health, isError } = useQuery({
    queryKey: ["system-health"],
    queryFn: fetchSystemHealth,
  });

  const { data: credentials = [] } = useQuery({
    queryKey: ["provider-credentials", activeWorkspaceId],
    queryFn: () =>
      fetchProviderCredentials(activeWorkspaceId as string, authToken as string),
    enabled: hasSession,
  });

  const { data: billing } = useQuery({
    queryKey: ["billing-summary", activeWorkspaceId],
    queryFn: () =>
      fetchBillingSummary(activeWorkspaceId as string, authToken as string),
    enabled: hasSession,
  });

  const saveMutation = useMutation({
    mutationFn: ({ slug, apiKey }: { slug: string; apiKey: string }) =>
      saveProviderCredential(
        slug,
        apiKey,
        activeWorkspaceId as string,
        authToken as string,
      ),
    onSuccess: (_, variables) => {
      setVaultError(null);
      setKeyInputs((prev) => ({ ...prev, [variables.slug]: "" }));
      queryClient.invalidateQueries({ queryKey: ["provider-credentials"] });
    },
    onError: (err: Error) => setVaultError(err.message),
  });

  const deleteMutation = useMutation({
    mutationFn: (slug: string) =>
      deleteProviderCredential(
        slug,
        activeWorkspaceId as string,
        authToken as string,
      ),
    onSuccess: () => {
      setVaultError(null);
      queryClient.invalidateQueries({ queryKey: ["provider-credentials"] });
    },
    onError: (err: Error) => setVaultError(err.message),
  });

  return (
    <div className="mx-auto max-w-5xl space-y-6">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight">Settings</h1>
        <p className="mt-1 text-sm text-muted-foreground">
          Workspace configuration, encrypted AI provider keys, and backend
          infrastructure telemetry.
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
              Server-side Fernet encrypted key vault
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-2 text-sm text-muted-foreground">
            <p>
              External AI provider API keys are encrypted at rest inside
              PostgreSQL using Fernet authenticated encryption and are only
              decrypted inside Celery workers.
            </p>
            <p>
              Browser requests never receive raw keys—only masked hints such as{" "}
              <code className="font-mono text-xs text-foreground">
                AIza...7890
              </code>
              .
            </p>
          </CardContent>
        </Card>
      </div>

      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <KeyRound className="h-4 w-4 text-primary" />
            Workspace AI Provider Key Vault
          </CardTitle>
          <CardDescription>
            Configure API keys per workspace to unlock asynchronous generation
            in AI Playground and Image Studio.
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          {vaultError && (
            <div className="rounded-lg border border-destructive/40 bg-destructive/10 px-3 py-2 text-xs text-red-300">
              {vaultError}
            </div>
          )}

          {!hasSession ? (
            <div className="flex flex-col items-start gap-3 rounded-lg border border-dashed border-border p-4">
              <p className="text-sm text-muted-foreground">
                Sign in with an active workspace Owner or Admin account to
                manage server-side provider credentials.
              </p>
              <Button size="sm" asChild>
                <Link href="/login">Sign In</Link>
              </Button>
            </div>
          ) : (
            <div className="space-y-3">
              {credentials
                .filter((item) => item.requires_api_key)
                .map((item) => (
                  <div
                    key={item.provider_id}
                    className="flex flex-col gap-3 rounded-lg border border-border bg-background/50 p-4 sm:flex-row sm:items-center sm:justify-between"
                  >
                    <div className="space-y-1">
                      <div className="flex items-center gap-2">
                        <span className="text-sm font-medium">
                          {item.provider_name}
                        </span>
                        <Badge
                          variant={item.is_configured ? "success" : "outline"}
                        >
                          {item.is_configured
                            ? `Configured (${item.key_hint ?? "active"})`
                            : "Not Configured"}
                        </Badge>
                      </div>
                      <p className="font-mono text-[11px] text-muted-foreground">
                        slug: {item.provider_slug}
                      </p>
                    </div>

                    <div className="flex w-full items-center gap-2 sm:w-auto">
                      <Input
                        type="password"
                        className="sm:w-64"
                        placeholder="Paste new API key..."
                        value={keyInputs[item.provider_slug] ?? ""}
                        onChange={(e) =>
                          setKeyInputs((prev) => ({
                            ...prev,
                            [item.provider_slug]: e.target.value,
                          }))
                        }
                      />
                      <Button
                        size="sm"
                        disabled={
                          !(keyInputs[item.provider_slug] ?? "").trim() ||
                          saveMutation.isPending
                        }
                        onClick={() =>
                          saveMutation.mutate({
                            slug: item.provider_slug,
                            apiKey: (keyInputs[item.provider_slug] ?? "").trim(),
                          })
                        }
                      >
                        Save
                      </Button>
                      {item.is_configured && (
                        <Button
                          variant="ghost"
                          size="icon"
                          aria-label={`Remove ${item.provider_name} key`}
                          onClick={() =>
                            deleteMutation.mutate(item.provider_slug)
                          }
                        >
                          <Trash2 className="h-4 w-4 text-muted-foreground hover:text-red-400" />
                        </Button>
                      )}
                    </div>
                  </div>
                ))}
            </div>
          )}
        </CardContent>
      </Card>

      {hasSession && billing && (
        <Card>
          <CardHeader className="flex flex-row items-center justify-between">
            <div>
              <CardTitle className="flex items-center gap-2">
                <Coins className="h-4 w-4 text-amber-400" />
                Workspace Plan &amp; Credit Ledger
              </CardTitle>
              <CardDescription>
                Automatic reservation on job dispatch and automatic refund on
                failures
              </CardDescription>
            </div>
            <div className="flex items-center gap-2">
              <Badge variant="outline" className="uppercase">
                {billing.plan_tier}
              </Badge>
              <Badge variant="success">
                {billing.balance_credits} credits available
              </Badge>
            </div>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="flex flex-wrap gap-2">
              {Object.entries(billing.cost_schedule).map(([jobType, cost]) => (
                <Badge key={jobType} variant="secondary">
                  {jobType}: {cost} cr
                </Badge>
              ))}
            </div>

            {billing.recent_entries.length > 0 && (
              <div className="space-y-1.5">
                {billing.recent_entries.slice(0, 8).map((entry) => (
                  <div
                    key={entry.id}
                    className="flex items-center justify-between rounded-lg border border-border bg-background/50 px-3 py-2 text-xs"
                  >
                    <span className="text-muted-foreground">
                      {entry.description}
                    </span>
                    <span
                      className={
                        entry.amount_credits >= 0
                          ? "font-mono text-emerald-400"
                          : "font-mono text-amber-300"
                      }
                    >
                      {entry.amount_credits >= 0
                        ? `+${entry.amount_credits}`
                        : entry.amount_credits}{" "}
                      cr (bal: {entry.balance_after})
                    </span>
                  </div>
                ))}
              </div>
            )}
          </CardContent>
        </Card>
      )}
    </div>
  );
}
