import difflib
import hashlib
import json
import re
import time
import unicodedata
from pathlib import Path
from typing import Any, Dict, List

import requests

import config


def _split_sub_segments(segment: Dict[str, Any], max_words: int = 8) -> List[Dict[str, Any]]:
    """Divide segmentos muy largos en sub-frases con sus tiempos exactos para traducir con mayor precisión temporal."""
    words = segment.get("words") or []
    if len(words) <= max_words:
        return [
            {
                "start": float(segment["start"]),
                "end": float(segment["end"]),
                "text": segment["text"].strip(),
                "words": words,
            }
        ]

    sub_segments: List[Dict[str, Any]] = []
    for i in range(0, len(words), max_words):
        chunk = words[i : i + max_words]
        sub_segments.append(
            {
                "start": float(chunk[0]["start"]),
                "end": float(chunk[-1]["end"]),
                "text": " ".join(w["word"] for w in chunk).strip(),
                "words": chunk,
            }
        )
    return sub_segments


def _distribute_word_timings(text: str, start: float, end: float) -> List[Dict[str, Any]]:
    """Reparte los tiempos de forma proporcional a la longitud de cada palabra traducida dentro de [start, end]."""
    raw_words = [w for w in text.strip().split() if w]
    if not raw_words:
        return []

    duration = max(0.15, end - start)
    weights = [max(1, len(w)) for w in raw_words]
    total_weight = sum(weights)

    words_timed: List[Dict[str, Any]] = []
    cursor = start
    for idx, (word, weight) in enumerate(zip(raw_words, weights)):
        if idx == len(raw_words) - 1:
            word_end = end
        else:
            word_end = cursor + duration * (weight / total_weight)
        words_timed.append(
            {
                "word": word,
                "start": round(cursor, 3),
                "end": round(max(cursor + 0.04, word_end), 3),
            }
        )
        cursor = word_end

    return words_timed


def _translate_via_gtx(text: str, source_lang: str, target_lang: str) -> str:
    """Traduce un bloque de texto en una sola petición usando el endpoint ligero Google GTX."""
    resp = requests.get(
        "https://translate.googleapis.com/translate_a/single",
        params={
            "client": "gtx",
            "sl": source_lang,
            "tl": target_lang,
            "dt": "t",
            "q": text,
        },
        timeout=20,
    )
    resp.raise_for_status()
    data = resp.json()
    return "".join(part[0] for part in data[0] if part and part[0])


def _translate_lines_batch(lines: List[str], source_lang: str, target_lang: str) -> List[str]:
    """Traduce una lista de líneas en lotes (1-2 peticiones por clip) con fallbacks confiables."""
    if not lines:
        return []

    results: List[str] = []
    batch: List[str] = []
    batch_chars = 0

    def _flush(cur_batch: List[str]) -> List[str]:
        joined = "\n".join(cur_batch)
        # Intento 1: Google GTX en lote (rápido y estable)
        for attempt in range(2):
            try:
                translated_block = _translate_via_gtx(joined, source_lang, target_lang)
                split_lines = [ln.strip() for ln in translated_block.splitlines()]
                if len(split_lines) == len(cur_batch) and all(split_lines):
                    return split_lines
                # Si cambió el número de líneas, traducir cada frase con GTX
                out: List[str] = []
                for ln in cur_batch:
                    out.append(_translate_via_gtx(ln, source_lang, target_lang).strip() or ln)
                    time.sleep(0.05)
                return out
            except Exception:
                time.sleep(0.5 * (attempt + 1))

        # Intento 2: MyMemoryTranslator (fallback gratuito)
        from deep_translator import MyMemoryTranslator

        src_mm = "en-US" if source_lang == "en" else source_lang
        dst_mm = "es-ES" if target_lang == "es" else target_lang
        mm = MyMemoryTranslator(source=src_mm, target=dst_mm)
        return [mm.translate(ln) or ln for ln in cur_batch]

    for ln in lines:
        if batch and (batch_chars + len(ln) > 1200 or len(batch) >= 20):
            results.extend(_flush(batch))
            batch = []
            batch_chars = 0
        batch.append(ln)
        batch_chars += len(ln) + 1

    if batch:
        results.extend(_flush(batch))

    return results


def prepare_timed_words(
    transcript: Dict[str, Any],
    source_lang: str,
    target_lang: str = config.DEFAULT_TARGET_LANG,
    force: bool = False,
) -> List[Dict[str, Any]]:
    """Devuelve lista de palabras sincronizadas en `target_lang`. Traduce EN->ES solo si difieren los idiomas."""
    detected = (transcript.get("detected_language") or source_lang or "es").lower()
    effective_source = detected if source_lang == "auto" else source_lang.lower()
    effective_target = target_lang.lower()

    segments = transcript.get("segments") or []
    if not segments:
        return []

    # Caso habitual: el vídeo ya está en español (sin traducción)
    if effective_source == effective_target:
        all_words: List[Dict[str, Any]] = []
        for seg in segments:
            seg_words = seg.get("words") or []
            if seg_words:
                all_words.extend(seg_words)
            else:
                all_words.extend(
                    _distribute_word_timings(seg["text"], float(seg["start"]), float(seg["end"]))
                )
        return all_words

    # Caso traducción automática (por ejemplo EN -> ES) con caché
    cache_seed = json.dumps(
        {
            "v": 2,
            "video": transcript.get("video", ""),
            "src": effective_source,
            "dst": effective_target,
            "count": len(segments),
        },
        sort_keys=True,
    ).encode("utf-8")
    cache_hash = hashlib.sha1(cache_seed).hexdigest()[:12]
    cache_file = config.CACHE_DIR / f"{cache_hash}_{effective_source}_to_{effective_target}.json"

    if cache_file.exists() and not force:
        return json.loads(cache_file.read_text(encoding="utf-8"))

    sub_segments: List[Dict[str, Any]] = []
    for seg in segments:
        for sub in _split_sub_segments(seg, max_words=8):
            if sub["text"]:
                sub_segments.append(sub)

    src_lines = [s["text"] for s in sub_segments]
    dst_lines = _translate_lines_batch(src_lines, effective_source, effective_target)

    translated_words: List[Dict[str, Any]] = []
    for sub, text_dst in zip(sub_segments, dst_lines):
        translated_words.extend(
            _distribute_word_timings(text_dst, float(sub["start"]), float(sub["end"]))
        )

    cache_file.write_text(
        json.dumps(translated_words, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return translated_words


def _norm_token(word: str) -> str:
    """Normaliza una palabra (minúsculas, sin tildes ni puntuación) para alineamiento fonético/léxico."""
    decomposed = unicodedata.normalize("NFD", word.lower())
    stripped = "".join(ch for ch in decomposed if unicodedata.category(ch) != "Mn")
    return re.sub(r"[^a-z0-9]", "", stripped)


def _extract_reference_text_from_manifest(manifest_path: Path) -> str:
    """Extrae el texto oficial completo desde locucion.json soportando distintas estructuras habituales."""
    data = json.loads(manifest_path.read_text(encoding="utf-8"))
    if isinstance(data, str):
        return data.strip()
    if isinstance(data, dict):
        for key in ("full_text", "script", "text", "narration", "voiceover_text"):
            val = data.get(key)
            if isinstance(val, str) and val.strip():
                return val.strip()
        for list_key in ("segments", "lines", "scenes", "blocks", "items", "chunks"):
            arr = data.get(list_key)
            if isinstance(arr, list) and arr:
                parts: List[str] = []
                for item in arr:
                    if isinstance(item, str) and item.strip():
                        parts.append(item.strip())
                    elif isinstance(item, dict):
                        for tk in ("text", "display_text", "spoken_text", "narration", "line", "caption"):
                            tv = item.get(tk)
                            if isinstance(tv, str) and tv.strip():
                                parts.append(tv.strip())
                                break
                if parts:
                    return " ".join(parts)
    elif isinstance(data, list):
        parts = []
        for item in data:
            if isinstance(item, str) and item.strip():
                parts.append(item.strip())
            elif isinstance(item, dict):
                for tk in ("text", "display_text", "spoken_text", "narration", "line", "caption"):
                    tv = item.get(tk)
                    if isinstance(tv, str) and tv.strip():
                        parts.append(tv.strip())
                        break
        return " ".join(parts)
    return ""


def align_words_with_reference_manifest(
    timed_words: List[Dict[str, Any]],
    manifest_path: Path,
) -> List[Dict[str, Any]]:
    """Conserva los timestamps exactos de Whisper pero aplica la ortografía y términos gaming oficiales de locucion.json."""
    if not timed_words or not manifest_path.exists():
        return timed_words

    ref_text = _extract_reference_text_from_manifest(manifest_path)
    ref_words = [w for w in ref_text.split() if w.strip()]
    if not ref_words:
        return timed_words

    w_norms = [_norm_token(str(w["word"])) for w in timed_words]
    r_norms = [_norm_token(w) for w in ref_words]

    matcher = difflib.SequenceMatcher(None, w_norms, r_norms, autojunk=False)
    aligned: List[Dict[str, Any]] = []

    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag == "equal":
            for wi, rj in zip(range(i1, i2), range(j1, j2)):
                aligned.append(
                    {
                        "word": ref_words[rj],
                        "start": round(float(timed_words[wi]["start"]), 3),
                        "end": round(float(timed_words[wi]["end"]), 3),
                    }
                )
        elif tag == "replace":
            span_start = float(timed_words[i1]["start"])
            span_end = float(timed_words[i2 - 1]["end"])
            chunk_text = " ".join(ref_words[j1:j2])
            aligned.extend(_distribute_word_timings(chunk_text, span_start, span_end))
        elif tag == "insert":
            # Palabra omitida por Whisper: interpolar limpiamente entre la palabra previa y la siguiente
            prev_end = float(aligned[-1]["end"]) if aligned else (float(timed_words[0]["start"]) if timed_words else 0.0)
            next_start = float(timed_words[i1]["start"]) if i1 < len(timed_words) else prev_end + 0.18 * (j2 - j1)
            span_end = max(prev_end + 0.08 * (j2 - j1), next_start)
            chunk_text = " ".join(ref_words[j1:j2])
            aligned.extend(_distribute_word_timings(chunk_text, prev_end, span_end))
        elif tag == "delete":
            # Ruido o palabra extra detectada por Whisper que no está en el guion oficial -> omitir
            continue

    return aligned or timed_words
