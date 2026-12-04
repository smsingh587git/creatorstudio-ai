import React from "react";
import { Composition } from "remotion";
import { StudioPlaceholder } from "./compositions/StudioPlaceholder";

export const RemotionRoot: React.FC = () => {
  return (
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
  );
};
