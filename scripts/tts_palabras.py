#!/usr/bin/env python3
"""Genera audio MP3 y marcas de tiempo palabra por palabra usando edge-tts.

Uso:
    python3 scripts/tts_palabras.py texto.txt salida.mp3 palabras.json [voz] [rate]

Ejemplo:
    python3 scripts/tts_palabras.py guion.txt voz.mp3 palabras.json es-MX-JorgeNeural +5%
"""

import asyncio
import json
import sys
from pathlib import Path

import edge_tts


async def synthesize(
    text: str,
    audio_out: Path,
    words_out: Path,
    voice: str = "es-MX-JorgeNeural",
    rate: str = "+0%",
) -> None:
    communicate = edge_tts.Communicate(text=text, voice=voice, rate=rate)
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

    words_out.write_text(
        json.dumps(words, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(f"OK: {audio_out} ({len(words)} palabras -> {words_out})")


def main() -> None:
    if len(sys.argv) < 4:
        print(
            "Uso: python3 scripts/tts_palabras.py <texto.txt> <salida.mp3> <palabras.json> [voz] [rate]",
            file=sys.stderr,
        )
        sys.exit(1)

    text_path = Path(sys.argv[1])
    audio_out = Path(sys.argv[2])
    words_out = Path(sys.argv[3])
    voice = sys.argv[4] if len(sys.argv) > 4 else "es-MX-JorgeNeural"
    rate = sys.argv[5] if len(sys.argv) > 5 else "+0%"

    text = text_path.read_text(encoding="utf-8").strip()
    if not text:
        print("Error: el archivo de texto está vacío.", file=sys.stderr)
        sys.exit(1)

    asyncio.run(synthesize(text, audio_out, words_out, voice=voice, rate=rate))


if __name__ == "__main__":
    main()
