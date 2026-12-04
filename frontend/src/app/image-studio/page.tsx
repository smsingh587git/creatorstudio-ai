import { StudioModuleScaffold } from "@/components/studio/studio-module-scaffold";

export default function ImageStudioPage() {
  return (
    <StudioModuleScaffold
      title="Image Studio"
      subtitle="Generate concept art, character frames, and high-resolution visual assets via background jobs."
      apiEndpoint="GET /api/v1/image-generation/status"
      capabilities={[
        "ImageGenerationProvider contract with async Celery dispatch",
        "Workspace-isolated S3 object storage key generation",
        "Project-linked asset cataloging and metadata tracking",
      ]}
    />
  );
}
