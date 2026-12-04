import { StudioModuleScaffold } from "@/components/studio/studio-module-scaffold";

export default function StoryboardPage() {
  return (
    <StudioModuleScaffold
      title="AI Storyboard"
      subtitle="Plan scene sequences, camera direction, narration timing, and multi-shot continuity."
      apiEndpoint="GET /api/v1/storyboards/status"
      capabilities={[
        "Scene-by-scene shot breakdown backed by LLMProvider",
        "Direct mapping into Remotion composition props",
        "Workspace-scoped project synchronization",
      ]}
    />
  );
}
