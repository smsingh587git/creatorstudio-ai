import { StudioModuleScaffold } from "@/components/studio/studio-module-scaffold";

export default function AudioStudioPage() {
  return (
    <StudioModuleScaffold
      title="Audio Studio"
      subtitle="Voiceovers, neural speech synthesis, sound effects, and background music generation."
      apiEndpoint="GET /api/v1/audio-generation/status"
      capabilities={[
        "AudioGenerationProvider interface for TTS and music vendors",
        "Asynchronous Celery job status tracking",
        "S3-compatible audio asset storage",
      ]}
    />
  );
}
