"""Limpieza de timestamps, padding, filtrado y desduplicación de clips."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import List, Optional

from src.schemas import ClipCandidate


@dataclass
class PlannedClip:
    index: int
    start_sec: float
    end_sec: float
    category: str
    score: int
    title: str
    hook: str
    reason: str
    instagram_caption: str
    tiktok_caption: str
    source: str = ""
    channel_name: str = ""
    scene_order: Optional[int] = None
    narration: str = ""
    visual_context: str = ""

    @property
    def duration(self) -> float:
        return max(0.0, self.end_sec - self.start_sec)

    @property
    def slug(self) -> str:
        clean = re.sub(r"[^a-zA-Z0-9áéíóúÁÉÍÓÚñÑ\s_-]", "", self.title.lower())
        clean = (
            clean.replace("á", "a")
            .replace("é", "e")
            .replace("í", "i")
            .replace("ó", "o")
            .replace("ú", "u")
            .replace("ñ", "n")
        )
        clean = re.sub(r"[\s-]+", "_", clean).strip("_")
        return clean[:42] or f"clip_{self.index:02d}"


def parse_timestamp(value: str) -> float:
    """Convierte 'HH:MM:SS', 'MM:SS' o segundos en texto a segundos (float)."""
    raw = str(value).strip().replace(",", ".")
    if not raw:
        raise ValueError("Timestamp vacío")

    # Si viene solo en segundos (ej. "845" o "845.5")
    if ":" not in raw:
        return max(0.0, float(raw))

    parts = [float(p) for p in raw.split(":")]
    if len(parts) == 2:
        minutes, seconds = parts
        return max(0.0, minutes * 60.0 + seconds)
    if len(parts) == 3:
        hours, minutes, seconds = parts
        return max(0.0, hours * 3600.0 + minutes * 60.0 + seconds)

    raise ValueError(f"Formato de timestamp no reconocido: {value!r}")


def format_timestamp(seconds: float) -> str:
    """Formatea segundos a HH:MM:SS."""
    total = max(0, int(round(seconds)))
    hours, rem = divmod(total, 3600)
    minutes, secs = divmod(rem, 60)
    return f"{hours:02d}:{minutes:02d}:{secs:02d}"


def _overlap_ratio(a_start: float, a_end: float, b_start: float, b_end: float) -> float:
    inter = max(0.0, min(a_end, b_end) - max(a_start, b_start))
    if inter <= 0.0:
        return 0.0
    shortest = min(a_end - a_start, b_end - b_start)
    return inter / shortest if shortest > 0 else 0.0


def build_clip_schedule(
    candidates: List[ClipCandidate],
    *,
    min_score: int = 7,
    pad_before: float = 2.0,
    pad_after: float = 2.0,
    min_duration: float = 8.0,
    max_duration: float = 120.0,
    video_duration: Optional[float] = None,
    max_clips: int = 0,
) -> List[PlannedClip]:
    """Filtra, ajusta márgenes, desduplica y ordena los clips propuestos por Gemini."""
    normalized: List[PlannedClip] = []

    for cand in candidates:
        effective_score = cand.engagement_score if cand.engagement_score is not None else cand.score
        if effective_score < min_score:
            continue
        try:
            start = parse_timestamp(cand.start_time)
            end = parse_timestamp(cand.end_time)
        except ValueError:
            continue

        if end <= start:
            continue

        clip_source = (cand.source or "").strip()
        start = max(0.0, start - pad_before)
        end = end + pad_after
        # Solo recortar contra video_duration si el clip pertenece al video principal (o no trae source propio)
        if video_duration and video_duration > 0 and not clip_source:
            end = min(video_duration, end)

        duration = end - start
        if duration < min_duration:
            # Extender suavemente si quedó apenas por debajo del mínimo
            extra = (min_duration - duration) / 2.0
            start = max(0.0, start - extra)
            end = start + min_duration
            if video_duration and video_duration > 0 and not clip_source:
                end = min(video_duration, end)

        if (end - start) > max_duration:
            end = start + max_duration

        if end <= start:
            continue

        effective_category = cand.category.strip()
        if effective_category == "gameplay" and cand.narrative_phase:
            effective_category = cand.narrative_phase.strip()
        effective_reason = cand.reason.strip() or (cand.visual_context or "").strip()

        normalized.append(
            PlannedClip(
                index=0,
                start_sec=round(start, 2),
                end_sec=round(end, 2),
                category=effective_category or "gameplay",
                score=effective_score,
                title=cand.title.strip(),
                hook=cand.hook.strip(),
                reason=effective_reason,
                instagram_caption=cand.instagram_caption.strip(),
                tiktok_caption=cand.tiktok_caption.strip(),
                source=clip_source,
                channel_name=(cand.channel_name or "").strip(),
                scene_order=cand.scene_order,
                narration=(cand.narration or "").strip(),
                visual_context=(cand.visual_context or "").strip(),
            )
        )

    # Desduplicar solo clips del mismo source que se solapen demasiado (>45%), conservando el de mayor puntaje
    by_score = sorted(normalized, key=lambda c: (-c.score, c.start_sec))
    selected: List[PlannedClip] = []
    for clip in by_score:
        is_dup = any(
            (clip.source == existing.source)
            and _overlap_ratio(clip.start_sec, clip.end_sec, existing.start_sec, existing.end_sec)
            >= 0.45
            for existing in selected
        )
        if not is_dup:
            selected.append(clip)

    # Limitar cantidad solo si el usuario definió --max-clips > 0
    if max_clips > 0:
        selected = selected[:max_clips]

    # Orden final: respeta scene_order si viene en el JSON; si no, orden cronológico
    if any(c.scene_order is not None for c in selected):
        selected.sort(key=lambda c: (c.scene_order is None, c.scene_order or 0, c.start_sec))
    else:
        selected.sort(key=lambda c: c.start_sec)
    for idx, clip in enumerate(selected, start=1):
        clip.index = idx

    return selected
