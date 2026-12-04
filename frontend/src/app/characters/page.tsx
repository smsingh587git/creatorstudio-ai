"use client";

import Link from "next/link";
import { useState, type FormEvent } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { LogIn, Plus, Trash2, Users } from "lucide-react";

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
  createCharacter,
  deleteCharacter,
  fetchCharacters,
  fetchRecentAssets,
} from "@/lib/api-client";
import { useStudioStore } from "@/stores/studio-store";

export default function CharactersPage() {
  const queryClient = useQueryClient();
  const { activeWorkspaceId, authToken } = useStudioStore();
  const hasSession = Boolean(activeWorkspaceId && authToken);

  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [visualPrompt, setVisualPrompt] = useState("");
  const [voiceName, setVoiceName] = useState("Kore");
  const [referenceAssetId, setReferenceAssetId] = useState("");
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  const { data: characters = [], isLoading } = useQuery({
    queryKey: ["characters", activeWorkspaceId],
    queryFn: () =>
      fetchCharacters(activeWorkspaceId as string, authToken as string),
    enabled: hasSession,
  });

  const { data: assets = [] } = useQuery({
    queryKey: ["recent-assets", activeWorkspaceId],
    queryFn: () =>
      fetchRecentAssets(activeWorkspaceId as string, authToken as string),
    enabled: hasSession,
  });

  const imageAssets = assets.filter((a) => a.asset_type === "image");

  const createMutation = useMutation({
    mutationFn: () =>
      createCharacter(
        {
          name: name.trim(),
          description: description.trim() || undefined,
          visual_prompt: visualPrompt.trim(),
          voice_name: voiceName.trim() || undefined,
          reference_asset_id: referenceAssetId || null,
        },
        activeWorkspaceId as string,
        authToken as string,
      ),
    onSuccess: () => {
      setName("");
      setDescription("");
      setVisualPrompt("");
      setReferenceAssetId("");
      setErrorMessage(null);
      queryClient.invalidateQueries({ queryKey: ["characters"] });
    },
    onError: (err: Error) => setErrorMessage(err.message),
  });

  const deleteMutation = useMutation({
    mutationFn: (id: string) =>
      deleteCharacter(id, activeWorkspaceId as string, authToken as string),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["characters"] });
    },
  });

  const handleSubmit = (event: FormEvent) => {
    event.preventDefault();
    if (!name.trim()) return;
    setErrorMessage(null);
    createMutation.mutate();
  };

  return (
    <div className="mx-auto max-w-6xl space-y-6">
      <div>
        <div className="flex items-center gap-2.5">
          <h1 className="text-2xl font-semibold tracking-tight">Characters</h1>
          <Badge>Phase 3 Identity Vault</Badge>
        </div>
        <p className="mt-1 text-sm text-muted-foreground">
          Define reusable character visual prompts, voice profiles, and
          reference sheets for consistent storyboards and audio generation.
        </p>
      </div>

      {!hasSession ? (
        <Card>
          <CardContent className="flex flex-col items-center justify-center py-12 text-center">
            <Users className="h-10 w-10 text-muted-foreground" />
            <p className="mt-3 text-base font-medium">
              Sign in to manage workspace characters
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
        <div className="grid gap-6 lg:grid-cols-3">
          <Card className="lg:col-span-1">
            <CardHeader>
              <CardTitle>New Character</CardTitle>
              <CardDescription>
                Stored per workspace in PostgreSQL
              </CardDescription>
            </CardHeader>
            <CardContent>
              <form onSubmit={handleSubmit} className="space-y-3.5">
                <div className="space-y-1">
                  <label className="text-xs font-medium text-muted-foreground">
                    Name
                  </label>
                  <Input
                    required
                    placeholder="e.g. Mira Vance"
                    value={name}
                    onChange={(e) => setName(e.target.value)}
                  />
                </div>

                <div className="space-y-1">
                  <label className="text-xs font-medium text-muted-foreground">
                    Role / Bio
                  </label>
                  <Input
                    placeholder="Cyberpunk sound designer"
                    value={description}
                    onChange={(e) => setDescription(e.target.value)}
                  />
                </div>

                <div className="space-y-1">
                  <label className="text-xs font-medium text-muted-foreground">
                    Consistent Visual Prompt
                  </label>
                  <textarea
                    rows={3}
                    placeholder="Young South Asian woman with silver-rimmed glasses, matte olive trench coat..."
                    value={visualPrompt}
                    onChange={(e) => setVisualPrompt(e.target.value)}
                    className="w-full rounded-lg border border-input bg-background/60 p-2.5 text-sm text-foreground placeholder:text-muted-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
                  />
                </div>

                <div className="space-y-1">
                  <label className="text-xs font-medium text-muted-foreground">
                    Voice Profile
                  </label>
                  <Input
                    placeholder="Kore, Puck, Charon, Aoede, or ElevenLabs ID"
                    value={voiceName}
                    onChange={(e) => setVoiceName(e.target.value)}
                  />
                </div>

                <div className="space-y-1">
                  <label className="text-xs font-medium text-muted-foreground">
                    Reference Image (optional)
                  </label>
                  <select
                    value={referenceAssetId}
                    onChange={(e) => setReferenceAssetId(e.target.value)}
                    className="flex h-9 w-full rounded-lg border border-input bg-background/60 px-3 text-sm text-foreground"
                  >
                    <option value="">None</option>
                    {imageAssets.map((asset) => (
                      <option key={asset.id} value={asset.id}>
                        {asset.name}
                      </option>
                    ))}
                  </select>
                </div>

                {errorMessage && (
                  <div className="rounded-lg border border-destructive/40 bg-destructive/10 px-3 py-2 text-xs text-red-300">
                    {errorMessage}
                  </div>
                )}

                <Button
                  type="submit"
                  className="w-full"
                  disabled={createMutation.isPending || !name.trim()}
                >
                  <Plus className="h-4 w-4" />
                  {createMutation.isPending ? "Saving..." : "Create Character"}
                </Button>
              </form>
            </CardContent>
          </Card>

          <div className="space-y-4 lg:col-span-2">
            {isLoading ? (
              <p className="text-sm text-muted-foreground">
                Loading characters...
              </p>
            ) : characters.length === 0 ? (
              <Card>
                <CardContent className="py-12 text-center">
                  <p className="text-sm font-medium">No characters yet</p>
                  <p className="mt-1 text-xs text-muted-foreground">
                    Create a character to reuse their appearance and voice
                    across Storyboard scenes and Audio Studio.
                  </p>
                </CardContent>
              </Card>
            ) : (
              <div className="grid gap-4 sm:grid-cols-2">
                {characters.map((char) => (
                  <Card key={char.id} className="overflow-hidden">
                    {char.reference_image_url && (
                      // eslint-disable-next-line @next/next/no-img-element
                      <img
                        src={char.reference_image_url}
                        alt={char.name}
                        className="h-36 w-full border-b border-border object-cover"
                      />
                    )}
                    <CardHeader className="pb-3">
                      <div className="flex items-start justify-between gap-2">
                        <div>
                          <CardTitle className="text-base">
                            {char.name}
                          </CardTitle>
                          {char.description && (
                            <CardDescription>{char.description}</CardDescription>
                          )}
                        </div>
                        <Button
                          variant="ghost"
                          size="icon"
                          aria-label={`Delete ${char.name}`}
                          onClick={() => deleteMutation.mutate(char.id)}
                        >
                          <Trash2 className="h-4 w-4 text-muted-foreground hover:text-red-400" />
                        </Button>
                      </div>
                    </CardHeader>
                    <CardContent className="space-y-2">
                      {char.voice_name && (
                        <Badge variant="secondary">
                          Voice: {char.voice_name}
                        </Badge>
                      )}
                      {char.visual_prompt && (
                        <p className="line-clamp-3 text-xs text-muted-foreground">
                          {char.visual_prompt}
                        </p>
                      )}
                    </CardContent>
                  </Card>
                ))}
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
