import { StudioModuleScaffold } from "@/components/studio/studio-module-scaffold";

export default function ProjectsPage() {
  return (
    <StudioModuleScaffold
      title="My Projects"
      subtitle="Browse, organize, and manage multi-modal creative productions in your active workspace."
      apiEndpoint="GET /api/v1/projects"
      capabilities={[
        "PostgreSQL workspace-scoped projects table",
        "Role-based access control (Owner, Admin, Editor, Viewer)",
        "Project aspect-ratio and metadata tracking",
      ]}
    />
  );
}
