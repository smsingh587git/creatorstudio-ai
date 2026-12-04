import {
  AudioLines,
  Clapperboard,
  FolderKanban,
  ImageIcon,
  Layers3,
  LayoutDashboard,
  Settings,
  Sparkles,
  Users,
  Video,
  type LucideIcon,
} from "lucide-react";

export interface NavItem {
  label: string;
  href: string;
  icon: LucideIcon;
  section: "core" | "studios" | "library";
}

export const STUDIO_NAV_ITEMS: NavItem[] = [
  {
    label: "Dashboard",
    href: "/",
    icon: LayoutDashboard,
    section: "core",
  },
  {
    label: "AI Playground",
    href: "/playground",
    icon: Sparkles,
    section: "studios",
  },
  {
    label: "Image Studio",
    href: "/image-studio",
    icon: ImageIcon,
    section: "studios",
  },
  {
    label: "Video Studio",
    href: "/video-studio",
    icon: Video,
    section: "studios",
  },
  {
    label: "Audio Studio",
    href: "/audio-studio",
    icon: AudioLines,
    section: "studios",
  },
  {
    label: "AI Storyboard",
    href: "/storyboard",
    icon: Clapperboard,
    section: "studios",
  },
  {
    label: "Characters",
    href: "/characters",
    icon: Users,
    section: "library",
  },
  {
    label: "My Projects",
    href: "/projects",
    icon: FolderKanban,
    section: "library",
  },
  {
    label: "My Assets",
    href: "/assets",
    icon: Layers3,
    section: "library",
  },
  {
    label: "Settings",
    href: "/settings",
    icon: Settings,
    section: "library",
  },
];
