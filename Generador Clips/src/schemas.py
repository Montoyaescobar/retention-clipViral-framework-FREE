"""Esquemas Pydantic para las órdenes estructuradas que devuelve Gemini."""

from __future__ import annotations

from typing import List, Optional

from pydantic import BaseModel, Field


class ClipCandidate(BaseModel):
    start_time: str = Field(
        description=(
            "Tiempo de inicio exacto del clip en formato HH:MM:SS o MM:SS "
            "(ejemplo: '00:14:22' o '14:22')."
        )
    )
    end_time: str = Field(
        description=(
            "Tiempo de fin exacto del clip en formato HH:MM:SS o MM:SS "
            "(ejemplo: '00:14:58' o '14:58')."
        )
    )
    source: Optional[str] = Field(
        default=None,
        description="URL o ruta individual del video para esta escena (si difiere del source global).",
    )
    channel_name: Optional[str] = Field(
        default=None,
        description="Nombre del canal/creador específico de esta escena.",
    )
    scene_order: Optional[int] = Field(
        default=None,
        description="Orden narrativo de la escena en la historia.",
    )
    narrative_phase: Optional[str] = Field(
        default=None,
        description="Fase narrativa de la escena.",
    )
    category: str = Field(
        default="gameplay",
        description=(
            "Categoría corta del momento en snake_case, por ejemplo: "
            "'persecucion_policial', 'tiroteo', 'muerte', 'fail', 'explosion', 'accion'."
        ),
    )
    score: int = Field(
        default=8,
        ge=1,
        le=10,
        description="Puntuación de potencial viral y coincidencia con lo pedido (1 a 10).",
    )
    engagement_score: Optional[int] = Field(
        default=None,
        ge=1,
        le=10,
        description="Alias opcional de score usado por el Guionista.",
    )
    title: str = Field(
        default="Momento destacado",
        description="Título corto y llamativo en español (máx. 60 caracteres) para identificar el clip.",
    )
    hook: str = Field(
        default="",
        description="Frase gancho muy corta (3 a 7 palabras) ideal para los primeros 3 segundos.",
    )
    reason: str = Field(
        default="",
        description="Explicación breve de qué ocurre en pantalla y por qué merece ser clip.",
    )
    visual_context: Optional[str] = Field(
        default=None,
        description="Descripción visual de la escena.",
    )
    narration: Optional[str] = Field(
        default=None,
        description="Texto de narración para el Locutor.",
    )
    instagram_caption: str = Field(
        default="",
        description="Descripción lista para Instagram Reels en español con 4 a 6 hashtags relevantes.",
    )
    tiktok_caption: str = Field(
        default="",
        description="Descripción corta y dinámica para TikTok en español con 4 a 6 hashtags relevantes.",
    )


class ClipPlan(BaseModel):
    channel_name: str = Field(
        default="",
        description="Nombre exacto del canal o creador dueño del video original para colocar créditos.",
    )
    game_detected: str = Field(
        default="Gameplay",
        description="Nombre del videojuego identificado en el gameplay.",
    )
    video_summary: str = Field(
        default="",
        description="Resumen breve (2 a 3 frases) del contenido del gameplay.",
    )
    clips: List[ClipCandidate] = Field(
        description="Lista completa de todos los mejores momentos encontrados en orden cronológico."
    )
