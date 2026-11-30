from pathlib import Path
from typing import Any, List, Literal, Optional, Union
from pydantic import BaseModel, Field, field_validator

import config
from src.text_utils import parse_timestamp


class SubtitleStyle(BaseModel):
    font_name: str = config.DEFAULT_FONT_NAME
    font_size: int = config.SUBTITLE_FONT_SIZE
    short_font_size: int = config.SUBTITLE_SHORT_FONT_SIZE
    primary_color: str = config.DEFAULT_PRIMARY_COLOR
    highlight_color: str = config.DEFAULT_HIGHLIGHT_COLOR
    money_highlight_color: str = config.COLOR_MONEY
    outline_color: str = config.DEFAULT_OUTLINE_COLOR
    outline_width: int = 8
    shadow_depth: int = 4
    margin_x: int = config.SUBTITLE_MARGIN_X
    position_y: int = config.SUBTITLE_Y_POS
    words_per_chunk: int = config.WORDS_PER_CHUNK
    uppercase: bool = True
    float_px: int = config.SUBTITLE_FLOAT_PX
    fade_ms: int = config.SUBTITLE_FADE_MS
    # Alias opcionales del formato edicion/*.json
    font_size_px: Optional[int] = None
    short_block_font_size_px: Optional[int] = None
    y_px: Optional[int] = None
    max_width_px: Optional[int] = None

    def resolved_y(self) -> int:
        return int(self.y_px) if self.y_px is not None else int(self.position_y)

    def resolved_font_size(self) -> int:
        return int(self.font_size_px) if self.font_size_px is not None else int(self.font_size)

    def resolved_short_font_size(self) -> int:
        return int(self.short_block_font_size_px) if self.short_block_font_size_px is not None else int(self.short_font_size)

    def resolved_margin_x(self) -> int:
        if self.max_width_px is not None:
            return max(90, int((config.VIDEO_WIDTH - int(self.max_width_px)) / 2))
        return int(self.margin_x)


class ZoomEffect(BaseModel):
    start: float
    end: float
    scale: float = Field(default=1.18, ge=1.02, le=2.0)
    focus: Literal["center", "top", "bottom", "left", "right"] = "center"

    @field_validator("start", "end", mode="before")
    @classmethod
    def _parse_ts(cls, v: Any) -> float:
        return parse_timestamp(v)


class ReactionSticker(BaseModel):
    image_path: str
    position: Literal["left", "right", "top_left", "top_right", "bottom_left", "bottom_right"] = "right"
    size_px: int = Field(default=config.REACTION_STICKER_SIZE_PX, ge=80, le=360)


class OverlayStyle(BaseModel):
    """Estilo del Hook superior, incluyendo personaje skull opcional (overlay_style.reaction)."""

    font_family: Optional[str] = None
    font_size_px: Optional[int] = None
    max_width_px: Optional[int] = None
    y_px: Optional[int] = None
    base_color: str = "#FFFFFF"
    reaction: Optional[ReactionSticker] = None


class CalloutEffect(BaseModel):
    """Soporta todos los tipos de señalamientos: box, circle, arrow, highlight y label, + sticker de reacción opcional."""

    type: Literal["box", "circle", "arrow", "highlight", "label"] = "box"
    label: Optional[str] = None
    start: float
    end: float
    x_pct: float = Field(default=50.0, ge=0.0, le=100.0)
    y_pct: float = Field(default=50.0, ge=0.0, le=100.0)
    width_pct: float = Field(default=24.0, ge=2.0, le=100.0)
    height_pct: float = Field(default=10.0, ge=2.0, le=100.0)
    color: str = "#FFE600"
    reaction: Optional[ReactionSticker] = None

    @field_validator("start", "end", mode="before")
    @classmethod
    def _parse_ts(cls, v: Any) -> float:
        return parse_timestamp(v)


class BottomLogoConfig(BaseModel):
    image_path: str
    x_px: int = 540
    y_px: int = 1620
    max_width_px: int = 360
    opacity: float = Field(default=1.0, ge=0.05, le=1.0)


class CreditsConfig(BaseModel):
    text: str
    position: str = "side_of_gameplay"
    x_pct: float = 94.0
    y_pct: float = 76.0
    font_size_px: int = 18
    opacity: float = Field(default=0.75, ge=0.1, le=1.0)
    color: str = "#FFFFFF"


class PipZoomEffect(BaseModel):
    """Ventana flotante PiP en vivo en Remotion (<OffthreadVideo> dentro de <Sequence>)."""

    start: float
    end: float
    source_x_pct: float = 50.0
    source_y_pct: float = 50.0
    zoom_scale: float = Field(default=2.8, ge=1.2, le=6.0)
    window_x_pct: float = 74.0
    window_y_pct: float = 27.0
    window_width_pct: float = 36.0
    window_height_pct: float = 18.0
    label: Optional[str] = None
    border_color: str = "#00E5FF"
    show_connector: bool = True

    @field_validator("start", "end", mode="before")
    @classmethod
    def _parse_ts(cls, v: Any) -> float:
        return parse_timestamp(v)


class CameraEffect(BaseModel):
    """Efectos de cámara en Remotion (ej. screen_shake en impactos)."""

    type: Literal["screen_shake"] = "screen_shake"
    start: float
    end: float
    intensity: Literal["low", "medium", "high"] = "medium"

    @field_validator("start", "end", mode="before")
    @classmethod
    def _parse_ts(cls, v: Any) -> float:
        return parse_timestamp(v)


class MagnifierEffect(BaseModel):
    """Ventana flotante / lupa en vivo en Remotion usando <OffthreadVideo> dentro de <Sequence>."""

    start: float
    end: float
    label: Optional[str] = None
    source_x_pct: float = Field(default=10.0, ge=0.0, le=100.0)
    source_y_pct: float = Field(default=60.0, ge=0.0, le=100.0)
    target_x_pct: float = Field(default=74.0, ge=10.0, le=90.0)
    target_y_pct: float = Field(default=44.0, ge=15.0, le=85.0)
    size_px: int = Field(default=300, ge=140, le=520)
    zoom: float = Field(default=2.8, ge=1.4, le=6.0)
    shape: Literal["circle", "rounded"] = "circle"
    color: str = "#00E5FF"

    @field_validator("start", "end", mode="before")
    @classmethod
    def _parse_ts(cls, v: Any) -> float:
        return parse_timestamp(v)


class SfxEffect(BaseModel):
    """Efecto de sonido puntual en Remotion (<Sequence><Audio ... /></Sequence>)."""

    path: str
    start: float
    volume: float = Field(default=0.35, ge=0.0, le=1.5)
    purpose: Optional[str] = None

    @field_validator("start", mode="before")
    @classmethod
    def _parse_ts(cls, v: Any) -> float:
        return parse_timestamp(v)


class SceneItem(BaseModel):
    """Escena individual para historias narradas multi-escena (mode: 'narrative_story')."""

    scene_index: Optional[int] = None
    video_file: str
    trim_start_sec: float = Field(default=0.0, ge=0.0)
    duration_sec: float = Field(gt=0.0)
    playback_rate: float = Field(default=1.0, ge=0.25, le=4.0)
    transition_in: Literal["cut", "fade", "whoosh_zoom"] = "cut"

    @field_validator("trim_start_sec", "duration_sec", mode="before")
    @classmethod
    def _parse_ts(cls, v: Any) -> float:
        return parse_timestamp(v)


class VoiceoverTrackConfig(BaseModel):
    """Pista principal de locución en español (Kokoro-82M) para historias narradas."""

    full_audio_path: str
    subtitles_reference_manifest: Optional[str] = None
    volume: float = Field(default=1.0, ge=0.0, le=2.0)
    duration_sec: Optional[float] = None


class EpicMusicConfig(BaseModel):
    music_path: str
    start_sec: float = 36.0
    music_offset_sec: float = 0.0
    volume: float = Field(default=0.72, ge=0.05, le=1.5)
    fade_in_sec: float = 1.2
    epic_filter: bool = True


class SpeedupSegmentConfig(BaseModel):
    start_sec: float
    end_sec: float
    speed: float = Field(default=2.5, ge=1.5, le=4.0)
    top_title: str = ""
    mid_title: str = ""
    bottom_question: str = ""


class PublicationJob(BaseModel):
    """Esquema compatible con Generador Clips/output/<proyecto>/edicion/*.json (y publicaciones/*.json)."""

    platform: str
    clip_index: int = 1
    mode: Literal["clip", "narrative_story"] = "clip"
    video_file: Optional[str] = None
    scenes: List[SceneItem] = Field(default_factory=list)
    voiceover_track: Optional[VoiceoverTrackConfig] = None
    gameplay_audio_volume: Optional[float] = Field(default=None, ge=0.0, le=1.5)
    subtitles_source: Literal["gameplay", "voiceover"] = "gameplay"
    title: str = ""
    overlay_text: str = ""
    overlay_style: Optional[OverlayStyle] = None
    visual_callout: Optional[Union[str, List[CalloutEffect], dict]] = None
    caption: str = ""
    hashtags: List[str] = Field(default_factory=list)
    cta: str = ""
    cta_overlay: Optional[str] = None
    best_posting_tip: Optional[str] = None
    pinned_comment_idea: Optional[str] = None

    # Controles técnicos de edición
    source_lang: Optional[str] = None
    target_lang: str = config.DEFAULT_TARGET_LANG
    subtitles_enabled: bool = True
    hook_enabled: bool = True
    cta_enabled: bool = True
    cta_duration: float = config.DEFAULT_CTA_DURATION
    subtitle_style: SubtitleStyle = Field(default_factory=SubtitleStyle)
    zooms: List[ZoomEffect] = Field(default_factory=list)
    callouts: List[CalloutEffect] = Field(default_factory=list)
    audio_normalize: bool = True
    bgm_path: Optional[str] = None
    bgm_volume: float = Field(default=0.12, ge=0.0, le=1.0)
    font_file: Optional[str] = None
    brand_watermark: bool = config.BRAND_WATERMARK_ENABLED
    brand_handle: Optional[str] = None
    channel_name: Optional[str] = None
    series_badge: Optional[str] = None
    bottom_logo: Optional[BottomLogoConfig] = None
    credits: Optional[CreditsConfig] = None
    magnifiers: List[MagnifierEffect] = Field(default_factory=list)
    pip_zooms: List[PipZoomEffect] = Field(default_factory=list)
    camera_effects: List[CameraEffect] = Field(default_factory=list)
    sfx: List[SfxEffect] = Field(default_factory=list)
    bgm_start_sec: float = 0.0
    epic_music: Optional[EpicMusicConfig] = None
    speedup_segment: Optional[SpeedupSegmentConfig] = None

    def resolved_font_file(self) -> Path:
        """Resuelve el archivo .ttf a usar (soporta font_file o font_family='Bebas Neue' en overlay_style/subtitle_style)."""
        if self.font_file:
            p = Path(self.font_file)
            if p.is_dir():
                ttfs = sorted(p.glob("*.ttf"))
                if ttfs:
                    return ttfs[0].resolve()
            if p.exists():
                return p.resolve()
        fam_candidates = [
            self.overlay_style.font_family if self.overlay_style else None,
            self.subtitle_style.font_name,
        ]
        if any(f and "bebas" in f.lower() for f in fam_candidates) and config.BEBAS_FONT_FILE.exists():
            return config.BEBAS_FONT_FILE.resolve()
        return config.HOOK_FONT_FILE.resolve()

    def resolved_fonts_dir(self) -> Path:
        return self.resolved_font_file().parent

    def normalized_platform(self) -> Literal["instagram", "tiktok"]:
        p = self.platform.lower().strip()
        if "tiktok" in p or p == "tt":
            return "tiktok"
        return "instagram"

    def resolved_cta(self) -> str:
        """Usa `cta_overlay` si viene definido; si no, usa `cta`."""
        return (self.cta_overlay or self.cta or "").strip()

    def is_narrative_story(self) -> bool:
        """Indica si el JSON corresponde a una historia narrada multi-escena."""
        return self.mode == "narrative_story" or bool(self.scenes)

    def is_square_1x1(self) -> bool:
        """Detecta si el layout usa gameplay 1:1 centrado (1080x1080 en y=420..1500)."""
        hook_y = self.overlay_style.y_px if (self.overlay_style and self.overlay_style.y_px is not None) else None
        sub_y = self.subtitle_style.resolved_y()
        return self.is_narrative_story() or (hook_y is not None and hook_y <= 360) or (sub_y >= 1500)

    def resolved_hook_y(self) -> int:
        if self.overlay_style and self.overlay_style.y_px is not None:
            return int(self.overlay_style.y_px)
        return 280 if self.is_square_1x1() else config.HOOK_Y_POS

    def resolved_hook_font_size(self) -> int:
        if self.overlay_style and self.overlay_style.font_size_px is not None:
            return int(self.overlay_style.font_size_px)
        return config.HOOK_FONT_SIZE

    def resolved_hook_max_width(self) -> int:
        if self.overlay_style and self.overlay_style.max_width_px is not None:
            return int(self.overlay_style.max_width_px)
        return config.HOOK_MAX_WIDTH

    def _resolve_media_path(self, raw_path: str) -> Path:
        p = Path(raw_path)
        if p.is_absolute() and p.exists():
            return p.resolve()
        candidate = (config.GENERATOR_BASE_DIR / p).resolve()
        if candidate.exists():
            return candidate
        return p.resolve()

    def resolved_voiceover_path(self) -> Optional[Path]:
        if self.voiceover_track is None or not self.voiceover_track.full_audio_path:
            return None
        return self._resolve_media_path(self.voiceover_track.full_audio_path)

    def resolved_subtitles_manifest_path(self) -> Optional[Path]:
        if self.voiceover_track is None or not self.voiceover_track.subtitles_reference_manifest:
            return None
        return self._resolve_media_path(self.voiceover_track.subtitles_reference_manifest)

    def resolved_scene_video_path(self, scene: SceneItem) -> Path:
        return self._resolve_media_path(scene.video_file)

    def resolved_video_path(self) -> Path:
        """Resuelve rutas absolutas o relativas a Generador Clips/ (soporta fallback a scenes[0])."""
        if self.video_file:
            return self._resolve_media_path(self.video_file)
        if self.scenes:
            return self._resolve_media_path(self.scenes[0].video_file)
        raise FileNotFoundError("El JSON no especifica 'video_file' ni 'scenes[]'.")

    def resolved_callouts(self) -> List[CalloutEffect]:
        """Combina `callouts` explícitos y `visual_callout` si viene estructurado con timestamps."""
        items = list(self.callouts)
        if isinstance(self.visual_callout, list):
            items.extend(self.visual_callout)
        elif isinstance(self.visual_callout, dict):
            if "callouts" in self.visual_callout and isinstance(self.visual_callout["callouts"], list):
                items.extend(CalloutEffect(**c) for c in self.visual_callout["callouts"])
            elif "start" in self.visual_callout and "end" in self.visual_callout:
                items.append(CalloutEffect(**self.visual_callout))
        return items

    def resolved_zooms(self) -> List[ZoomEffect]:
        """Combina `zooms` explícitos y los que vengan dentro de `visual_callout` estructurado."""
        items = list(self.zooms)
        if isinstance(self.visual_callout, dict) and isinstance(self.visual_callout.get("zooms"), list):
            items.extend(ZoomEffect(**z) for z in self.visual_callout["zooms"])
        return items
