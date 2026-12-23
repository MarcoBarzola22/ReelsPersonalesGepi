import React from "react";
import { Composition } from "remotion";
import { Reel } from "./Reel";
import tl from "./timeline.json";

export const Root: React.FC = () => (
  <Composition id="Reel" component={Reel} width={tl.width} height={tl.height} fps={tl.fps}
    durationInFrames={Math.round(tl.total * tl.fps)} />
);
