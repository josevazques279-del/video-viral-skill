#!/usr/bin/env python3
"""Genera audio y marcas de tiempo palabra por palabra.

Modos:
  1. Nube (por defecto): usa `edge-tts` (envía el texto al servicio TTS de
     Microsoft y devuelve MP3 + marcas de tiempo exactas por palabra).
  2. Offline mock (`--mock`): genera audio sintético local (WAV o MP3 real vía
     ffmpeg si la salida termina en .mp3) y marcas de tiempo estimadas sin
     conexión a internet.

Uso:
    python3 scripts/tts_palabras.py texto.txt salida.mp3 palabras.json [voz] [rate] [--lang es]
    python3 scripts/tts_palabras.py texto.txt salida.wav palabras.json --mock
"""

import argparse
import asyncio
import json
import math
import re
import struct
import sys
import tempfile
import wave
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import get_lang_config, run_ffmpeg


def _verify_audio_non_empty(audio_path: Path) -> None:
    if not audio_path.exists() or audio_path.stat().st_size <= 0:
        raise RuntimeError(
            f"El archivo de audio generado no existe o está vacío (0 bytes): {audio_path}"
        )


def synthesize_mock(text: str, audio_out: Path, words_out: Path, wps: float = 2.6) -> Path:
    """Genera audio local sintético (sin red) + palabras.json para pruebas.

    Si `audio_out` termina en `.mp3`, codifica un MP3 real usando ffmpeg.
    Si termina en otra extensión distinta de `.wav`, fuerza `.wav` con aviso claro.
    """
    tokens = re.findall(r"\S+", text)
    if not tokens:
        raise ValueError("El texto de entrada está vacío.")

    words = []
    t = 0.15
    step = 1.0 / max(wps, 0.5)
    for tok in tokens:
        dur = max(0.18, min(0.55, step * (0.7 + 0.06 * len(tok))))
        words.append(
            {
                "word": tok,
                "start": round(t, 3),
                "end": round(t + dur * 0.9, 3),
            }
        )
        t += dur

    total_sec = t + 0.35
    sample_rate = 48000
    n_samples = int(total_sec * sample_rate)

    audio_out.parent.mkdir(parents=True, exist_ok=True)
    words_out.parent.mkdir(parents=True, exist_ok=True)

    frames = bytearray()
    for i in range(n_samples):
        sec = i / sample_rate
        env = 0.08 * (0.5 + 0.5 * math.sin(2 * math.pi * 2.0 * sec))
        val = int(32767 * env * math.sin(2 * math.pi * 220.0 * sec))
        frames.extend(struct.pack("<hh", val, val))

    ext = audio_out.suffix.lower()
    final_audio = audio_out

    if ext == ".wav":
        with wave.open(str(final_audio), "wb") as wf:
            wf.setnchannels(2)
            wf.setsampwidth(2)
            wf.setframerate(sample_rate)
            wf.writeframes(bytes(frames))
    elif ext == ".mp3":
        with tempfile.TemporaryDirectory() as tmp:
            tmp_wav = Path(tmp) / "mock.wav"
            with wave.open(str(tmp_wav), "wb") as wf:
                wf.setnchannels(2)
                wf.setsampwidth(2)
                wf.setframerate(sample_rate)
                wf.writeframes(bytes(frames))
            run_ffmpeg(
                [
                    "ffmpeg", "-y",
                    "-i", str(tmp_wav),
                    "-c:a", "libmp3lame",
                    "-b:a", "192k",
                    "-ar", "48000",
                    "-ac", "2",
                    str(final_audio),
                ],
                context="ffmpeg mock mp3",
            )
    else:
        final_audio = audio_out.with_suffix(".wav")
        print(
            f"Aviso: extensión '{ext or '(sin extensión)'}' no soportada en --mock; "
            f"se guardará como WAV en {final_audio}",
            file=sys.stderr,
        )
        with wave.open(str(final_audio), "wb") as wf:
            wf.setnchannels(2)
            wf.setsampwidth(2)
            wf.setframerate(sample_rate)
            wf.writeframes(bytes(frames))

    _verify_audio_non_empty(final_audio)
    words_out.write_text(json.dumps(words, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"OK [mock offline]: {final_audio} ({len(words)} palabras, {total_sec:.2f}s -> {words_out})")
    return final_audio


async def synthesize_edge_tts(
    text: str,
    audio_out: Path,
    words_out: Path,
    voice: str = "es-MX-JorgeNeural",
    rate: str = "+0%",
) -> None:
    """Genera MP3 + palabras.json usando el servicio en la nube de Microsoft (edge-tts)."""
    try:
        import edge_tts
    except ImportError as exc:
        raise RuntimeError(
            "Falta la dependencia 'edge-tts'. Instálala con: pip install -r requirements.txt "
            "(o usa --mock para pruebas 100% offline)."
        ) from exc

    communicate = edge_tts.Communicate(
        text=text,
        voice=voice,
        rate=rate,
        boundary="WordBoundary",
    )
    words = []

    audio_out.parent.mkdir(parents=True, exist_ok=True)
    words_out.parent.mkdir(parents=True, exist_ok=True)

    with audio_out.open("wb") as audio_file:
        async for chunk in communicate.stream():
            if chunk["type"] == "audio":
                audio_file.write(chunk["data"])
            elif chunk["type"] == "WordBoundary":
                start_sec = chunk["offset"] / 10_000_000
                dur_sec = chunk["duration"] / 10_000_000
                words.append(
                    {
                        "word": chunk["text"],
                        "start": round(start_sec, 3),
                        "end": round(start_sec + dur_sec, 3),
                    }
                )

    _verify_audio_non_empty(audio_out)

    if len(words) == 0:
        raise RuntimeError(
            "edge-tts no devolvió marcas de tiempo WordBoundary (0 palabras recibidas). "
            "Verifica la voz seleccionada, la conectividad o la versión de edge-tts."
        )

    words_out.write_text(json.dumps(words, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"OK [edge-tts nube]: {audio_out} ({len(words)} palabras -> {words_out})")


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Genera locución y timestamps por palabra (edge-tts en nube o --mock offline)."
    )
    parser.add_argument("text_file", type=Path, help="Archivo .txt con la locución.")
    parser.add_argument("audio_out", type=Path, help="Ruta de salida del audio (.mp3 o .wav).")
    parser.add_argument("words_out", type=Path, help="Ruta de salida del JSON de palabras.")
    parser.add_argument("voice", nargs="?", default=None, help="Voz de edge-tts (si se omite, usa la de --lang).")
    parser.add_argument("rate", nargs="?", default=None, help="Velocidad posicional de edge-tts (ej. +5%).")
    parser.add_argument("--rate", dest="rate_opt", default=None, help="Velocidad de edge-tts (admite negativos como -5%).")
    parser.add_argument("--lang", default="es", help="Idioma por defecto para voz (es, en).")
    parser.add_argument(
        "--mock",
        action="store_true",
        help="Modo offline de prueba (no llama a Microsoft edge-tts).",
    )
    # Normalizar `--rate -5%` -> `--rate=-5%` para que argparse no confunda valores negativos con flags
    normalized: list[str] = []
    i = 0
    while i < len(argv):
        if argv[i] == "--rate" and i + 1 < len(argv):
            normalized.append(f"--rate={argv[i + 1]}")
            i += 2
        else:
            normalized.append(argv[i])
            i += 1
    return parser.parse_args(normalized)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(sys.argv[1:] if argv is None else argv)
    if not args.text_file.exists():
        print(f"Error: no existe el archivo {args.text_file}", file=sys.stderr)
        return 1

    text = args.text_file.read_text(encoding="utf-8").strip()
    if not text:
        print("Error: el archivo de texto está vacío.", file=sys.stderr)
        return 1

    lang_cfg = get_lang_config(args.lang)
    voice = args.voice or lang_cfg["default_voice"]
    rate = args.rate_opt if args.rate_opt is not None else (args.rate if args.rate is not None else "+0%")

    if args.mock:
        synthesize_mock(text, args.audio_out, args.words_out)
    else:
        asyncio.run(
            synthesize_edge_tts(
                text,
                args.audio_out,
                args.words_out,
                voice=voice,
                rate=rate,
            )
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
