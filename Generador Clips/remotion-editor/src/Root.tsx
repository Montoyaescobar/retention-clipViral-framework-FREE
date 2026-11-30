import React from "react";
import { Composition } from "remotion";
import { ClipComposition } from "./ClipComposition";
import type { ClipProps } from "./types";

const defaultProps: ClipProps = {
  videoUrl: "",
  fps: 30,
  durationInFrames: 150,
  width: 1080,
  height: 1920,
  fontUrl: "",
  fontFamily: "Montserrat Black",
  isBebas: false,
  montserratFontUrl: null,
  emojiFontUrl: null,
  hookEnabled: false,
  hookTokens: [],
  hookY: 445,
  hookFontSize: 74,
  hookMaxWidth: 870,
  brandWatermark: {
    enabled: false,
    imageUrl: null,
    handle: null,
    sizePx: 132,
    xPx: 965,
    yPx: 175,
    opacity: 0.78,
  },
  bottomLogo: null,
  credits: null,
  subtitlesEnabled: true,
  words: [],
  subtitleY: 1375,
  subtitleFontSize: 84,
  subtitleShortFontSize: 96,
  subtitleMarginX: 130,
  subtitleHighlightColor: "#FFE600",
  subtitleMoneyColor: "#00FF66",
  wordsPerChunk: 3,
  subtitleUppercase: true,
  zooms: [],
  callouts: [],
  magnifiers: [],
  cameraEffects: [],
  seriesBadge: null,
  cta: {
    enabled: false,
    tokens: [],
    durationSec: 3.0,
    blurPx: 22,
  },
  epicMusic: null,
  bgm: null,
};

export const RemotionRoot: React.FC = () => {
  return (
    <Composition
      id="ClipComposition"
      component={ClipComposition}
      durationInFrames={defaultProps.durationInFrames}
      fps={defaultProps.fps}
      width={defaultProps.width}
      height={defaultProps.height}
      defaultProps={defaultProps}
      calculateMetadata={({ props }) => ({
        durationInFrames: Math.max(1, props.durationInFrames),
        fps: props.fps || 30,
        width: props.width || 1080,
        height: props.height || 1920,
      })}
    />
  );
};
