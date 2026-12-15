import { Composition } from "remotion";
import { BundestagProjection } from "./BundestagProjection";

export const RemotionRoot = () => (
  <Composition
    id="BundestagProjection"
    component={BundestagProjection}
    durationInFrames={450}
    fps={30}
    width={1080}
    height={1920}
  />
);
