"""Motor de locución TTS intercambiable (Kokoro-82M local ONNX + Gemini TTS)."""

from __future__ import annotations

import io
import json
import os
import re
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

import numpy as np
import soundfile as sf

from config import BASE_DIR, DEFAULT_OUTPUT_DIR

KOKORO_DIR = BASE_DIR / "models" / "kokoro"
DEFAULT_KOKORO_MODEL = KOKORO_DIR / "kokoro-v1.0.onnx"
DEFAULT_KOKORO_VOICES = KOKORO_DIR / "voices-v1.0.bin"
DEFAULT_KOKORO_VOICE = os.getenv("KOKORO_VOICE", "em_alex")
SPANISH_VOICES = ("em_alex", "em_santa", "ef_dora")

DEFAULT_GEMINI_TTS_MODEL = os.getenv("GEMINI_TTS_MODEL", "gemini-3.8-flash-tts")
DEFAULT_GEMINI_VOICE = os.getenv("GEMINI_TTS_VOICE", "Charon")


def _slugify(value: str, fallback: str = "escena") -> str:
    clean = re.sub(r"[^a-zA-Z0-9_-]+", "_", value.strip().lower()).strip("_")
    return clean[:40] or fallback


def load_guion_json(plan_path: Path) -> Dict[str, Any]:
    """Carga un guion JSON (acepta formato plano o envuelto en bloque ```json)."""
    raw_text = plan_path.read_text(encoding="utf-8").strip()
    if raw_text.startswith("```"):
        lines = raw_text.splitlines()
        if lines and lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip().startswith("```"):
            lines = lines[:-1]
        raw_text = "\n".join(lines).strip()

    data = json.loads(raw_text)
    if isinstance(data, list):
        return {"clips": data}
    if "plan" in data and isinstance(data["plan"], dict):
        merged = dict(data["plan"])
        for key in ("source", "channel_name", "story_title", "sound_atmosphere"):
            if key in data and key not in merged:
                merged[key] = data[key]
        return merged
    return data


def _create_kokoro_instance(
    model_path: Path = DEFAULT_KOKORO_MODEL,
    voices_path: Path = DEFAULT_KOKORO_VOICES,
) -> Any:
    from kokoro_onnx import Kokoro

    if not model_path.is_file():
        raise FileNotFoundError(
            f"No se encontró el modelo Kokoro ONNX en: {model_path}. "
            "Descarga kokoro-v1.0.onnx en models/kokoro/."
        )
    if not voices_path.is_file():
        raise FileNotFoundError(
            f"No se encontró el banco de voces Kokoro en: {voices_path}. "
            "Descarga voices-v1.0.bin en models/kokoro/."
        )
    return Kokoro(str(model_path), str(voices_path))


def check_kokoro_environment(
    model_path: Path = DEFAULT_KOKORO_MODEL,
    voices_path: Path = DEFAULT_KOKORO_VOICES,
) -> Dict[str, Any]:
    """Verifica dependencias y archivos de Kokoro-82M y lista voces en español disponibles."""
    info: Dict[str, Any] = {
        "kokoro_onnx_ok": False,
        "soundfile_ok": True,
        "model_exists": model_path.is_file(),
        "voices_exists": voices_path.is_file(),
        "model_path": str(model_path),
        "voices_path": str(voices_path),
        "spanish_voices": [],
        "error": "",
    }
    try:
        import kokoro_onnx as _ko  # noqa: F401

        info["kokoro_onnx_ok"] = True
    except Exception as exc:
        info["error"] = str(exc)
        return info

    if info["model_exists"] and info["voices_exists"]:
        try:
            kokoro = _create_kokoro_instance(model_path, voices_path)
            all_voices = list(kokoro.get_voices())
            es_voices = [v for v in all_voices if v.startswith(("ef_", "em_"))]
            info["spanish_voices"] = es_voices or list(SPANISH_VOICES)
        except Exception as exc:
            info["error"] = str(exc)

    return info


def _normalize_samples(samples: np.ndarray) -> np.ndarray:
    arr = np.asarray(samples, dtype=np.float32).reshape(-1)
    if arr.size == 0:
        return arr
    peak = float(np.max(np.abs(arr)))
    if peak > 0.98:
        arr = arr * (0.95 / peak)
    return arr


def synthesize_kokoro_segment(
    kokoro: Any,
    text: str,
    *,
    voice: str = DEFAULT_KOKORO_VOICE,
    speed: float = 1.0,
    lang: str = "es",
) -> Tuple[np.ndarray, int]:
    """Sintetiza un fragmento de texto en español usando Kokoro-82M local."""
    clean_text = " ".join(text.split()).strip()
    if not clean_text:
        raise ValueError("El texto de narración está vacío.")

    samples, sample_rate = kokoro.create(
        text=clean_text,
        voice=voice,
        speed=speed,
        lang=lang,
    )
    return _normalize_samples(samples), int(sample_rate)


def _decode_gemini_audio(raw_bytes: bytes, mime_type: str = "") -> Tuple[np.ndarray, int]:
    """Decodifica audio devuelto por Gemini TTS (WAV/container o PCM L16)."""
    try:
        samples, sample_rate = sf.read(io.BytesIO(raw_bytes), dtype="float32")
        if samples.ndim > 1:
            samples = np.mean(samples, axis=1)
        return _normalize_samples(samples), int(sample_rate)
    except Exception:
        pass

    rate = 24000
    rate_match = re.search(r"rate=(\d+)", mime_type or "")
    if rate_match:
        rate = int(rate_match.group(1))
    pcm = np.frombuffer(raw_bytes, dtype=np.int16).astype(np.float32) / 32768.0
    return _normalize_samples(pcm), rate


def synthesize_gemini_segment(
    client: Any,
    text: str,
    *,
    voice: str = DEFAULT_GEMINI_VOICE,
    voice_tone: str = "",
    model: str = DEFAULT_GEMINI_TTS_MODEL,
) -> Tuple[np.ndarray, int]:
    """Sintetiza un fragmento de texto en español usando Gemini TTS."""
    from google.genai import types

    clean_text = " ".join(text.split()).strip()
    if not clean_text:
        raise ValueError("El texto de narración está vacío.")

    prompt = (
        f"Lee exactamente en español con tono {voice_tone} (sin agregar ni omitir palabras):\n{clean_text}"
        if voice_tone
        else clean_text
    )

    response = client.models.generate_content(
        model=model,
        contents=prompt,
        config=types.GenerateContentConfig(
            response_modalities=["AUDIO"],
            speech_config=types.SpeechConfig(
                voice_config=types.VoiceConfig(
                    prebuilt_voice_config=types.PrebuiltVoiceConfig(
                        voice_name=voice,
                    )
                )
            ),
        ),
    )

    for part in getattr(response, "parts", []) or []:
        inline = getattr(part, "inline_data", None)
        if inline and getattr(inline, "data", None):
            mime = getattr(inline, "mime_type", "") or ""
            return _decode_gemini_audio(inline.data, mime)

    raise RuntimeError("Gemini TTS completó la llamada pero no devolvió datos de audio.")


def concat_audio_segments(
    segments_audio: List[np.ndarray],
    sample_rate: int,
    pause_sec: float = 0.25,
) -> np.ndarray:
    """Concatena audios de escenas insertando una pausa limpia entre fases."""
    if not segments_audio:
        return np.zeros(0, dtype=np.float32)

    pause_samples = max(0, int(round(max(0.0, pause_sec) * sample_rate)))
    silence = np.zeros(pause_samples, dtype=np.float32)

    chunks: List[np.ndarray] = []
    for idx, chunk in enumerate(segments_audio):
        if idx > 0 and pause_samples > 0:
            chunks.append(silence)
        chunks.append(chunk)
    return _normalize_samples(np.concatenate(chunks))


def resolve_output_dir(plan_path: Path, explicit_output_dir: Optional[str]) -> Path:
    if explicit_output_dir:
        return Path(explicit_output_dir).resolve()
    return (DEFAULT_OUTPUT_DIR / plan_path.stem).resolve()


def synthesize_plan(
    plan_data: Dict[str, Any],
    *,
    plan_file: str,
    output_dir: Path,
    engine: str = "kokoro",
    voice: Optional[str] = None,
    speed: float = 1.0,
    pause_sec: float = 0.25,
    log: Callable[[str], None] = print,
) -> Dict[str, Any]:
    """Genera los audios por escena, la pista maestra y locucion.json dentro de <output_dir>/locucion/."""
    raw_clips = plan_data.get("clips") or []
    if not raw_clips:
        raise ValueError("El plan JSON no contiene escenas en 'clips'.")

    indexed = list(enumerate(raw_clips, start=1))
    indexed.sort(key=lambda item: int(item[1].get("scene_order") or item[0]))

    locucion_dir = output_dir / "locucion"
    locucion_dir.mkdir(parents=True, exist_ok=True)

    engine_key = engine.strip().lower()
    if engine_key not in ("kokoro", "gemini"):
        raise ValueError(f"Motor no soportado: {engine}. Usa 'kokoro' o 'gemini'.")

    if engine_key == "kokoro":
        selected_voice = voice or DEFAULT_KOKORO_VOICE
        kokoro = _create_kokoro_instance()
        gemini_client = None
        log(f"Locutor Kokoro-82M listo (voz={selected_voice}, speed={speed}x)")
    else:
        api_key = os.getenv("GEMINI_API_KEY", "").strip()
        if not api_key:
            raise RuntimeError("Falta GEMINI_API_KEY en .env para usar --engine gemini.")
        from google import genai

        selected_voice = voice or DEFAULT_GEMINI_VOICE
        kokoro = None
        gemini_client = genai.Client(api_key=api_key)
        log(f"Locutor Gemini TTS listo (voz={selected_voice})")

    audio_chunks: List[np.ndarray] = []
    segments_meta: List[Dict[str, Any]] = []
    master_sample_rate: Optional[int] = None
    cursor_sec = 0.0

    for fallback_idx, clip in indexed:
        text = str(clip.get("narration") or clip.get("text") or "").strip()
        if not text:
            log(f"Escena {fallback_idx:02d} sin campo 'narration'; omitida.")
            continue

        order = int(clip.get("scene_order") or fallback_idx)
        phase = str(clip.get("phase") or clip.get("category") or f"escena_{order:02d}").strip()
        title = str(clip.get("title") or f"Escena {order:02d}").strip()
        voice_tone = str(clip.get("voice_tone") or "").strip()

        log(f"Sintetizando Escena {order:02d} [{phase}]...")
        if engine_key == "kokoro":
            samples, sr = synthesize_kokoro_segment(
                kokoro,
                text,
                voice=selected_voice,
                speed=speed,
                lang="es",
            )
        else:
            samples, sr = synthesize_gemini_segment(
                gemini_client,
                text,
                voice=selected_voice,
                voice_tone=voice_tone,
            )

        if master_sample_rate is None:
            master_sample_rate = sr
        elif sr != master_sample_rate:
            raise RuntimeError(f"Sample rate inconsistente entre escenas ({sr} vs {master_sample_rate}).")

        file_name = f"escena_{order:02d}_{_slugify(phase)}.wav"
        scene_wav_path = (locucion_dir / file_name).resolve()
        sf.write(str(scene_wav_path), samples, sr)

        duration_sec = round(len(samples) / sr, 3)
        start_sec = round(cursor_sec, 3)
        end_sec = round(start_sec + duration_sec, 3)
        cursor_sec = end_sec + max(0.0, pause_sec)

        audio_chunks.append(samples)
        segments_meta.append(
            {
                "scene_order": order,
                "phase": phase,
                "title": title,
                "voice_tone": voice_tone,
                "text": text,
                "audio_path": str(scene_wav_path),
                "duration_sec": duration_sec,
                "timeline_start_sec": start_sec,
                "timeline_end_sec": end_sec,
            }
        )

    if not audio_chunks or master_sample_rate is None:
        raise ValueError("Ninguna escena del plan tenía texto en 'narration' para locutar.")

    master_audio = concat_audio_segments(audio_chunks, master_sample_rate, pause_sec=pause_sec)
    full_audio_path = (locucion_dir / "locucion_completa.wav").resolve()
    sf.write(str(full_audio_path), master_audio, master_sample_rate)

    total_duration_sec = round(len(master_audio) / master_sample_rate, 3)
    payload: Dict[str, Any] = {
        "plan_file": str(Path(plan_file).resolve()),
        "source": str(plan_data.get("source") or ""),
        "story_title": str(plan_data.get("story_title") or plan_data.get("game_detected") or ""),
        "engine": engine_key,
        "voice": selected_voice,
        "speed": speed,
        "sample_rate": master_sample_rate,
        "pause_sec": pause_sec,
        "total_duration_sec": total_duration_sec,
        "full_audio_path": str(full_audio_path),
        "segments": segments_meta,
    }

    manifest_path = (locucion_dir / "locucion.json").resolve()
    manifest_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    return payload
