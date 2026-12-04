import React from "react";
import {
  AbsoluteFill,
  Audio,
  Img,
  Sequence,
  interpolate,
  useCurrentFrame,
} from "remotion";

export type StoryboardRenderScene = {
  sceneNumber: number;
  title: string;
  visualPrompt: string;
  narrationText?: string | null;
  durationSeconds: number;
  imageUrl?: string | null;
  audioUrl?: string | null;
};

export type StoryboardCompositionProps = {
  title: string;
  aspectRatio: string;
  fps: number;
  scenes: StoryboardRenderScene[];
};

const SceneSlide: React.FC<{
  scene: StoryboardRenderScene;
  durationInFrames: number;
  totalScenes: number;
}> = ({ scene, durationInFrames, totalScenes }) => {
  const frame = useCurrentFrame();
  const scale = interpolate(frame, [0, durationInFrames], [1, 1.06], {
    extrapolateRight: "clamp",
  });
  const opacity = interpolate(frame, [0, 12], [0, 1], {
    extrapolateRight: "clamp",
  });

  return (
    <AbsoluteFill
      style={{
        backgroundColor: "#07080d",
        color: "#fafafa",
        fontFamily: "system-ui, -apple-system, sans-serif",
      }}
    >
      {scene.imageUrl ? (
        <AbsoluteFill style={{ overflow: "hidden" }}>
          <Img
            src={scene.imageUrl}
            style={{
              width: "100%",
              height: "100%",
              objectFit: "cover",
              transform: `scale(${scale})`,
            }}
          />
          <AbsoluteFill
            style={{
              background:
                "linear-gradient(180deg, rgba(7,8,13,0.15) 0%, rgba(7,8,13,0.78) 100%)",
            }}
          />
        </AbsoluteFill>
      ) : (
        <AbsoluteFill
          style={{
            background:
              "radial-gradient(circle at 30% 25%, #1e1b4b 0%, #09090f 65%)",
            alignItems: "center",
            justifyContent: "center",
            padding: 80,
          }}
        >
          <div style={{ maxWidth: 1100, textAlign: "center", opacity }}>
            <div
              style={{
                fontSize: 24,
                letterSpacing: 3,
                textTransform: "uppercase",
                color: "#a78bfa",
                marginBottom: 16,
              }}
            >
              Scene {scene.sceneNumber} of {totalScenes}
            </div>
            <div style={{ fontSize: 58, fontWeight: 700, lineHeight: 1.15 }}>
              {scene.title}
            </div>
            {scene.visualPrompt && (
              <div
                style={{
                  fontSize: 28,
                  color: "#a1a1aa",
                  marginTop: 22,
                  lineHeight: 1.4,
                }}
              >
                {scene.visualPrompt}
              </div>
            )}
          </div>
        </AbsoluteFill>
      )}

      {scene.audioUrl && <Audio src={scene.audioUrl} />}

      <AbsoluteFill
        style={{
          justifyContent: "flex-end",
          padding: 64,
          opacity,
        }}
      >
        <div
          style={{
            backgroundColor: "rgba(9, 9, 15, 0.72)",
            border: "1px solid rgba(255,255,255,0.12)",
            borderRadius: 16,
            padding: "22px 28px",
            maxWidth: "85%",
          }}
        >
          <div
            style={{
              fontSize: 20,
              fontWeight: 600,
              color: "#a78bfa",
              marginBottom: 6,
            }}
          >
            Scene {scene.sceneNumber} · {scene.title}
          </div>
          {scene.narrationText && (
            <div style={{ fontSize: 28, color: "#f4f4f5", lineHeight: 1.35 }}>
              {scene.narrationText}
            </div>
          )}
        </div>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

export const StoryboardComposition: React.FC<StoryboardCompositionProps> = ({
  title,
  fps,
  scenes,
}) => {
  if (!scenes.length) {
    return (
      <AbsoluteFill
        style={{
          backgroundColor: "#09090b",
          color: "#fafafa",
          alignItems: "center",
          justifyContent: "center",
          fontFamily: "system-ui, sans-serif",
        }}
      >
        <div style={{ fontSize: 48, fontWeight: 700 }}>{title}</div>
      </AbsoluteFill>
    );
  }

  let offset = 0;
  return (
    <AbsoluteFill style={{ backgroundColor: "#07080d" }}>
      {scenes.map((scene) => {
        const frames = Math.max(15, Math.round(scene.durationSeconds * fps));
        const startFrame = offset;
        offset += frames;
        return (
          <Sequence
            key={scene.sceneNumber}
            from={startFrame}
            durationInFrames={frames}
          >
            <SceneSlide
              scene={scene}
              durationInFrames={frames}
              totalScenes={scenes.length}
            />
          </Sequence>
        );
      })}
    </AbsoluteFill>
  );
};
