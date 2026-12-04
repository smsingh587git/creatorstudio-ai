import { create } from "zustand";

interface StudioState {
  mobileNavOpen: boolean;
  newProjectOpen: boolean;
  activeWorkspaceId: string | null;
  activeWorkspaceName: string;
  authToken: string | null;
  setMobileNavOpen: (open: boolean) => void;
  setNewProjectOpen: (open: boolean) => void;
  setActiveWorkspace: (workspaceId: string | null, name: string) => void;
  setAuthToken: (token: string | null) => void;
}

export const useStudioStore = create<StudioState>((set) => ({
  mobileNavOpen: false,
  newProjectOpen: false,
  activeWorkspaceId: null,
  activeWorkspaceName: "Personal Studio",
  authToken: null,
  setMobileNavOpen: (open) => set({ mobileNavOpen: open }),
  setNewProjectOpen: (open) => set({ newProjectOpen: open }),
  setActiveWorkspace: (workspaceId, name) =>
    set({ activeWorkspaceId: workspaceId, activeWorkspaceName: name }),
  setAuthToken: (token) => set({ authToken: token }),
}));
