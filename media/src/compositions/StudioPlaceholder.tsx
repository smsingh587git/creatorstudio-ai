import React from "react";
import { AbsoluteFill } from "remotion";

export type StudioPlaceholderProps = {
  title: string;
  subtitle: string;
};

export const StudioPlaceholder: React.FC<StudioPlaceholderProps> = ({
  title,
  subtitle,
}) => {
  return (
    <AbsoluteFill
      style={{
        backgroundColor: "#09090b",
        color: "#fafafa",
        alignItems: "center",
        justifyContent: "center",
        fontFamily: "system-ui, -apple-system, sans-serif",
      }}
    >
      <div style={{ textAlign: "center" }}>
        <div style={{ fontSize: 64, fontWeight: 700, letterSpacing: -1 }}>
          {title}
        </div>
        <div style={{ fontSize: 28, color: "#a1a1aa", marginTop: 16 }}>
          {subtitle}
        </div>
      </div>
    </AbsoluteFill>
  );
};
