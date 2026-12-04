import { StudioModuleScaffold } from "@/components/studio/studio-module-scaffold";

export default function PlaygroundPage() {
  return (
    <StudioModuleScaffold
      title="AI Playground"
      subtitle="Unified multi-provider experimentation workspace across LLM, image, video, and audio models."
      apiEndpoint="GET /api/v1/ai-providers/models"
      capabilities={[
        "Multi-vendor provider abstraction layer (BaseAIProvider)",
        "Prompt testing across registered LLM and multimodal providers",
        "Zero client-side exposure of provider API keys",
      ]}
    />
  );
}
