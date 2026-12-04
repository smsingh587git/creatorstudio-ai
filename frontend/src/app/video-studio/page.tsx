import { StudioModuleScaffold } from "@/components/studio/studio-module-scaffold";

export default function VideoStudioPage() {
  return (
    <StudioModuleScaffold
      title="Video Studio"
      subtitle="AI video clip generation paired with FFmpeg and Remotion Node.js composition rendering."
      apiEndpoint="GET /api/v1/video-generation/status"
      capabilities={[
        "VideoGenerationProvider adapter interface",
        "Dedicated Remotion Node.js rendering service on port 3100",
        "FFmpeg media processing pipeline inside backend & worker containers",
      ]}
    />
  );
}
