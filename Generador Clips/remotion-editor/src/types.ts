export interface TimedWord {
  word: string;
  start: number;
  end: number;
  isMoney?: boolean;
}

export interface ZoomItem {
  start: number;
  end: number;
  scale: number;
  focus: "center" | "top" | "bottom" | "left" | "right";
}

export interface ReactionItem {
  imageUrl: string;
  position: "left" | "right" | "top_left" | "top_right" | "bottom_left" | "bottom_right";
  sizePx: number;
}

export interface CalloutItem {
  type: "box" | "circle" | "arrow" | "highlight" | "label";
  label?: string;
  start: number;
  end: number;
  xPct: number;
  yPct: number;
  widthPct: number;
  heightPct: number;
  color: string;
  reaction?: ReactionItem | null;
}

export interface MagnifierItem {
  start: number;
  end: number;
  label?: string;
  sourceXPct: number;
  sourceYPct: number;
  targetXPct: number;
  targetYPct: number;
  widthPx: number;
  heightPx: number;
  zoom: number;
  shape: "circle" | "rounded";
  color: string;
  showConnector?: boolean;
}

export interface CameraEffectItem {
  type: "screen_shake";
  start: number;
  end: number;
  intensity: "low" | "medium" | "high";
}

export interface SfxItem {
  audioUrl?: string | null;
  path?: string | null;
  start: number;
  volume?: number;
  purpose?: string | null;
}

export interface SceneItemProps {
  videoUrl: string;
  startSec: number;
  durationSec: number;
  trimStartSec: number;
  playbackRate: number;
  transitionIn: "cut" | "fade" | "whoosh_zoom";
}

export interface StyledToken {
  text: string;
  color: string;
}

export type ClipProps = {
  mode?: "clip" | "narrative_story";
  isSquareLayout?: boolean;
  videoUrl: string;
  scenes?: SceneItemProps[];
  gameplayAudioVolume?: number;
  voiceover?: {
    audioUrl: string;
    volume: number;
  } | null;
  fps: number;
  durationInFrames: number;
  width: number;
  height: number;

  fontUrl: string;
  fontFamily: string;
  isBebas: boolean;
  montserratFontUrl?: string | null;
  emojiFontUrl?: string | null;

  hookEnabled: boolean;
  hookTokens: StyledToken[];
  hookY: number;
  hookFontSize: number;
  hookMaxWidth: number;
  hookReaction?: ReactionItem | null;

  brandWatermark: {
    enabled: boolean;
    imageUrl?: string | null;
    handle?: string | null;
    sizePx: number;
    xPx: number;
    yPx: number;
    opacity: number;
  };

  bottomLogo?: {
    imageUrl: string;
    xPx: number;
    yPx: number;
    maxWidthPx: number;
    opacity: number;
  } | null;

  credits?: {
    text: string;
    xPct: number;
    yPct: number;
    fontSizePx: number;
    opacity: number;
    color: string;
  } | null;

  subtitlesEnabled: boolean;
  words: TimedWord[];
  subtitleY: number;
  subtitleFontSize: number;
  subtitleShortFontSize: number;
  subtitleMarginX: number;
  subtitleHighlightColor: string;
  subtitleMoneyColor: string;
  wordsPerChunk: number;
  subtitleUppercase: boolean;

  zooms: ZoomItem[];
  callouts: CalloutItem[];
  magnifiers: MagnifierItem[];
  cameraEffects?: CameraEffectItem[];
  seriesBadge?: string | null;

  cta: {
    enabled: boolean;
    tokens: StyledToken[];
    durationSec: number;
    blurPx: number;
  };

  epicMusic?: {
    audioUrl: string;
    startSec: number;
    musicOffsetSec: number;
    volume: number;
    fadeInSec: number;
    epicFilter: boolean;
  } | null;

  bgm?: {
    audioUrl: string;
    volume: number;
    startSec?: number;
  } | null;

  sfx?: SfxItem[];
}
