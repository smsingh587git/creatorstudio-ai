import { StudioModuleScaffold } from "@/components/studio/studio-module-scaffold";

export default function CharactersPage() {
  return (
    <StudioModuleScaffold
      title="Characters"
      subtitle="Manage reusable character identities, visual reference sheets, and voice profiles."
      apiEndpoint="GET /api/v1/characters/status"
      capabilities={[
        "Tenant-isolated character libraries per workspace",
        "Reference image and voice-id linking across projects",
        "Consistent prompt injection hooks for Phase 1+",
      ]}
    />
  );
}
