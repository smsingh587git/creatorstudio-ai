import React from "react";
import { Composition } from "remotion";
import {
  StoryboardComposition,
  type StoryboardCompositionProps,
} from "./compositions/StoryboardComposition";
import { StudioPlaceholder } from "./compositions/StudioPlaceholder";

const DIMENSIONS_BY_ASPECT: Record<string, { width: number; height: number }> =
  {
    "16:9": { width: 1280, height: 720 },
    "9:16": { width: 720, height: 1280 },
    "1:1": { width: 1080, height: 1080 },
    "4:3": { width: 1280, height: 960 },
    "3:4": { width: 960, height: 1280 },
  };

export const RemotionRoot: React.FC = () => {
  return (
    <>
      <Composition
        id="StudioPlaceholder"
        component={StudioPlaceholder}
        durationInFrames={150}
        fps={30}
        width={1920}
        height={1080}
        defaultProps={{
          title: "CreatorStudio AI",
          subtitle: "Phase 0 Composition Runtime",
        }}
      />
      <Composition
        id="StoryboardComposition"
        component={StoryboardComposition}
        durationInFrames={120}
        fps={30}
        width={1280}
        height={720}
        defaultProps={{
          title: "CreatorStudio Storyboard",
          aspectRatio: "16:9",
          fps: 30,
          scenes: [
            {
              sceneNumber: 1,
              title: "Opening Scene",
              visualPrompt: "Cinematic studio title frame",
              narrationText: "CreatorStudio AI rendering runtime.",
              durationSeconds: 3,
            },
          ],
        }}
        calculateMetadata={({ props }: { props: StoryboardCompositionProps }) => {
          const fps = props.fps || 30;
          const dims =
            DIMENSIONS_BY_ASPECT[props.aspectRatio] ??
            DIMENSIONS_BY_ASPECT["16:9"];
          const totalFrames = Math.max(
            30,
            props.scenes.reduce(
              (acc, scene) =>
                acc + Math.max(15, Math.round((scene.durationSeconds || 4) * fps)),
              0,
            ),
          );
          return {
            fps,
            width: dims.width,
            height: dims.height,
            durationInFrames: totalFrames,
          };
        }}
      />
    </>
  );
};
