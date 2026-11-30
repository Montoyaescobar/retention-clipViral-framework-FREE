import hashlib
import json
import subprocess
from pathlib import Path
from typing import Any, Dict, List, Optional

import numpy as np

import config

_MODEL_CACHE: Dict[str, Any] = {}


def _load_audio_16k_mono(video_path: Path) -> np.ndarray:
    """Extrae audio PCM 16kHz mono float32 directamente con FFmpeg (evita incompatibilidades de PyAV)."""
    cmd = [
        "ffmpeg",
        "-nostdin",
        "-threads",
        "0",
        "-i",
        str(video_path),
        "-f",
        "s16le",
        "-ac",
        "1",
        "-acodec",
        "pcm_s16le",
        "-ar",
        "16000",
        "-",
    ]
    proc = subprocess.run(cmd, capture_output=True)
    if proc.returncode != 0:
        raise RuntimeError(f"FFmpeg no pudo extraer el audio de {video_path}: {proc.stderr.decode('utf-8', 'ignore')[-600:]}")
    return np.frombuffer(proc.stdout, np.int16).astype(np.float32) / 32768.0


def _file_fingerprint(video_path: Path) -> str:
    """Genera una huella corta basada en ruta, tamaño y fecha de modificación."""
    stat = video_path.stat()
    raw = f"{video_path.name}|{stat.st_size}|{int(stat.st_mtime)}".encode("utf-8")
    return hashlib.sha1(raw).hexdigest()[:12]


def _get_whisper_model(model_size: str):
    """Carga y reutiliza en memoria el modelo faster-whisper en CPU int8 (estable en Windows sin CUDA 12)."""
    if model_size in _MODEL_CACHE:
        return _MODEL_CACHE[model_size]

    from faster_whisper import WhisperModel

    model = WhisperModel(model_size, device="cpu", compute_type="int8")
    _MODEL_CACHE[model_size] = model
    return model


def transcribe_video(
    video_path: Path,
    source_lang: str = config.DEFAULT_SOURCE_LANG,
    model_size: str = config.DEFAULT_WHISPER_MODEL,
    force: bool = False,
) -> Dict[str, Any]:
    """Transcribe un vídeo con timestamps por palabra usando faster-whisper + caché local."""
    video_path = Path(video_path).resolve()
    if not video_path.exists():
        raise FileNotFoundError(f"No se encontró el vídeo: {video_path}")

    lang_key = source_lang if source_lang and source_lang != "auto" else "auto"
    fp = _file_fingerprint(video_path)
    cache_file = config.CACHE_DIR / f"{fp}_{model_size}_{lang_key}_transcript.json"

    if cache_file.exists() and not force:
        return json.loads(cache_file.read_text(encoding="utf-8"))

    model = _get_whisper_model(model_size)
    lang_arg: Optional[str] = None if lang_key == "auto" else lang_key
    audio = _load_audio_16k_mono(video_path)

    segments_iter, info = model.transcribe(
        audio,
        language=lang_arg,
        word_timestamps=True,
        vad_filter=True,
        vad_parameters={"min_silence_duration_ms": 250},
    )

    segments: List[Dict[str, Any]] = []
    for seg in segments_iter:
        words = []
        if seg.words:
            for w in seg.words:
                word_text = (w.word or "").strip()
                if not word_text:
                    continue
                words.append(
                    {
                        "word": word_text,
                        "start": round(float(w.start), 3),
                        "end": round(float(w.end), 3),
                    }
                )
        text = (seg.text or "").strip()
        if not text:
            continue
        segments.append(
            {
                "start": round(float(seg.start), 3),
                "end": round(float(seg.end), 3),
                "text": text,
                "words": words,
            }
        )

    result = {
        "video": str(video_path),
        "detected_language": getattr(info, "language", lang_key),
        "model": model_size,
        "segments": segments,
    }
    cache_file.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    return result
