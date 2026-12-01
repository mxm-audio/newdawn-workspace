import React from "react";
import { Composition, registerRoot } from "remotion";
import type { Props } from "./model";
import { Overlay } from "./Overlay";
import { Picture } from "./Picture";

// Both compositions take the same props (`render.py` writes them) and run on the same camera.
const metadata = ({ props }: { props: Props }) => ({
  durationInFrames: props.frames,
  fps: props.fps,
  width: props.width,
  height: props.height,
});

const empty = {} as Props;

const Root: React.FC = () => (
  <>
    <Composition id="Picture" component={Picture} defaultProps={empty} calculateMetadata={metadata} durationInFrames={1} fps={60} width={1920} height={1080} />
    <Composition id="Overlay" component={Overlay} defaultProps={empty} calculateMetadata={metadata} durationInFrames={1} fps={60} width={1920} height={1080} />
  </>
);

registerRoot(Root);
