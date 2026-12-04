import { StudioModuleScaffold } from "@/components/studio/studio-module-scaffold";

export default function AssetsPage() {
  return (
    <StudioModuleScaffold
      title="My Assets"
      subtitle="Centralized S3-compatible asset vault for images, video clips, audio stems, and renders."
      apiEndpoint="GET /api/v1/assets"
      capabilities={[
        "S3 / MinIO compatible storage abstraction",
        "Strict workspace/project key prefix isolation",
        "Presigned upload URL architecture",
      ]}
    />
  );
}
