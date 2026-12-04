import type { Metadata } from "next";
import { JetBrains_Mono, Plus_Jakarta_Sans } from "next/font/google";
import type { ReactNode } from "react";

import { QueryProvider } from "@/components/providers/query-provider";
import { NewProjectModal } from "@/components/studio/new-project-modal";
import { StudioShell } from "@/components/studio/studio-shell";
import "./globals.css";

const plusJakartaSans = Plus_Jakarta_Sans({
  subsets: ["latin"],
  variable: "--font-jakarta",
});

const jetbrainsMono = JetBrains_Mono({
  subsets: ["latin"],
  variable: "--font-jetbrains",
});

export const metadata: Metadata = {
  title: "CreatorStudio AI — Creative Studio Platform",
  description:
    "Multi-modal AI creative studio platform for images, video, audio, storyboards, and Remotion compositions.",
};

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html
      lang="en"
      className={`${plusJakartaSans.variable} ${jetbrainsMono.variable} dark`}
    >
      <body className="min-h-screen bg-background font-sans antialiased">
        <QueryProvider>
          <StudioShell>{children}</StudioShell>
          <NewProjectModal />
        </QueryProvider>
      </body>
    </html>
  );
}
