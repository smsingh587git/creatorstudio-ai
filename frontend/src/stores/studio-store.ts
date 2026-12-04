import { create } from "zustand";
import { persist } from "zustand/middleware";

export interface StudioUser {
  id: string;
  email: string;
  full_name: string;
  is_active: boolean;
  avatar_url: string | null;
}

interface StudioState {
  mobileNavOpen: boolean;
  newProjectOpen: boolean;
  activeWorkspaceId: string | null;
  activeWorkspaceName: string;
  authToken: string | null;
  user: StudioUser | null;
  setMobileNavOpen: (open: boolean) => void;
  setNewProjectOpen: (open: boolean) => void;
  setActiveWorkspace: (workspaceId: string | null, name: string) => void;
  setSession: (
    token: string,
    user: StudioUser,
    workspaceId: string | null,
    workspaceName: string,
  ) => void;
  setAuthToken: (token: string | null) => void;
  signOut: () => void;
}

export const useStudioStore = create<StudioState>()(
  persist(
    (set) => ({
      mobileNavOpen: false,
      newProjectOpen: false,
      activeWorkspaceId: null,
      activeWorkspaceName: "Personal Studio",
      authToken: null,
      user: null,
      setMobileNavOpen: (open) => set({ mobileNavOpen: open }),
      setNewProjectOpen: (open) => set({ newProjectOpen: open }),
      setActiveWorkspace: (workspaceId, name) =>
        set({ activeWorkspaceId: workspaceId, activeWorkspaceName: name }),
      setSession: (token, user, workspaceId, workspaceName) =>
        set({
          authToken: token,
          user,
          activeWorkspaceId: workspaceId,
          activeWorkspaceName: workspaceName,
        }),
      setAuthToken: (token) => set({ authToken: token }),
      signOut: () =>
        set({
          authToken: null,
          user: null,
          activeWorkspaceId: null,
          activeWorkspaceName: "Personal Studio",
        }),
    }),
    {
      name: "creatorstudio-session",
      partialize: (state) => ({
        authToken: state.authToken,
        user: state.user,
        activeWorkspaceId: state.activeWorkspaceId,
        activeWorkspaceName: state.activeWorkspaceName,
      }),
    },
  ),
);
