import React, { useEffect, useMemo, useState } from "react";
import {
  AbsoluteFill,
  Audio,
  Img,
  OffthreadVideo,
  Sequence,
  continueRender,
  delayRender,
  interpolate,
  spring,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";
import type {
  CalloutItem,
  ClipProps,
  MagnifierItem,
  SceneItemProps,
  StyledToken,
  TimedWord,
  ZoomItem,
} from "./types";

const THICK_STROKE_SHADOW =
  "0 6px 0 #000, 0 -6px 0 #000, 6px 0 0 #000, -6px 0 0 #000, " +
  "5px 5px 0 #000, -5px 5px 0 #000, 5px -5px 0 #000, -5px -5px 0 #000, " +
  "0 10px 16px rgba(0,0,0,0.85)";

interface WordChunk {
  words: TimedWord[];
  start: number;
  end: number;
}

function groupWordsIntoChunks(words: TimedWord[], wordsPerChunk = 3, maxGap = 0.65): WordChunk[] {
  const chunks: WordChunk[] = [];
  let current: TimedWord[] = [];

  for (const w of words) {
    if (current.length > 0) {
      const gap = w.start - current[current.length - 1].end;
      if (current.length >= wordsPerChunk || gap > maxGap) {
        chunks.push({ words: current, start: current[0].start, end: current[current.length - 1].end });
        current = [];
      }
    }
    current.push(w);
    const lastChar = w.word.slice(-1);
    if ([".", "!", "?", ";"].includes(lastChar) && current.length >= 2) {
      chunks.push({ words: current, start: current[0].start, end: current[current.length - 1].end });
      current = [];
    }
  }
  if (current.length > 0) {
    chunks.push({ words: current, start: current[0].start, end: current[current.length - 1].end });
  }
  return chunks;
}

function computeZoomTransform(t: number, zooms: ZoomItem[]): { scale: number; origin: string } {
  let scale = 1;
  let origin = "50% 50%";

  for (const z of zooms) {
    if (t >= z.start && t <= z.end && z.end > z.start) {
      const ramp = Math.min(0.28, (z.end - z.start) * 0.25);
      let progress = 1;
      if (t < z.start + ramp) {
        progress = (t - z.start) / ramp;
      } else if (t > z.end - ramp) {
        progress = (z.end - t) / ramp;
      }
      // Smoothstep easing
      const eased = progress * progress * (3 - 2 * progress);
      scale = 1 + (z.scale - 1) * eased;

      if (z.focus === "top") origin = "50% 20%";
      else if (z.focus === "bottom") origin = "50% 80%";
      else if (z.focus === "left") origin = "20% 50%";
      else if (z.focus === "right") origin = "80% 50%";
      else origin = "50% 50%";
      break;
    }
  }
  return { scale, origin };
}

const StyledTokensBlock: React.FC<{
  tokens: StyledToken[];
  fontFamily: string;
  fontSize: number;
  maxWidth: number;
  lineHeight?: number;
}> = ({ tokens, fontFamily, fontSize, maxWidth, lineHeight = 1.15 }) => {
  return (
    <div
      style={{
        maxWidth,
        textAlign: "center",
        fontFamily,
        fontSize,
        fontWeight: 900,
        lineHeight,
        letterSpacing: "0.02em",
        textTransform: "uppercase",
        textShadow: THICK_STROKE_SHADOW,
        WebkitTextStroke: "3px #000000",
        paintOrder: "stroke fill",
        display: "flex",
        flexWrap: "wrap",
        justifyContent: "center",
        alignItems: "center",
        columnGap: Math.round(fontSize * 0.26),
        rowGap: Math.round(fontSize * 0.08),
      }}
    >
      {tokens.map((tok, i) => (
        <span key={i} style={{ color: tok.color, display: "inline-block" }}>
          {tok.text}
        </span>
      ))}
    </div>
  );
};

const CalloutOverlay: React.FC<{
  co: CalloutItem;
  fontFamily: string;
  isBebas: boolean;
  isSquareLayout?: boolean;
  fps: number;
  width: number;
  height: number;
}> = ({ co, fontFamily, isBebas, isSquareLayout, fps, width, height }) => {
  const localFrame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();

  const pop = spring({
    frame: localFrame,
    fps,
    config: { damping: 14, stiffness: 220, mass: 0.7 },
  });
  const fadeOut = interpolate(
    localFrame,
    [Math.max(0, durationInFrames - Math.round(fps * 0.16)), durationInFrames],
    [1, 0],
    { extrapolateLeft: "clamp", extrapolateRight: "clamp" }
  );
  const opacity = Math.min(1, pop) * fadeOut;

  const t = localFrame / fps;
  const hasReaction = Boolean(co.reaction && co.reaction.imageUrl);
  const floatY = hasReaction ? Math.sin(t * 4.2) * 7 : Math.sin(t * 3.0) * 5;
  const vibX = hasReaction ? Math.sin(t * 14) * 3 : 0;

  const cx = (co.xPct / 100) * width;
  const cy = (co.yPct / 100) * height;
  const bw = Math.max(40, (co.widthPct / 100) * width);
  const bh = Math.max(40, (co.heightPct / 100) * height);

  // circle desactivado por defecto -> solo label comercial
  const effType = co.type === "circle" ? "label" : co.type;
  const marginX = Math.round(width * 0.06); // >= 6% lateral
  const safeYMin = isSquareLayout ? 455 : 675;
  const safeYMax = isSquareLayout ? 1455 : 1235;
  const isLongLabel = (co.label?.length || 0) > 22;
  const pillFontSize = isBebas ? (isLongLabel ? 58 : 70) : (isLongLabel ? 46 : 56);

  let targetCy = cy - bh / 2 - 66;
  if (effType === "arrow") {
    targetCy = cy - 155;
  } else if ((effType === "box" || effType === "highlight") && co.yPct <= 40) {
    targetCy = cy + bh / 2 + 66;
  }
  const clampedCy = Math.max(safeYMin, Math.min(safeYMax, targetCy));
  const clampedCx = Math.max(marginX + 260, Math.min(width - marginX - 260, cx));

  const stickerPos = co.reaction?.position || "right";
  const stickerSize = co.reaction?.sizePx || 265;
  const stickerTilt = stickerPos.includes("left") ? -7 : 7;

  const stickerStyle: React.CSSProperties = {
    position: "absolute",
    width: stickerSize,
    height: stickerSize,
    objectFit: "contain",
    filter: "drop-shadow(5px 8px 8px rgba(0,0,0,0.65))",
    transform: `rotate(${stickerTilt}deg)`,
    pointerEvents: "none",
    zIndex: 4,
  };

  if (stickerPos === "left") {
    stickerStyle.right = "calc(100% - 56px)";
    stickerStyle.top = "50%";
    stickerStyle.transform = `translateY(-50%) rotate(${stickerTilt}deg)`;
  } else if (stickerPos === "right") {
    stickerStyle.left = "calc(100% - 56px)";
    stickerStyle.top = "50%";
    stickerStyle.transform = `translateY(-50%) rotate(${stickerTilt}deg)`;
  } else if (stickerPos === "top_left") {
    stickerStyle.left = -Math.round(stickerSize * 0.36);
    stickerStyle.bottom = "calc(100% - 62px)";
  } else if (stickerPos === "top_right") {
    stickerStyle.right = -Math.round(stickerSize * 0.36);
    stickerStyle.bottom = "calc(100% - 62px)";
  } else if (stickerPos === "bottom_left") {
    stickerStyle.left = -Math.round(stickerSize * 0.36);
    stickerStyle.top = "calc(100% - 56px)";
  } else {
    stickerStyle.right = -Math.round(stickerSize * 0.36);
    stickerStyle.top = "calc(100% - 56px)";
  }

  return (
    <AbsoluteFill style={{ pointerEvents: "none", opacity }}>
      {/* Box / Highlight opcional sobre HUD fijo */}
      {(effType === "box" || effType === "highlight") && (
        <div
          style={{
            position: "absolute",
            left: cx - bw / 2,
            top: cy - bh / 2,
            width: bw,
            height: bh,
            border: `7px solid ${co.color}`,
            backgroundColor: effType === "highlight" ? `${co.color}44` : "transparent",
            borderRadius: 10,
            boxShadow: `0 0 18px ${co.color}66`,
          }}
        />
      )}

      {/* Flecha opcional únicamente para objetos pequeños/aislados */}
      {effType === "arrow" && (
        <svg
          width="90"
          height="110"
          viewBox="0 0 90 110"
          style={{
            position: "absolute",
            left: cx - 45,
            top: cy - 105 + floatY,
            filter: "drop-shadow(0 6px 8px rgba(0,0,0,0.75))",
          }}
        >
          <polygon
            points="31,6 59,6 59,68 80,68 45,104 10,68 31,68"
            fill={co.color}
            stroke="#000000"
            strokeWidth="6"
            strokeLinejoin="round"
          />
        </svg>
      )}

      {/* Píldora comercial + sticker pegado */}
      {co.label && (
        <div
          style={{
            position: "absolute",
            left: clampedCx,
            top: clampedCy,
            transform: `translate(-50%, -50%) translate(${vibX}px, ${floatY}px) scale(${0.88 + 0.12 * pop})`,
            maxWidth: width - marginX * 2,
          }}
        >
          <div
            style={{
              position: "relative",
              display: "inline-flex",
              alignItems: "center",
              justifyContent: "center",
              padding: "16px 32px",
              borderRadius: 26,
              backgroundColor: "rgba(14, 14, 20, 0.92)",
              border: `5px solid ${co.color || "#FFE600"}`,
              boxShadow: "0 10px 24px rgba(0,0,0,0.75)",
              fontFamily,
              fontSize: pillFontSize,
              fontWeight: 900,
              color: "#FFFFFF",
              textTransform: "uppercase",
              whiteSpace: isLongLabel ? "normal" : "nowrap",
              textAlign: "center",
              lineHeight: 1.12,
              maxWidth: width - marginX * 2,
              letterSpacing: "0.02em",
              textShadow: "0 4px 0 #000, 3px 0 0 #000, -3px 0 0 #000, 0 -3px 0 #000",
            }}
          >
            <span>{co.label}</span>
            {co.reaction?.imageUrl && <Img src={co.reaction.imageUrl} style={stickerStyle} />}
          </div>
        </div>
      )}
    </AbsoluteFill>
  );
};

const LiveMagnifier: React.FC<{
  mag: MagnifierItem;
  videoUrl: string;
  startFrame: number;
  fontFamily: string;
  fps: number;
  width: number;
  height: number;
}> = ({ mag, videoUrl, startFrame, fontFamily, fps, width, height }) => {
  const localFrame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();

  const pop = spring({
    frame: localFrame,
    fps,
    config: { damping: 14, stiffness: 200, mass: 0.8 },
  });
  const fadeOut = interpolate(
    localFrame,
    [Math.max(0, durationInFrames - Math.round(fps * 0.2)), durationInFrames],
    [1, 0],
    { extrapolateLeft: "clamp", extrapolateRight: "clamp" }
  );

  const srcX = (mag.sourceXPct / 100) * width;
  const srcY = (mag.sourceYPct / 100) * height;
  const dstX = (mag.targetXPct / 100) * width;
  const dstY = (mag.targetYPct / 100) * height;
  const boxW = mag.widthPx || 320;
  const boxH = mag.heightPx || 320;
  const zoom = mag.zoom || 2.8;

  // Desplazamiento interno del <OffthreadVideo> para centrar (srcX, srcY) dentro de la lupa/PiP
  const vidLeft = boxW / 2 - srcX * zoom;
  const vidTop = boxH / 2 - srcY * zoom;

  return (
    <AbsoluteFill style={{ pointerEvents: "none", opacity: Math.min(1, pop) * fadeOut }}>
      {/* Línea conectora desde el punto origen hasta la ventana flotante */}
      {mag.showConnector !== false && (
        <svg width={width} height={height} style={{ position: "absolute", left: 0, top: 0 }}>
          <line
            x1={srcX}
            y1={srcY}
            x2={dstX}
            y2={dstY}
            stroke={mag.color}
            strokeWidth={5}
            strokeDasharray="10 8"
          />
          <circle cx={srcX} cy={srcY} r={12} fill={mag.color} stroke="#000" strokeWidth={4} />
        </svg>
      )}

      {/* Ventana flotante con <OffthreadVideo> en vivo sincronizado al frame */}
      <div
        style={{
          position: "absolute",
          left: dstX - boxW / 2,
          top: dstY - boxH / 2,
          width: boxW,
          height: boxH,
          borderRadius: mag.shape === "circle" ? "50%" : 24,
          overflow: "hidden",
          border: `6px solid ${mag.color}`,
          boxShadow: `0 14px 36px rgba(0,0,0,0.85), 0 0 24px ${mag.color}66`,
          transform: `scale(${0.75 + 0.25 * pop})`,
          backgroundColor: "#000",
        }}
      >
        <div
          style={{
            position: "absolute",
            left: vidLeft,
            top: vidTop,
            width: width * zoom,
            height: height * zoom,
          }}
        >
          <OffthreadVideo
            src={videoUrl}
            startFrom={startFrame}
            muted
            style={{ width: "100%", height: "100%", objectFit: "cover" }}
          />
        </div>
      </div>

      {mag.label && (
        <div
          style={{
            position: "absolute",
            left: dstX,
            top: dstY + boxH / 2 + 16,
            transform: "translateX(-50%)",
            padding: "8px 22px",
            borderRadius: 16,
            backgroundColor: "rgba(14, 14, 20, 0.92)",
            border: `4px solid ${mag.color}`,
            fontFamily,
            fontSize: 36,
            fontWeight: 900,
            color: "#FFFFFF",
            textTransform: "uppercase",
            whiteSpace: "nowrap",
            boxShadow: "0 8px 18px rgba(0,0,0,0.75)",
          }}
        >
          {mag.label}
        </div>
      )}
    </AbsoluteFill>
  );
};

const BrandLogoCta: React.FC<{
  imageUrl?: string | null;
  ctaLocalFrame: number;
  fps: number;
}> = ({ imageUrl, ctaLocalFrame, fps }) => {
  const logoSpring = spring({
    frame: Math.max(0, ctaLocalFrame - 2),
    fps,
    config: { damping: 14, stiffness: 170, mass: 0.8 },
  });

  if (!imageUrl) {
    return null;
  }

  return (
    <div
      style={{
        width: 260,
        height: 260,
        borderRadius: "50%",
        overflow: "hidden",
        border: "4px solid rgba(255, 255, 255, 0.92)",
        boxShadow: "0 18px 46px rgba(0, 0, 0, 0.82), 0 0 28px rgba(255, 255, 255, 0.16)",
        transform: `translateY(${(1 - logoSpring) * 28}px) scale(${0.86 + 0.14 * logoSpring})`,
        opacity: Math.min(1, logoSpring),
        flexShrink: 0,
      }}
    >
      <Img
        src={imageUrl}
        style={{ width: "100%", height: "100%", objectFit: "cover" }}
      />
    </div>
  );
};

const SceneVideoLayer: React.FC<{
  scene: SceneItemProps;
  fps: number;
  volume: number;
}> = ({ scene, fps, volume }) => {
  const localFrame = useCurrentFrame();
  let opacity = 1;
  let scale = 1;

  if (scene.transitionIn === "fade") {
    const fadeFrames = Math.max(2, Math.round(fps * 0.25));
    opacity = interpolate(localFrame, [0, fadeFrames], [0, 1], {
      extrapolateLeft: "clamp",
      extrapolateRight: "clamp",
    });
  } else if (scene.transitionIn === "whoosh_zoom") {
    const zoomFrames = Math.max(4, Math.round(fps * 0.28));
    const pop = spring({
      frame: localFrame,
      fps,
      config: { damping: 16, stiffness: 220, mass: 0.7 },
    });
    scale = interpolate(pop, [0, 1], [1.16, 1.0], {
      extrapolateLeft: "clamp",
      extrapolateRight: "clamp",
    });
    opacity = interpolate(localFrame, [0, Math.min(4, zoomFrames)], [0, 1], {
      extrapolateLeft: "clamp",
      extrapolateRight: "clamp",
    });
  }

  return (
    <AbsoluteFill
      style={{
        opacity,
        transform: scale !== 1 ? `scale(${scale})` : undefined,
        transformOrigin: "50% 50%",
      }}
    >
      {scene.videoUrl && (
        <OffthreadVideo
          src={scene.videoUrl}
          startFrom={Math.max(0, Math.round((scene.trimStartSec || 0) * fps))}
          playbackRate={scene.playbackRate || 1}
          volume={volume}
          style={{ width: "100%", height: "100%", objectFit: "cover" }}
        />
      )}
    </AbsoluteFill>
  );
};

export const ClipComposition: React.FC<ClipProps> = (props) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames, width, height } = useVideoConfig();
  const t = frame / fps;

  // Cargar fuente personalizada antes del frame 0 (con timeout de seguridad de 3s para no bloquear nunca)
  const [fontHandle] = useState(() => delayRender("Cargando fuentes personalizadas"));
  useEffect(() => {
    let settled = false;
    const done = () => {
      if (!settled) {
        settled = true;
        continueRender(fontHandle);
      }
    };
    const timer = setTimeout(done, 3000);

    const loaders: Promise<unknown>[] = [];
    if (props.fontUrl) {
      const f = new FontFace("CustomMainFont", `url(${props.fontUrl})`);
      loaders.push(
        f.load().then((loaded) => {
          document.fonts.add(loaded);
        }).catch(() => undefined)
      );
    }
    if (props.montserratFontUrl) {
      const mf = new FontFace("MontserratBlackUI", `url(${props.montserratFontUrl})`);
      loaders.push(
        mf.load().then((loaded) => {
          document.fonts.add(loaded);
        }).catch(() => undefined)
      );
    }
    Promise.all(loaders)
      .catch(() => undefined)
      .finally(() => {
        clearTimeout(timer);
        done();
      });
    return () => clearTimeout(timer);
  }, [props.fontUrl, props.montserratFontUrl, fontHandle]);

  const fontStack = `'CustomMainFont', '${props.fontFamily}', 'CustomEmojiFont', 'Segoe UI Emoji', 'Apple Color Emoji', sans-serif`;
  const montserratStack = `'MontserratBlackUI', 'Montserrat Black', 'CustomMainFont', sans-serif`;

  const totalSec = durationInFrames / fps;
  const effCtaDuration = Math.max(1.5, props.cta.durationSec || 4.0);
  const hasCta =
    props.cta.enabled &&
    (props.cta.tokens.length > 0 || Boolean(props.brandWatermark.imageUrl)) &&
    totalSec > effCtaDuration + 1.0;
  const ctaStartSec = hasCta ? totalSec - effCtaDuration : totalSec + 10;
  const ctaStartFrame = Math.round(ctaStartSec * fps);

  const chunks = useMemo(
    () => groupWordsIntoChunks(props.words, props.wordsPerChunk),
    [props.words, props.wordsPerChunk]
  );

  // Zoom suave del vídeo base + screen_shake de impactos
  const { scale: zoomScale, origin: zoomOrigin } = computeZoomTransform(t, props.zooms);
  let shakeX = 0;
  let shakeY = 0;
  let shakeBoost = 1;
  for (const ce of props.cameraEffects || []) {
    if (ce.type === "screen_shake" && t >= ce.start && t <= ce.end && ce.end > ce.start) {
      const amp = ce.intensity === "high" ? 22 : ce.intensity === "low" ? 8 : 14;
      const decay = 1 - (t - ce.start) / (ce.end - ce.start);
      shakeX = Math.sin(t * 75) * amp * decay;
      shakeY = Math.cos(t * 62) * amp * decay;
      shakeBoost = 1.04;
      break;
    }
  }

  // Filtro cinematográfico épico (si epicMusic.epicFilter está activo)
  const epicActive = Boolean(props.epicMusic?.epicFilter && t >= props.epicMusic.startSec);
  const epicStrength =
    props.epicMusic?.epicFilter && t >= props.epicMusic.startSec
      ? Math.min(1, (t - props.epicMusic.startSec) / 0.8)
      : 0;

  // Progreso del CTA blur final
  const ctaProgress = hasCta
    ? interpolate(t, [ctaStartSec, ctaStartSec + 0.35], [0, 1], {
        extrapolateLeft: "clamp",
        extrapolateRight: "clamp",
      })
    : 0;

  // Subtítulo activo en el instante t
  const activeChunk =
    props.subtitlesEnabled && t < ctaStartSec
      ? chunks.find((c) => t >= c.start && t <= c.end) || null
      : null;

  // Hook visible hasta el CTA
  const hookOpacity =
    props.hookEnabled && props.hookTokens.length > 0
      ? interpolate(t, [0, 0.22, ctaStartSec - 0.18, ctaStartSec], [0, 1, 1, 0], {
          extrapolateLeft: "clamp",
          extrapolateRight: "clamp",
        })
      : 0;

  const effHookFontSize = props.isBebas ? Math.round(props.hookFontSize * 1.22) : props.hookFontSize;

  return (
    <AbsoluteFill style={{ backgroundColor: "#000", overflow: "hidden" }}>
      {/* 1. Vídeo base (escenas secuenciales en narrative_story o vídeo único clásico) con zooms y screen_shake */}
      <AbsoluteFill
        style={{
          transform: `translate(${shakeX}px, ${shakeY}px) scale(${zoomScale * shakeBoost})`,
          transformOrigin: zoomOrigin,
          filter: epicActive
            ? `contrast(${1 + 0.1 * epicStrength}) saturate(${1 + 0.24 * epicStrength}) sepia(${0.12 * epicStrength})`
            : undefined,
        }}
      >
        {props.scenes && props.scenes.length > 0 ? (
          props.scenes.map((sc, idx) => {
            const sFrame = Math.max(0, Math.round(sc.startSec * fps));
            const durFrames = Math.max(1, Math.round(sc.durationSec * fps));
            const baseVol = props.gameplayAudioVolume ?? 0.18;
            const effVol = props.epicMusic && t >= props.epicMusic.startSec ? 0 : baseVol;
            return (
              <Sequence key={`scene-${idx}`} from={sFrame} durationInFrames={durFrames}>
                <SceneVideoLayer scene={sc} fps={fps} volume={effVol} />
              </Sequence>
            );
          })
        ) : (
          props.videoUrl && (
            <OffthreadVideo
              src={props.videoUrl}
              volume={props.epicMusic && t >= props.epicMusic.startSec ? 0 : (props.gameplayAudioVolume ?? 1)}
              style={{ width: "100%", height: "100%", objectFit: "cover" }}
            />
          )
        )}
      </AbsoluteFill>

      {/* Pista protagonista de locución en español (Kokoro-82M) */}
      {props.voiceover?.audioUrl && (
        <Audio src={props.voiceover.audioUrl} volume={props.voiceover.volume ?? 1.0} />
      )}

      {/* Viñeta cinematográfica del filtro de superación */}
      {epicStrength > 0 && (
        <AbsoluteFill
          style={{
            background: "radial-gradient(circle, rgba(0,0,0,0) 48%, rgba(0,0,0,0.48) 100%)",
            opacity: epicStrength,
            pointerEvents: "none",
          }}
        />
      )}

      {/* Audio épico opcional */}
      {props.epicMusic?.audioUrl && (
        <Sequence from={Math.round(props.epicMusic.startSec * fps)}>
          <Audio
            src={props.epicMusic.audioUrl}
            startFrom={Math.round(props.epicMusic.musicOffsetSec * fps)}
            volume={(f) => {
              const sec = f / fps;
              const fadeIn = Math.min(1, sec / Math.max(0.1, props.epicMusic!.fadeInSec));
              const remain = totalSec - props.epicMusic!.startSec - sec;
              const fadeOut = Math.min(1, Math.max(0, remain / 1.5));
              return props.epicMusic!.volume * fadeIn * fadeOut;
            }}
          />
        </Sequence>
      )}

      {/* BGM opcional con soporte de punto de inicio (bgm_start_sec) */}
      {props.bgm?.audioUrl && !props.epicMusic && (
        <Audio
          src={props.bgm.audioUrl}
          startFrom={Math.max(0, Math.round((props.bgm.startSec || 0) * fps))}
          volume={props.bgm.volume}
          loop
        />
      )}

      {/* Efectos de sonido puntuales (sfx[]) */}
      {(props.sfx || []).map((item, idx) => {
        if (!item?.audioUrl) return null;
        const fromFrame = Math.max(0, Math.round(item.start * fps));
        if (fromFrame >= durationInFrames) return null;
        return (
          <Sequence key={`sfx-${idx}`} from={fromFrame}>
            <Audio src={item.audioUrl} volume={item.volume ?? 0.35} />
          </Sequence>
        );
      })}

      {/* 2. Ventanas flotantes / Lupas en vivo (<OffthreadVideo> dentro de <Sequence>) */}
      {props.magnifiers.map((mag, idx) => {
        const sFrame = Math.max(0, Math.round(mag.start * fps));
        const eFrame = Math.min(ctaStartFrame, Math.round(mag.end * fps));
        if (eFrame <= sFrame) return null;
        let magVideoUrl = props.videoUrl;
        let magStartFrame = sFrame;
        if (props.scenes && props.scenes.length > 0) {
          const activeSc =
            props.scenes.find((sc) => mag.start >= sc.startSec && mag.start < sc.startSec + sc.durationSec) ||
            props.scenes[0];
          magVideoUrl = activeSc.videoUrl;
          const offsetInSceneSec = Math.max(0, mag.start - activeSc.startSec) * (activeSc.playbackRate || 1);
          magStartFrame = Math.max(0, Math.round(((activeSc.trimStartSec || 0) + offsetInSceneSec) * fps));
        }
        return (
          <Sequence key={`mag-${idx}`} from={sFrame} durationInFrames={eFrame - sFrame}>
            <LiveMagnifier
              mag={mag}
              videoUrl={magVideoUrl}
              startFrame={magStartFrame}
              fontFamily={fontStack}
              fps={fps}
              width={width}
              height={height}
            />
          </Sequence>
        );
      })}

      {/* 3. Callouts comerciales + Stickers de reacción animados */}
      {props.callouts.map((co, idx) => {
        const sFrame = Math.max(0, Math.round(co.start * fps));
        const eFrame = Math.min(ctaStartFrame, Math.round(co.end * fps));
        if (eFrame <= sFrame) return null;
        return (
          <Sequence key={`co-${idx}`} from={sFrame} durationInFrames={eFrame - sFrame}>
            <CalloutOverlay
              co={co}
              fontFamily={fontStack}
              isBebas={props.isBebas}
              isSquareLayout={props.isSquareLayout}
              fps={fps}
              width={width}
              height={height}
            />
          </Sequence>
        );
      })}

      {/* 4. Hook superior (colores dinámicos + personaje skull opcional en overlay_style.reaction) */}
      {hookOpacity > 0 && (() => {
        const hr = props.hookReaction;
        const hrPos = hr?.position || "right";
        const hrSize = hr?.sizePx ? Math.min(220, hr.sizePx) : 175;
        const hrTilt = hrPos.includes("left") ? -7 : 7;
        const hrFloat = Math.sin(t * 3.8) * 5;
        const hrSide = hrPos === "left" || hrPos === "top_left" || hrPos === "bottom_left" ? "left" : "right";
        const effectiveMaxW = hr?.imageUrl ? Math.min(props.hookMaxWidth, 690) : props.hookMaxWidth;
        const hookWordCount = props.hookTokens.length;
        const finalHookFontSize =
          props.isSquareLayout && hr?.imageUrl && hookWordCount >= 6
            ? Math.min(effHookFontSize, props.isBebas ? 76 : 54)
            : props.isSquareLayout && hookWordCount >= 6
            ? Math.min(effHookFontSize, props.isBebas ? 84 : 60)
            : effHookFontSize;
        return (
          <div
            style={{
              position: "absolute",
              left: 0,
              right: 0,
              top: props.hookY,
              transform: "translateY(-50%)",
              display: "flex",
              justifyContent: "center",
              alignItems: "center",
              gap: 10,
              opacity: hookOpacity,
              pointerEvents: "none",
            }}
          >
            {hr?.imageUrl && hrSide === "left" && (
              <Img
                src={hr.imageUrl}
                style={{
                  width: hrSize,
                  height: hrSize,
                  objectFit: "contain",
                  flexShrink: 0,
                  transform: `translateY(${hrFloat}px) rotate(${hrTilt}deg)`,
                  filter: "drop-shadow(5px 8px 10px rgba(0,0,0,0.75))",
                }}
              />
            )}
            <StyledTokensBlock
              tokens={props.hookTokens}
              fontFamily={fontStack}
              fontSize={finalHookFontSize}
              maxWidth={effectiveMaxW}
            />
            {hr?.imageUrl && hrSide === "right" && (
              <Img
                src={hr.imageUrl}
                style={{
                  width: hrSize,
                  height: hrSize,
                  objectFit: "contain",
                  flexShrink: 0,
                  transform: `translateY(${hrFloat}px) rotate(${hrTilt}deg)`,
                  filter: "drop-shadow(5px 8px 10px rgba(0,0,0,0.75))",
                }}
              />
            )}
          </div>
        );
      })()}

      {/* 5. Marca de agua permanente del logo + @handle opcional */}
      {props.brandWatermark.enabled && props.brandWatermark.imageUrl && t < ctaStartSec && (
        <div
          style={{
            position: "absolute",
            left: props.brandWatermark.xPx,
            top: props.brandWatermark.yPx,
            transform: "translate(-50%, -50%)",
            display: "flex",
            flexDirection: "column",
            alignItems: "center",
            opacity: props.brandWatermark.opacity,
            pointerEvents: "none",
          }}
        >
          <div
            style={{
              width: props.brandWatermark.sizePx,
              height: props.brandWatermark.sizePx,
              borderRadius: "50%",
              overflow: "hidden",
              border: "3px solid rgba(255,255,255,0.88)",
              boxShadow: "0 6px 16px rgba(0,0,0,0.6)",
            }}
          >
            <Img
              src={props.brandWatermark.imageUrl}
              style={{ width: "100%", height: "100%", objectFit: "cover" }}
            />
          </div>
          {props.brandWatermark.handle && (
            <div
              style={{
                marginTop: 6,
                padding: "2px 10px",
                borderRadius: 10,
                backgroundColor: "rgba(0,0,0,0.65)",
                fontFamily: fontStack,
                fontSize: 22,
                color: "#FFFFFF",
                letterSpacing: "0.03em",
              }}
            >
              {props.brandWatermark.handle}
            </div>
          )}
        </div>
      )}

      {/* 5b. Badge de serie opcional (ej. PARTE 1/4) en esquina superior izquierda segura */}
      {props.seriesBadge && t < ctaStartSec && (
        <div
          style={{
            position: "absolute",
            left: 72,
            top: 145,
            padding: "10px 24px",
            borderRadius: 16,
            backgroundColor: "rgba(14, 14, 20, 0.88)",
            border: "3px solid #FFE600",
            boxShadow: "0 6px 18px rgba(0,0,0,0.65)",
            fontFamily: montserratStack,
            fontSize: 28,
            fontWeight: 900,
            color: "#FFE600",
            letterSpacing: "0.04em",
            textTransform: "uppercase",
            pointerEvents: "none",
          }}
        >
          {props.seriesBadge}
        </div>
      )}

      {/* 6. Logo inferior (bottom_logo) y Créditos (credits / channel_name) */}
      {props.bottomLogo?.imageUrl && t < ctaStartSec && (
        <Img
          src={props.bottomLogo.imageUrl}
          style={{
            position: "absolute",
            left: props.bottomLogo.xPx,
            top: props.bottomLogo.yPx,
            transform: "translate(-50%, -50%)",
            width: props.bottomLogo.maxWidthPx,
            height: "auto",
            opacity: props.bottomLogo.opacity,
            filter: "drop-shadow(3px 6px 10px rgba(0,0,0,0.65))",
            pointerEvents: "none",
          }}
        />
      )}

      {props.credits?.text && t < ctaStartSec && (
        <div
          style={{
            position: "absolute",
            left: props.credits.xPct > 70 ? undefined : `${props.credits.xPct}%`,
            right: props.credits.xPct > 70 ? `${Math.max(2, 100 - props.credits.xPct)}%` : undefined,
            top: `${props.credits.yPct}%`,
            fontFamily: montserratStack,
            fontSize: Math.max(18, props.credits.fontSizePx),
            fontWeight: 700,
            color: props.credits.color,
            opacity: props.credits.opacity,
            textShadow: "0 2px 6px rgba(0,0,0,0.95)",
            pointerEvents: "none",
          }}
        >
          {props.credits.text}
        </div>
      )}

      {/* 7. Subtítulos dinámicos flotantes (Whisper word-by-word, 100% -> 112%) */}
      {activeChunk && (
        <div
          style={{
            position: "absolute",
            left: props.subtitleMarginX,
            right: props.subtitleMarginX,
            top:
              props.subtitleY +
              interpolate(t, [activeChunk.start, activeChunk.end], [10, -10], {
                extrapolateLeft: "clamp",
                extrapolateRight: "clamp",
              }),
            transform: "translateY(-50%)",
            display: "flex",
            flexWrap: "wrap",
            justifyContent: "center",
            alignItems: "center",
            columnGap: 18,
            rowGap: 6,
            opacity:
              interpolate(t, [activeChunk.start, activeChunk.start + 0.11], [0, 1], {
                extrapolateLeft: "clamp",
                extrapolateRight: "clamp",
              }) *
              interpolate(t, [activeChunk.end - 0.1, activeChunk.end], [1, 0], {
                extrapolateLeft: "clamp",
                extrapolateRight: "clamp",
              }),
            pointerEvents: "none",
          }}
        >
          {activeChunk.words.map((w, idx) => {
            const isActive = t >= w.start && t <= w.end;
            const activePop = isActive
              ? interpolate(t, [w.start, w.start + 0.09], [1.0, 1.12], {
                  extrapolateLeft: "clamp",
                  extrapolateRight: "clamp",
                })
              : 1.0;
            const baseSize =
              activeChunk.words.length <= 2 ? props.subtitleShortFontSize : props.subtitleFontSize;
            const effSubSize = props.isBebas ? Math.round(baseSize * 1.18) : baseSize;
            const color = isActive
              ? w.isMoney
                ? props.subtitleMoneyColor
                : props.subtitleHighlightColor
              : "#FFFFFF";
            return (
              <span
                key={`${w.start}-${idx}`}
                style={{
                  fontFamily: fontStack,
                  fontSize: effSubSize,
                  fontWeight: 900,
                  color,
                  textTransform: props.subtitleUppercase ? "uppercase" : "none",
                  textShadow: THICK_STROKE_SHADOW,
                  WebkitTextStroke: "3px #000000",
                  paintOrder: "stroke fill",
                  transform: `scale(${activePop})`,
                  display: "inline-block",
                }}
              >
                {w.word}
              </span>
            );
          })}
        </div>
      )}

      {/* 8. CTA final difuminando todo el vídeo + logo circular de la marca + texto corto CTA */}
      {hasCta && ctaProgress > 0 && (
        <AbsoluteFill
          style={{
            backdropFilter: `blur(${Math.round(props.cta.blurPx * ctaProgress)}px)`,
            WebkitBackdropFilter: `blur(${Math.round(props.cta.blurPx * ctaProgress)}px)`,
            backgroundColor: `rgba(0, 0, 0, ${0.46 * ctaProgress})`,
            display: "flex",
            flexDirection: "column",
            justifyContent: "center",
            alignItems: "center",
            gap: 38,
            paddingLeft: 120,
            paddingRight: 120,
            paddingBottom: 140,
            opacity: ctaProgress,
          }}
        >
          <BrandLogoCta
            imageUrl={props.brandWatermark.imageUrl}
            ctaLocalFrame={Math.max(0, frame - ctaStartFrame)}
            fps={fps}
          />
          {props.cta.tokens.length > 0 && (
            <div style={{ transform: `scale(${0.92 + 0.08 * ctaProgress})` }}>
              <StyledTokensBlock
                tokens={props.cta.tokens}
                fontFamily={fontStack}
                fontSize={props.isBebas ? 82 : 68}
                maxWidth={820}
              />
            </div>
          )}
        </AbsoluteFill>
      )}
    </AbsoluteFill>
  );
};
