"use client";

import Link from "next/link";
import { useRef, useState, type ChangeEvent } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  FileAudio,
  FileText,
  FileVideo,
  ImageIcon,
  Layers3,
  LogIn,
  Trash2,
  Upload,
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
  deleteAsset,
  fetchRecentAssets,
  registerAsset,
  requestAssetUploadUrl,
  uploadFileToPresignedUrl,
} from "@/lib/api-client";
import { useStudioStore } from "@/stores/studio-store";

function detectAssetType(mimeType: string): string {
  if (mimeType.startsWith("image/")) return "image";
  if (mimeType.startsWith("video/")) return "video";
  if (mimeType.startsWith("audio/")) return "audio";
  return "document";
}

function formatBytes(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

export default function AssetsPage() {
  const queryClient = useQueryClient();
  const fileInputRef = useRef<HTMLInputElement | null>(null);
  const { activeWorkspaceId, authToken } = useStudioStore();
  const hasSession = Boolean(activeWorkspaceId && authToken);
  const [uploadError, setUploadError] = useState<string | null>(null);

  const { data: assets = [], isLoading } = useQuery({
    queryKey: ["recent-assets", activeWorkspaceId],
    queryFn: () =>
      fetchRecentAssets(activeWorkspaceId as string, authToken as string),
    enabled: hasSession,
  });

  const uploadMutation = useMutation({
    mutationFn: async (file: File) => {
      const wsId = activeWorkspaceId as string;
      const token = authToken as string;
      const mimeType = file.type || "application/octet-stream";
      const assetType = detectAssetType(mimeType);

      const target = await requestAssetUploadUrl(
        {
          filename: file.name,
          asset_type: assetType,
          mime_type: mimeType,
          size_bytes: file.size,
        },
        wsId,
        token,
      );

      await uploadFileToPresignedUrl(target.upload_url, file);

      return registerAsset(
        {
          name: file.name,
          asset_type: assetType,
          mime_type: mimeType,
          storage_key: target.storage_key,
          size_bytes: file.size,
        },
        wsId,
        token,
      );
    },
    onSuccess: () => {
      setUploadError(null);
      queryClient.invalidateQueries({ queryKey: ["recent-assets"] });
    },
    onError: (err: Error) => {
      setUploadError(err.message);
    },
  });

  const deleteMutation = useMutation({
    mutationFn: (assetId: string) =>
      deleteAsset(assetId, activeWorkspaceId as string, authToken as string),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["recent-assets"] });
    },
  });

  const handleFileSelected = (event: ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0];
    if (!file) return;
    setUploadError(null);
    uploadMutation.mutate(file);
    event.target.value = "";
  };

  return (
    <div className="mx-auto max-w-6xl space-y-6">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight">My Assets</h1>
          <p className="mt-1 text-sm text-muted-foreground">
            Direct browser-to-S3 uploads isolated by workspace prefix.
          </p>
        </div>

        {hasSession && (
          <div>
            <input
              ref={fileInputRef}
              type="file"
              className="hidden"
              onChange={handleFileSelected}
            />
            <Button
              disabled={uploadMutation.isPending}
              onClick={() => fileInputRef.current?.click()}
            >
              <Upload className="h-4 w-4" />
              {uploadMutation.isPending ? "Uploading..." : "Upload Asset"}
            </Button>
          </div>
        )}
      </div>

      {uploadError && (
        <div className="rounded-lg border border-destructive/40 bg-destructive/10 px-4 py-2.5 text-xs text-red-300">
          {uploadError}
        </div>
      )}

      {!hasSession ? (
        <Card>
          <CardContent className="flex flex-col items-center justify-center py-12 text-center">
            <Layers3 className="h-10 w-10 text-muted-foreground" />
            <p className="mt-3 text-base font-medium">Sign in to access S3 assets</p>
            <p className="mt-1 max-w-md text-xs text-muted-foreground">
              Uploads use short-lived presigned URLs without exposing S3
              credentials to the browser.
            </p>
            <Button className="mt-4" asChild>
              <Link href="/login">
                <LogIn className="h-4 w-4" />
                Sign In
              </Link>
            </Button>
          </CardContent>
        </Card>
      ) : isLoading ? (
        <p className="text-sm text-muted-foreground">Loading assets...</p>
      ) : assets.length === 0 ? (
        <Card>
          <CardContent className="py-10 text-center">
            <p className="text-sm font-medium">No assets uploaded yet</p>
            <p className="mt-1 text-xs text-muted-foreground">
              Upload an image, audio stem, video clip, or document to store it
              in your workspace S3 vault.
            </p>
          </CardContent>
        </Card>
      ) : (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {assets.map((asset) => (
            <Card key={asset.id} className="overflow-hidden">
              <div className="flex h-36 items-center justify-center border-b border-border bg-background/60">
                {asset.asset_type === "image" && asset.download_url ? (
                  // eslint-disable-next-line @next/next/no-img-element
                  <img
                    src={asset.download_url}
                    alt={asset.name}
                    className="h-full w-full object-cover"
                  />
                ) : asset.asset_type === "image" ? (
                  <ImageIcon className="h-8 w-8 text-violet-400" />
                ) : asset.asset_type === "video" ? (
                  <FileVideo className="h-8 w-8 text-cyan-400" />
                ) : asset.asset_type === "audio" ? (
                  <FileAudio className="h-8 w-8 text-emerald-400" />
                ) : (
                  <FileText className="h-8 w-8 text-muted-foreground" />
                )}
              </div>
              <CardHeader className="pb-3">
                <div className="flex items-start justify-between gap-2">
                  <CardTitle className="truncate text-sm">
                    {asset.name}
                  </CardTitle>
                  <Badge variant="secondary">{asset.asset_type}</Badge>
                </div>
                <CardDescription>
                  {asset.mime_type} · {formatBytes(asset.size_bytes)}
                </CardDescription>
              </CardHeader>
              <CardContent className="flex items-center justify-between pt-0">
                {asset.download_url ? (
                  <a
                    href={asset.download_url}
                    target="_blank"
                    rel="noreferrer"
                    className="text-xs font-medium text-primary hover:underline"
                  >
                    Open file
                  </a>
                ) : (
                  <span className="text-xs text-muted-foreground">Stored</span>
                )}
                <Button
                  variant="ghost"
                  size="icon"
                  aria-label={`Delete ${asset.name}`}
                  onClick={() => deleteMutation.mutate(asset.id)}
                >
                  <Trash2 className="h-4 w-4 text-muted-foreground hover:text-red-400" />
                </Button>
              </CardContent>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}
