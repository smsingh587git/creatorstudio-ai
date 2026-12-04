"use client";

import { useQuery } from "@tanstack/react-query";
import { Cpu, Lock } from "lucide-react";

import { StudioModuleScaffold } from "@/components/studio/studio-module-scaffold";
import { Badge } from "@/components/ui/badge";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { fetchAIModels, fetchAIProviders } from "@/lib/api-client";
import { useStudioStore } from "@/stores/studio-store";

export default function PlaygroundPage() {
  const authToken = useStudioStore((s) => s.authToken);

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

  return (
    <div className="space-y-6">
      <StudioModuleScaffold
        title="AI Playground"
        subtitle="Unified multi-provider experimentation workspace across LLM, image, video, and audio models."
        apiEndpoint="GET /api/v1/ai-providers/models"
        capabilities={[
          "Multi-vendor provider abstraction layer (BaseAIProvider)",
          "Catalog-backed provider & model registry in PostgreSQL",
          "Zero client-side exposure of provider API keys",
        ]}
      />

      {authToken && (
        <div className="mx-auto max-w-5xl space-y-4">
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
                        ? "Server-side API key required (Phase 2)"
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
