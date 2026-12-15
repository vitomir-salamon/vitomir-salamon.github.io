import { Composition } from "remotion";
import { FranceRace } from "./FranceRace";

export const RemotionRoot: React.FC = () => {
  return (
    <Composition
      id="FranceRace"
      component={FranceRace}
      durationInFrames={450}
      fps={30}
      width={1080}
      height={1920}
    />
  );
};
