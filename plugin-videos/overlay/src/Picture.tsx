import React from "react";
import { AbsoluteFill, OffthreadVideo, staticFile, useCurrentFrame } from "remotion";
import { cameraAt } from "./camera";
import type { Props } from "./model";

// The take on the backdrop, the camera's moves applied, nothing drawn over it: the bottom track.
export const Picture: React.FC<Props> = (p) => {
  const t = useCurrentFrame() / p.fps;
  const v = cameraAt(p.camera, t);
  return (
    <AbsoluteFill style={{ backgroundColor: p.style.backdrop }}>
      <div
        style={{
          position: "absolute",
          left: 0,
          top: 0,
          width: p.capture.width,
          height: p.capture.height,
          transformOrigin: "0 0",
          transform: `translate(${v.tx}px, ${v.ty}px) scale(${v.scale})`,
        }}
      >
        <OffthreadVideo src={staticFile(p.source)} muted style={{ width: p.capture.width, height: p.capture.height }} />
      </div>
    </AbsoluteFill>
  );
};
