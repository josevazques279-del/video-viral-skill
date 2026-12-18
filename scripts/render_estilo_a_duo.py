#!/usr/bin/env python3
"""Pipeline ejecutable Estilo A — Dúo Animado con Imágenes IA + Lip-Sync + Monitor Vivo.

Genera un video vertical 9:16 (1080x1920 @ 30fps) de diálogo entre dos personajes
(TÚ sentado en la silla derecha + IA sobre la mesa izquierda-centro) con:
- Encuadre calibrado a `templates/estilo-a-duo/sprites/bg_desk.jpg` y sombras de contacto suaves.
- Monitor iMac vivo (textura 600x440 deformada en perspectiva sobre las 4 esquinas exactas
  y transformada con el mismo zoom del fondo para cero desfase + reflejo diagonal sutil).
- 2 voces reales distintas (`edge-tts`) con recorte de silencios iniciales, música lo-fi
  con sidechain ducking y normalización -14 LUFS / -1.5 dBTP (48 kHz).
- Lip-sync por Rhubarb (si está instalado) o envolvente RMS real de cada WAV + rebote
  squash & stretch de la mascota IA.
- Pastillas HUD sin emojis rotos (saneadas para fuentes Linux/DejaVu) y subtítulos karaoke
  en zona segura inferior (`y ≈ 0.815 * H`).
- Generación de `preview_frame.png` para verificación visual + `qc_check.py` automático.

Nota: `--mock-tts` es EXCLUSIVO para pruebas offline automatizadas; en renders finales
usa siempre voces reales (sin `--mock-tts`).
"""

from __future__ import annotations

import argparse
import asyncio
import json
import math
import re
import shutil
import subprocess
import sys
import wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

SCRIPTS_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPTS_DIR.parent
DEFAULT_SPRITES_DIR = REPO_ROOT / "templates" / "estilo-a-duo" / "sprites"

if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from _common import (  # noqa: E402
    append_history_entry,
    check_duplicate,
    load_history,
    run_ffmpeg,
    slugify,
)

# --- Constantes de composición calibradas a bg_desk.jpg (1080x1920 cover-crop) ---
HUMAN_TARGET_H_FRAC = 0.36
HUMAN_CENTER_X_FRAC = 0.77
HUMAN_BOTTOM_Y_FRAC = 0.81
HUMAN_SHADOW_CENTER_FRAC = (0.77, 0.745)
HUMAN_SHADOW_RADII_FRAC = (0.135, 0.022)

AI_TARGET_H_FRAC = 0.145
AI_CENTER_X_FRAC = 0.285
AI_BOTTOM_Y_FRAC = 0.678
AI_SHADOW_CENTER_FRAC = (0.285, 0.670)
AI_SHADOW_RADII_FRAC = (0.088, 0.014)

# Esquinas exactas del monitor iMac en bg_desk.jpg (referencia 1080x1920 cover-crop)
IMAC_CORNERS_REF = [
    (258.0, 761.0),   # Superior izquierda
    (597.0, 782.0),   # Superior derecha
    (606.0, 1020.0),  # Inferior derecha
    (272.0, 1062.0),  # Inferior izquierda
]
IMAC_TEX_SIZE = (600, 440)

CAPTION_Y_FRAC = 0.815

# Sustitución segura de emojis para evitar cuadritos vacíos [] en fuentes Linux (DejaVu/Liberation)
_EMOJI_MAP = {
    "🚨": "[ALERTA]",
    "⚠️": "[!]",
    "⚠": "[!]",
    "⚡": ">>",
    "🚀": ">>",
    "✅": "[OK]",
    "✔": "[OK]",
    "❌": "[X]",
    "💬": "",
    "👀": "",
    "🔥": "",
    "🎬": "",
    "🤖": "IA",
    "💻": "",
    "🎯": "",
}
_UNSUPPORTED_EMOJI_RE = re.compile(
    "["
    "\U0001F300-\U0001FAFF"
    "\U00002600-\U000027BF"
    "\U0000FE0E-\U0000FE0F"
    "\U0000200D"
    "]+",
    flags=re.UNICODE,
)


def sanitize_hud_text(text: str) -> str:
    """Elimina o sustituye emojis no soportados por fuentes del sistema (evita cuadritos [])."""
    out = text
    for emo, repl in _EMOJI_MAP.items():
        out = out.replace(emo, repl)
    out = _UNSUPPORTED_EMOJI_RE.sub("", out)
    out = re.sub(r"\s{2,}", " ", out).strip()
    return out


def _find_bold_font(custom_font: str | None = None) -> str | None:
    if custom_font and Path(custom_font).exists():
        return custom_font
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf",
        "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
        "/Library/Fonts/Arial Bold.ttf",
        "C:/Windows/Fonts/arialbd.ttf",
        "C:/Windows/Fonts/segoeuib.ttf",
    ]
    for p in candidates:
        if Path(p).exists():
            return p
    return None


def _find_mono_font() -> str | None:
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationMono-Bold.ttf",
        "/System/Library/Fonts/Menlo.ttc",
        "C:/Windows/Fonts/consolab.ttf",
    ]
    for p in candidates:
        if Path(p).exists():
            return p
    return _find_bold_font()


def _load_font(font_path: str | None, size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    if font_path:
        try:
            return ImageFont.truetype(font_path, max(10, int(size)))
        except OSError:
            pass
    return ImageFont.load_default()


def validate_dialogue(data: dict) -> list[str]:
    errs: list[str] = []
    lines = data.get("lines")
    if not isinstance(lines, list) or len(lines) == 0:
        errs.append("'lines' debe ser una lista no vacía de turnos de diálogo.")
    else:
        for i, ln in enumerate(lines):
            if not isinstance(ln, dict):
                errs.append(f"lines[{i}] debe ser un objeto JSON.")
                continue
            if not str(ln.get("speaker", "")).strip():
                errs.append(f"lines[{i}] requiere 'speaker'.")
            if not str(ln.get("text", "")).strip():
                errs.append(f"lines[{i}] requiere 'text'.")
    dur = data.get("target_duration_sec", 30)
    if not isinstance(dur, (int, float)) or not math.isfinite(dur) or dur <= 0 or dur > 180:
        errs.append("'target_duration_sec' debe ser un número entre 1 y 180.")
    return errs


def _probe_duration(path: Path) -> float:
    proc = run_ffmpeg(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "format=duration",
            "-of",
            "csv=p=0",
            str(path),
        ],
        context="ffprobe duration",
    )
    return float(proc.stdout.strip())


async def _synth_line_edge_tts(
    text: str, voice: str, rate: str, mp3_out: Path, cursor: float
) -> list[dict]:
    import edge_tts

    comm = edge_tts.Communicate(text, voice, rate=rate, boundary="WordBoundary")
    words: list[dict] = []
    audio_chunks = 0
    with mp3_out.open("wb") as f:
        async for ch in comm.stream():
            if ch["type"] == "audio":
                f.write(ch["data"])
                audio_chunks += 1
            elif ch["type"] == "WordBoundary":
                words.append(
                    {
                        "t": ch["text"],
                        "s": round(cursor + ch["offset"] / 1e7, 3),
                        "e": round(cursor + (ch["offset"] + ch["duration"]) / 1e7, 3),
                    }
                )
    if audio_chunks == 0 or not mp3_out.exists() or mp3_out.stat().st_size < 100:
        raise RuntimeError(f"edge-tts no produjo audio válido para: {text!r}")
    if not words:
        raise RuntimeError(f"edge-tts devolvió 0 palabras (WordBoundary) para: {text!r}")
    return words


def _synth_line_mock(
    text: str, is_ai: bool, wav_out: Path, cursor: float
) -> tuple[list[dict], float]:
    tokens = [tok for tok in text.split() if tok.strip()]
    dur = max(1.0, len(tokens) * 0.28)
    freq = 330 if is_ai else 220
    expr = f"0.35*sin(2*PI*{freq}*t)*(0.55+0.45*sin(2*PI*5.5*t))"
    run_ffmpeg(
        [
            "ffmpeg",
            "-y",
            "-loglevel",
            "error",
            "-f",
            "lavfi",
            "-i",
            f"aevalsrc='{expr}':s=48000:d={dur:.3f}",
            "-ar",
            "48000",
            "-ac",
            "2",
            str(wav_out),
        ],
        context="mock duo line",
    )
    step = dur / max(1, len(tokens))
    words = []
    for idx, tok in enumerate(tokens):
        ws = cursor + idx * step
        we = cursor + (idx + 1) * step * 0.92
        words.append({"t": tok, "s": round(ws, 3), "e": round(we, 3)})
    return words, dur


def build_audio_and_timeline(
    dialogue: dict,
    audio_dir: Path,
    *,
    mock_tts: bool = False,
    music_path: Path | None = None,
) -> tuple[Path, dict]:
    audio_dir.mkdir(parents=True, exist_ok=True)
    human_name = str(dialogue.get("human_name", "TÚ")).strip()
    human_voice = str(dialogue.get("human_voice", "es-MX-JorgeNeural")).strip()
    ai_voice = str(dialogue.get("ai_voice", "es-ES-AlvaroNeural")).strip()

    timeline_lines: list[dict] = []
    wav_parts: list[Path] = []
    cursor = 0.20

    open_sil = audio_dir / "sil_open.wav"
    run_ffmpeg(
        [
            "ffmpeg",
            "-y",
            "-loglevel",
            "error",
            "-f",
            "lavfi",
            "-i",
            "anullsrc=r=48000:cl=stereo",
            "-t",
            f"{cursor:.3f}",
            str(open_sil),
        ],
        context="opening silence",
    )
    wav_parts.append(open_sil)

    for idx, item in enumerate(dialogue["lines"]):
        speaker = str(item["speaker"]).strip()
        is_human = speaker.upper() == human_name.upper() or speaker.upper() in {"TÚ", "TU", "HUMANO", "HUMAN"}
        voice = str(item.get("voice") or (human_voice if is_human else ai_voice))
        rate = str(item.get("rate", "+10%"))
        text = str(item["text"]).strip()

        wav_out = audio_dir / f"line_{idx}.wav"
        if mock_tts:
            words, dur = _synth_line_mock(text, is_ai=not is_human, wav_out=wav_out, cursor=cursor)
        else:
            mp3_out = audio_dir / f"line_{idx}.mp3"
            words = asyncio.run(_synth_line_edge_tts(text, voice, rate, mp3_out, cursor))
            raw_dur = _probe_duration(mp3_out)
            # Recorta silencios iniciales + ligero contraste de tono (+5%) para la IA
            trim = "silenceremove=start_periods=1:start_silence=0.04:start_threshold=-42dB"
            af = (
                f"{trim},aresample=48000"
                if is_human
                else f"{trim},aresample=48000,asetrate=48000*1.05,aresample=48000,atempo=1/1.05"
            )
            run_ffmpeg(
                [
                    "ffmpeg",
                    "-y",
                    "-loglevel",
                    "error",
                    "-i",
                    str(mp3_out),
                    "-af",
                    af,
                    "-ar",
                    "48000",
                    "-ac",
                    "2",
                    str(wav_out),
                ],
                context=f"convert line {idx}",
            )
            dur = _probe_duration(wav_out)
            trimmed = max(0.0, raw_dur - dur)
            if trimmed > 0.01:
                for w in words:
                    w["s"] = round(max(cursor, w["s"] - trimmed), 3)
                    w["e"] = round(max(w["s"] + 0.04, w["e"] - trimmed), 3)

        timeline_lines.append(
            {
                "idx": idx,
                "speaker": speaker,
                "is_human": is_human,
                "pose": str(item.get("pose", "idle")).strip().lower(),
                "camera": str(item.get("camera", "human" if is_human else "ai")).strip().lower(),
                "hud": sanitize_hud_text(str(item.get("hud", "")).strip()),
                "hud_theme": str(item.get("hud_theme", "default")).strip().lower(),
                "screen_mode": str(item.get("screen_mode", "code")).strip().lower(),
                "screen_title": sanitize_hud_text(str(item.get("screen_title", "")).strip()),
                "screen_command": sanitize_hud_text(str(item.get("screen_command", "")).strip()),
                "text": text,
                "start": round(cursor, 3),
                "end": round(cursor + dur, 3),
                "words": words,
            }
        )
        wav_parts.append(wav_out)
        cursor += dur

        gap = 0.20 if idx < len(dialogue["lines"]) - 1 else 0.70
        sil = audio_dir / f"sil_{idx}.wav"
        run_ffmpeg(
            [
                "ffmpeg",
                "-y",
                "-loglevel",
                "error",
                "-f",
                "lavfi",
                "-i",
                "anullsrc=r=48000:cl=stereo",
                "-t",
                f"{gap:.3f}",
                str(sil),
            ],
            context=f"gap silence {idx}",
        )
        wav_parts.append(sil)
        cursor += gap

    concat_txt = audio_dir / "concat.txt"
    concat_txt.write_text("\n".join(f"file '{p.resolve()}'" for p in wav_parts) + "\n", encoding="utf-8")
    voice_all = audio_dir / "voice_all.wav"
    run_ffmpeg(
        [
            "ffmpeg",
            "-y",
            "-loglevel",
            "error",
            "-f",
            "concat",
            "-safe",
            "0",
            "-i",
            str(concat_txt),
            "-c",
            "copy",
            str(voice_all),
        ],
        context="concat duo voice",
    )

    bgm = audio_dir / "bgm.wav"
    fade_start = max(0.2, cursor - 1.0)
    if music_path and music_path.exists():
        run_ffmpeg(
            [
                "ffmpeg",
                "-y",
                "-loglevel",
                "error",
                "-stream_loop",
                "-1",
                "-i",
                str(music_path),
                "-t",
                f"{cursor:.3f}",
                "-af",
                f"volume=-19dB,afade=t=in:st=0:d=0.6,afade=t=out:st={fade_start:.3f}:d=1.0",
                "-ar",
                "48000",
                "-ac",
                "2",
                str(bgm),
            ],
            context="prepare custom music",
        )
    else:
        run_ffmpeg(
            [
                "ffmpeg",
                "-y",
                "-loglevel",
                "error",
                "-f",
                "lavfi",
                "-i",
                f"aevalsrc='0.14*sin(2*PI*130.81*t)+0.10*sin(2*PI*196.00*t)+0.08*sin(2*PI*246.94*t)*(0.5+0.5*sin(2*PI*1.5*t))+0.05*sin(2*PI*329.63*t)*(0.5+0.5*sin(2*PI*0.5*t))':s=48000:d={cursor:.3f}",
                "-af",
                f"lowpass=f=700,volume=-22dB,afade=t=in:st=0:d=0.6,afade=t=out:st={fade_start:.3f}:d=1.0",
                "-ar",
                "48000",
                "-ac",
                "2",
                str(bgm),
            ],
            context="synth lo-fi bgm",
        )

    # Mezcla con sidechain ducking (la música baja automáticamente cuando hablan TÚ o la IA)
    # y normalización final -14 LUFS / -1.5 dBTP a 48 kHz estéreo
    master = audio_dir / "master.wav"
    run_ffmpeg(
        [
            "ffmpeg",
            "-y",
            "-loglevel",
            "error",
            "-i",
            str(voice_all),
            "-i",
            str(bgm),
            "-filter_complex",
            (
                "[0:a]asplit=2[v_main][v_sc];"
                "[1:a][v_sc]sidechaincompress=threshold=0.025:ratio=6:attack=25:release=260[bgm_duck];"
                "[v_main][bgm_duck]amix=inputs=2:duration=first:dropout_transition=2,"
                "loudnorm=I=-14:TP=-1.5:LRA=11[out]"
            ),
            "-map",
            "[out]",
            "-ar",
            "48000",
            "-ac",
            "2",
            str(master),
        ],
        context="master sidechain ducking + loudnorm",
    )

    timeline = {"dur": round(cursor, 3), "lines": timeline_lines}
    return master, timeline


def build_lipsync_motion(
    timeline: dict,
    audio_dir: Path,
    *,
    fps: int = 30,
    rhubarb_bin: str | None = None,
) -> dict:
    dur = float(timeline["dur"])
    n_frames = int(math.ceil(dur * fps)) + 2
    human_viseme = ["X"] * n_frames
    human_energy = [0.0] * n_frames
    ai_energy = [0.0] * n_frames

    rh_exe = rhubarb_bin or shutil.which("rhubarb")

    for line in timeline["lines"]:
        idx = line["idx"]
        wav_path = audio_dir / f"line_{idx}.wav"
        start_s = float(line["start"])
        is_human = bool(line["is_human"])

        with wave.open(str(wav_path), "rb") as wf:
            sr = wf.getframerate()
            ch = wf.getnchannels()
            raw = np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(np.float32)
            if ch > 1:
                raw = raw.reshape(-1, ch).mean(axis=1)
            raw /= 32768.0

        step = sr / float(fps)
        line_n = int(len(raw) / step)
        rms_vals = []
        for k in range(line_n):
            seg = raw[int(k * step) : int((k + 1) * step)]
            rms_vals.append(float(np.sqrt(np.mean(seg * seg))) if len(seg) else 0.0)
        mx = max(rms_vals) if rms_vals else 1.0
        for k, v in enumerate(rms_vals):
            f = int(round(start_s * fps)) + k
            if 0 <= f < n_frames:
                norm = round(min(1.0, v / max(0.05, mx * 0.75)), 3)
                if is_human:
                    human_energy[f] = norm
                else:
                    ai_energy[f] = norm

        used_rhubarb = False
        if is_human and rh_exe and Path(rh_exe).exists():
            rh_json = audio_dir / f"line_{idx}_rhubarb.json"
            proc = subprocess.run(
                [rh_exe, "-f", "json", "-r", "phonetic", "-o", str(rh_json), str(wav_path)],
                capture_output=True,
                check=False,
            )
            if proc.returncode == 0 and rh_json.exists():
                cues = json.loads(rh_json.read_text(encoding="utf-8")).get("mouthCues", [])
                for cue in cues:
                    f0 = max(0, int(round((start_s + cue["start"]) * fps)))
                    f1 = min(n_frames, int(round((start_s + cue["end"]) * fps)))
                    for f in range(f0, f1):
                        human_viseme[f] = cue["value"]
                used_rhubarb = True

        if is_human and not used_rhubarb:
            for k in range(line_n):
                f = int(round(start_s * fps)) + k
                if 0 <= f < n_frames:
                    e = human_energy[f]
                    if e < 0.14:
                        human_viseme[f] = "X"
                    elif e < 0.35:
                        human_viseme[f] = "B"
                    elif e < 0.62:
                        human_viseme[f] = "C"
                    elif e < 0.82:
                        human_viseme[f] = "E"
                    else:
                        human_viseme[f] = "D"

    return {
        "fps": fps,
        "dur": dur,
        "human_viseme": human_viseme,
        "human_energy": human_energy,
        "claude_energy": ai_energy,
    }


def _cover_crop(im: Image.Image, target_w: int, target_h: int) -> Image.Image:
    sw, sh = im.size
    scale = max(target_w / sw, target_h / sh)
    nw, nh = int(round(sw * scale)), int(round(sh * scale))
    resized = im.resize((nw, nh), Image.Resampling.LANCZOS)
    x0 = (nw - target_w) // 2
    y0 = (nh - target_h) // 2
    return resized.crop((x0, y0, x0 + target_w, y0 + target_h))


def _load_sprites(sprites_dir: Path, width: int, height: int) -> dict[str, object]:
    bg_path = sprites_dir / "bg_desk.jpg"
    if not bg_path.exists():
        bg_path = sprites_dir / "bg_desk.png"
    if bg_path.exists():
        bg = _cover_crop(Image.open(bg_path).convert("RGB"), width, height)
    else:
        bg = Image.new("RGB", (width, height), (18, 24, 42))

    def _open_rgba(candidates: list[str], fallback_color: tuple[int, int, int, int]) -> Image.Image:
        for name in candidates:
            p = sprites_dir / name
            if p.exists():
                return Image.open(p).convert("RGBA")
        im = Image.new("RGBA", (320, 420), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle([30, 30, 290, 390], radius=48, fill=fallback_color)
        return im

    human_idle = _open_rgba(["human_idle_nomouth.png", "human_idle.png"], (58, 72, 110, 255))
    # Solo usa poses shock/laugh sentadas si existen explícitamente; si no, reserva las paradas para --allow-standing-poses
    has_seated_shock = (sprites_dir / "human_shock_seated_nomouth.png").exists()
    has_seated_laugh = (sprites_dir / "human_laugh_seated.png").exists()
    human_shock = _open_rgba(
        ["human_shock_seated_nomouth.png", "human_shock_nomouth.png", "human_shock.png", "human_idle_nomouth.png"],
        (110, 58, 72, 255),
    )
    human_laugh = _open_rgba(
        ["human_laugh_seated.png", "human_laugh.png", "human_idle.png"],
        (72, 110, 88, 255),
    )
    ai_sprite = _open_rgba(["claude.png", "ai.png", "robot.png"], (220, 128, 92, 255))

    return {
        "bg": bg,
        "human_idle": human_idle,
        "human_shock": human_shock,
        "human_laugh": human_laugh,
        "has_seated_shock": has_seated_shock,
        "has_seated_laugh": has_seated_laugh,
        "ai": ai_sprite,
        "has_nomouth": (sprites_dir / "human_idle_nomouth.png").exists(),
    }


def _make_contact_shadow(
    width: int,
    height: int,
    center_frac: tuple[float, float],
    radii_frac: tuple[float, float],
    alpha: int = 128,
) -> Image.Image:
    """Pre-renderiza una sombra elíptica suave de contacto sobre el escritorio/silla."""
    layer = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    cx, cy = width * center_frac[0], height * center_frac[1]
    rx, ry = width * radii_frac[0], height * radii_frac[1]
    d.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=(6, 10, 22, alpha))
    blur_r = max(2.0, width * 0.016)
    return layer.filter(ImageFilter.GaussianBlur(radius=blur_r))


def _perspective_coeffs(
    dst_quad: list[tuple[float, float]], src_size: tuple[int, int]
) -> tuple[float, ...]:
    """Calcula los 8 coeficientes de homografía (destino -> origen) para PIL PERSPECTIVE."""
    sw, sh = float(src_size[0]), float(src_size[1])
    src_quad = [(0.0, 0.0), (sw, 0.0), (sw, sh), (0.0, sh)]
    matrix = []
    rhs = []
    for (x, y), (u, v) in zip(dst_quad, src_quad):
        matrix.append([x, y, 1.0, 0.0, 0.0, 0.0, -u * x, -u * y])
        rhs.append(u)
        matrix.append([0.0, 0.0, 0.0, x, y, 1.0, -v * x, -v * y])
        rhs.append(v)
    sol = np.linalg.solve(np.asarray(matrix, dtype=np.float64), np.asarray(rhs, dtype=np.float64))
    return tuple(float(v) for v in sol)


def _render_imac_texture(
    mode: str,
    *,
    t: float,
    line_progress: float,
    voice_energy: float,
    title: str,
    command: str,
    mono_font_path: str | None,
    bold_font_path: str | None,
) -> Image.Image:
    """Genera la textura animada 600x440 del monitor iMac según `screen_mode`."""
    tw, th = IMAC_TEX_SIZE
    tex = Image.new("RGBA", (tw, th), (13, 18, 34, 255))
    d = ImageDraw.Draw(tex)

    f_hdr = _load_font(bold_font_path, 22)
    f_big = _load_font(bold_font_path, 42)
    f_mono = _load_font(mono_font_path, 20)
    f_sm = _load_font(mono_font_path, 17)

    # Barra superior tipo macOS
    d.rectangle([0, 0, tw, 44], fill=(22, 29, 52, 255))
    for i, col in enumerate(((239, 68, 68, 255), (245, 158, 11, 255), (34, 197, 94, 255))):
        d.ellipse([18 + i * 24, 14, 32 + i * 24, 28], fill=col)
    hdr_label = title or {
        "error": "editor.tsx  [ERROR]",
        "terminal": "zsh — diagnostico",
        "checklist": "OBJETIVO · PLAN",
        "progress": "BUILD & RENDER",
        "player": "final.mp4 — PREVIEW",
        "summary": "RESUMEN · RESULTADO",
        "cta": "TERMINAL — INSTALAR",
    }.get(mode, "studio.tsx — LIVE")
    d.text((100, 10), hdr_label[:32], font=f_hdr, fill=(226, 232, 240, 255))

    p = max(0.0, min(1.0, line_progress))

    if mode == "error":
        d.rectangle([0, 44, tw, th], fill=(28, 14, 24, 255))
        code_lines = [
            ("01  const btn = theme.primary;", (148, 163, 184, 255)),
            ("02  deploy({ files: 47 });", (252, 165, 165, 255)),
            ("03  ERROR: 47 files modified!", (248, 113, 113, 255)),
            ("04  Migration lock detected...", (251, 191, 36, 255)),
        ]
        y = 74
        for idx, (ln, col) in enumerate(code_lines):
            if idx == 2:
                pulse = int(120 + 60 * abs(math.sin(t * 9.0)))
                d.rectangle([18, y - 6, tw - 18, y + 32], fill=(185, 28, 28, pulse))
            d.text((28, y), ln, font=f_mono, fill=col)
            y += 52
        d.rounded_rectangle([28, 300, tw - 28, 396], radius=12, fill=(127, 29, 29, 230), outline=(248, 113, 113, 255), width=3)
        d.text((48, 324), "FAIL  1 ERROR CRITICO", font=f_big, fill=(255, 255, 255, 255))

    elif mode == "terminal":
        d.rectangle([0, 44, tw, th], fill=(10, 15, 26, 255))
        logs = [
            "$ analyzing project tree...",
            "> scanning 47 modules [OK]",
            "> checking dependencies...",
            "> running unit tests: 16/16",
            "> verifying audio -14 LUFS",
            "> status: READY",
        ]
        shown = max(1, min(len(logs), int(p * len(logs)) + 1))
        y = 72
        for i in range(shown):
            col = (74, 222, 128, 255) if "OK" in logs[i] or "READY" in logs[i] else (125, 211, 252, 255)
            d.text((28, y), logs[i], font=f_mono, fill=col)
            y += 50
        if int(t * 3) % 2 == 0:
            d.rectangle([28, y + 4, 44, y + 26], fill=(56, 189, 248, 255))

    elif mode == "checklist":
        items = [
            "1. Guion + 2 voces reales",
            "2. Sprites IA + lip-sync",
            "3. Monitor iMac sincronizado",
            "4. QC ffprobe + -14 LUFS",
        ]
        done_count = int(p * (len(items) + 0.5))
        y = 78
        for i, txt in enumerate(items):
            checked = i < done_count
            box_col = (34, 197, 94, 255) if checked else (71, 85, 105, 255)
            d.rounded_rectangle([32, y, 64, y + 32], radius=6, fill=box_col)
            if checked:
                d.text((38, y + 3), "OK", font=f_sm, fill=(255, 255, 255, 255))
            d.text((82, y + 4), txt, font=f_mono, fill=(241, 245, 249, 255) if checked else (148, 163, 184, 255))
            y += 74

    elif mode == "progress":
        pct = int(round(p * 100))
        d.text((38, 102), f"RENDERIZANDO... {pct}%", font=f_big, fill=(248, 250, 252, 255))
        bar_x0, bar_y0, bar_x1, bar_y1 = 38, 195, tw - 38, 248
        d.rounded_rectangle([bar_x0, bar_y0, bar_x1, bar_y1], radius=16, fill=(30, 41, 59, 255), outline=(56, 189, 248, 255), width=3)
        fill_w = max(24, int((bar_x1 - bar_x0 - 8) * p))
        d.rounded_rectangle([bar_x0 + 4, bar_y0 + 4, bar_x0 + 4 + fill_w, bar_y1 - 4], radius=12, fill=(56, 189, 248, 255))
        d.text((38, 290), "H.264 1080x1920 @ 30fps · AAC 48kHz", font=f_mono, fill=(148, 163, 184, 255))
        if pct >= 95:
            d.text((38, 344), "[OK] COMPLETADO", font=f_hdr, fill=(74, 222, 128, 255))

    elif mode == "player":
        d.rounded_rectangle([30, 68, tw - 30, 310], radius=14, fill=(15, 23, 42, 255), outline=(56, 189, 248, 255), width=2)
        d.text((52, 86), "final.mp4  [PLAYING]", font=f_hdr, fill=(56, 189, 248, 255))
        # Ecualizador animado al ritmo de la energía de voz
        n_bars = 18
        bx0 = 56
        step_x = (tw - 112) // n_bars
        base_y = 285
        for i in range(n_bars):
            wave_v = 0.25 + 0.75 * abs(math.sin(t * 7.5 + i * 0.55)) * (0.35 + 0.65 * voice_energy)
            bh = int(145 * wave_v)
            col = (56, 189, 248, 255) if i % 2 == 0 else (129, 140, 248, 255)
            d.rounded_rectangle([bx0 + i * step_x, base_y - bh, bx0 + i * step_x + step_x - 8, base_y], radius=4, fill=col)
        # Barra de reproducción
        d.rounded_rectangle([36, 348, tw - 36, 362], radius=7, fill=(51, 65, 85, 255))
        d.rounded_rectangle([36, 348, 36 + max(16, int((tw - 72) * p)), 362], radius=7, fill=(74, 222, 128, 255))
        d.text((36, 378), "AUDIO -14 LUFS  ·  SYNC OK", font=f_sm, fill=(203, 213, 225, 255))

    elif mode == "summary":
        d.text((36, 70), "RESULTADO LISTO", font=f_big, fill=(74, 222, 128, 255))
        cards = [
            ("RESOLUCION", "1080x1920 @ 30fps"),
            ("AUDIO", "-14 LUFS / 48 kHz"),
            ("QC CHECK", "LISTO · 0 DEFECTOS"),
        ]
        y = 148
        for k, v in cards:
            d.rounded_rectangle([36, y, tw - 36, y + 72], radius=12, fill=(24, 35, 58, 255), outline=(74, 222, 128, 220), width=2)
            d.text((54, y + 10), k, font=f_sm, fill=(148, 163, 184, 255))
            d.text((54, y + 34), v, font=f_hdr, fill=(248, 250, 252, 255))
            y += 88

    elif mode == "cta":
        d.rectangle([0, 44, tw, th], fill=(10, 16, 28, 255))
        d.text((36, 86), "INSTALA LA SKILL:", font=f_hdr, fill=(74, 222, 128, 255))
        cmd = command or "npx skills add video-viral"
        d.rounded_rectangle([32, 140, tw - 32, 250], radius=14, fill=(20, 32, 54, 255), outline=(56, 189, 248, 255), width=3)
        d.text((50, 178), f"$ {cmd[:28]}", font=f_mono, fill=(255, 255, 255, 255))
        d.text((36, 294), "7 ESTILOS A-G + CLIPS IA", font=f_hdr, fill=(250, 204, 21, 255))
        d.text((36, 342), "[OK] DEPLOYED · READY", font=f_mono, fill=(74, 222, 128, 255))

    else:
        # "code": editor de código con línea de escaneo suave
        lines_code = [
            ("import { renderDuo } from 'video-viral';", (125, 211, 252, 255)),
            ("const voices = ['Jorge', 'Alvaro'];", (250, 204, 21, 255)),
            ("const style = 'ESTILO_A_DUO';", (167, 243, 208, 255)),
            ("await syncLipVisemes(audio);", (196, 181, 253, 255)),
            ("await render1080p({ fps: 30 });", (248, 250, 252, 255)),
            ("// status: online", (148, 163, 184, 255)),
        ]
        y = 76
        for txt, col in lines_code:
            d.text((28, y), txt, font=f_mono, fill=col)
            y += 52
        scan_y = 44 + int((t * 110) % (th - 74))
        d.rectangle([0, scan_y, tw, scan_y + 26], fill=(56, 189, 248, 42))

    # Reflejo diagonal sutil (alpha ~16) para integrar la pantalla a la luz del cuarto
    glare = Image.new("RGBA", (tw, th), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glare)
    gd.polygon([(0, 0), (int(tw * 0.56), 0), (int(tw * 0.18), th), (0, th)], fill=(255, 255, 255, 16))
    gd.polygon([(int(tw * 0.64), 0), (int(tw * 0.72), 0), (int(tw * 0.34), th), (int(tw * 0.26), th)], fill=(255, 255, 255, 12))
    tex = Image.alpha_composite(tex, glare)
    return tex


def _composite_imac_screen(
    canvas: Image.Image,
    tex: Image.Image,
    *,
    width: int,
    height: int,
    zoom: float,
) -> None:
    """Deforma `tex` (600x440) en perspectiva sobre las esquinas del iMac con el mismo zoom del fondo."""
    sx = width / 1080.0
    sy = height / 1920.0
    cx = width / 2.0
    cy = height / 2.0

    dst_quad = []
    for rx, ry in IMAC_CORNERS_REF:
        x0 = rx * sx
        y0 = ry * sy
        # Misma transformación de zoom alrededor del centro (W/2, H/2) que el fondo
        xz = cx + (x0 - cx) * zoom
        yz = cy + (y0 - cy) * zoom
        dst_quad.append((xz, yz))

    xs = [p[0] for p in dst_quad]
    ys = [p[1] for p in dst_quad]
    x_min = max(0, int(math.floor(min(xs))))
    y_min = max(0, int(math.floor(min(ys))))
    x_max = min(width, int(math.ceil(max(xs))))
    y_max = min(height, int(math.ceil(max(ys))))
    bw, bh = x_max - x_min, y_max - y_min
    if bw <= 2 or bh <= 2:
        return

    local_quad = [(x - x_min, y - y_min) for x, y in dst_quad]
    coeffs = _perspective_coeffs(local_quad, tex.size)
    warped = tex.transform((bw, bh), Image.Transform.PERSPECTIVE, coeffs, resample=Image.Resampling.BICUBIC)
    canvas.alpha_composite(warped, (x_min, y_min))


def _draw_mouth_viseme(
    draw: ImageDraw.ImageDraw, cx: float, cy: float, w: float, h: float, viseme: str, shocked: bool
) -> None:
    stroke = (110, 53, 38, 255)
    cavity = (74, 24, 22, 255)
    tongue = (226, 116, 106, 255)
    teeth = (255, 253, 249, 255)
    lw = max(2, int(round(w * 0.08)))

    if viseme in {"X", "A"}:
        if shocked:
            draw.arc([cx - w * 0.35, cy, cx + w * 0.35, cy + h * 0.7], 200, 340, fill=stroke, width=lw)
        else:
            draw.arc([cx - w * 0.38, cy - h * 0.3, cx + w * 0.38, cy + h * 0.35], 15, 165, fill=stroke, width=lw)
        return

    if viseme in {"B", "G"}:
        box = [cx - w * 0.38, cy - h * 0.22, cx + w * 0.38, cy + h * 0.22]
        draw.rounded_rectangle(box, radius=max(2, int(h * 0.2)), fill=cavity, outline=stroke, width=lw)
        draw.rectangle([cx - w * 0.30, cy - h * 0.16, cx + w * 0.30, cy - h * 0.02], fill=teeth)
        return

    if viseme in {"C", "H"}:
        box = [cx - w * 0.42, cy - h * 0.32, cx + w * 0.42, cy + h * 0.38]
        draw.rounded_rectangle(box, radius=max(3, int(h * 0.3)), fill=cavity, outline=stroke, width=lw)
        draw.rectangle([cx - w * 0.32, cy - h * 0.26, cx + w * 0.32, cy - h * 0.08], fill=teeth)
        draw.ellipse([cx - w * 0.24, cy + h * 0.08, cx + w * 0.24, cy + h * 0.34], fill=tongue)
        return

    if viseme == "D":
        box = [cx - w * 0.46, cy - h * 0.42, cx + w * 0.46, cy + h * 0.50]
        draw.rounded_rectangle(box, radius=max(4, int(h * 0.35)), fill=cavity, outline=stroke, width=lw)
        draw.rectangle([cx - w * 0.34, cy - h * 0.36, cx + w * 0.34, cy - h * 0.14], fill=teeth)
        draw.ellipse([cx - w * 0.28, cy + h * 0.14, cx + w * 0.28, cy + h * 0.44], fill=tongue)
        return

    rx = w * (0.28 if viseme == "E" else 0.20)
    ry = h * (0.42 if viseme == "E" else 0.30)
    draw.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=cavity, outline=stroke, width=lw)
    draw.ellipse([cx - rx * 0.6, cy + ry * 0.15, cx + rx * 0.6, cy + ry * 0.85], fill=tongue)


def _build_caption_chunks(lines: list[dict], chunk_size: int = 4) -> list[dict]:
    chunks: list[dict] = []
    for ln in lines:
        ws = ln.get("words", [])
        for i in range(0, len(ws), chunk_size):
            sl = ws[i : i + chunk_size]
            if not sl:
                continue
            next_s = ws[i + chunk_size]["s"] if i + chunk_size < len(ws) else ln["end"] + 0.15
            chunks.append(
                {
                    "speaker": ln["speaker"],
                    "is_human": ln["is_human"],
                    "start": max(0.0, sl[0]["s"] - 0.04),
                    "end": min(next_s, sl[-1]["e"] + 0.22),
                    "words": sl,
                }
            )
    return chunks


def _compose_frame(
    f: int,
    *,
    fps: int,
    dur: float,
    width: int,
    height: int,
    lines: list[dict],
    chunks: list[dict],
    human_viseme: list[str],
    human_energy: list[float],
    ai_energy: list[float],
    bg_base: Image.Image,
    sp_human: dict[str, Image.Image],
    sp_ai: Image.Image,
    human_shadow: Image.Image,
    ai_shadow: Image.Image,
    has_nomouth: bool,
    has_seated_shock: bool,
    has_seated_laugh: bool,
    allow_standing_poses: bool,
    cap_font: ImageFont.FreeTypeFont | ImageFont.ImageFont,
    hud_font: ImageFont.FreeTypeFont | ImageFont.ImageFont,
    tag_font: ImageFont.FreeTypeFont | ImageFont.ImageFont,
    mono_font_path: str | None,
    bold_font_path: str | None,
) -> Image.Image:
    t = f / float(fps)
    active = lines[0]
    for ln in lines:
        if t >= ln["start"] - 0.12:
            active = ln

    f_idx = min(len(human_viseme) - 1, max(0, f))
    viseme = human_viseme[f_idx]
    h_e = human_energy[f_idx]
    a_e = ai_energy[f_idx]
    human_speaking = active["is_human"] and (active["start"] - 0.05 <= t <= active["end"] + 0.08)
    ai_speaking = (not active["is_human"]) and (active["start"] - 0.05 <= t <= active["end"] + 0.08)

    line_dur = max(0.25, float(active["end"]) - float(active["start"]))
    line_progress = max(0.0, min(1.0, (t - float(active["start"])) / line_dur))

    # 1. Fondo con push-in zoom suave alrededor del centro (W/2, H/2)
    zoom = 1.0 + 0.040 * (t / max(1.0, dur))
    zw, zh = int(round(width * zoom)), int(round(height * zoom))
    bg_z = bg_base.resize((zw, zh), Image.Resampling.BILINEAR)
    bx = (zw - width) // 2
    by = (zh - height) // 2
    canvas = bg_z.crop((bx, by, bx + width, by + height)).convert("RGBA")

    # 2. Monitor iMac vivo (deformado con el mismo zoom del fondo para cero desfase)
    imac_tex = _render_imac_texture(
        active.get("screen_mode", "code"),
        t=t,
        line_progress=line_progress,
        voice_energy=max(h_e, a_e),
        title=active.get("screen_title", ""),
        command=active.get("screen_command", ""),
        mono_font_path=mono_font_path,
        bold_font_path=bold_font_path,
    )
    _composite_imac_screen(canvas, imac_tex, width=width, height=height, zoom=zoom)

    # 3. Sombras de contacto suaves antes de los personajes
    canvas.alpha_composite(ai_shadow, (0, 0))
    canvas.alpha_composite(human_shadow, (0, 0))

    # 4. Mascota IA (Claude) sobre la mesa de madera (izquierda-centro) con squash & stretch
    a_sx = 1.0 + a_e * 0.06
    a_sy = 1.0 - a_e * 0.045 + (0.035 if ai_speaking else 0.0)
    aw = max(1, int(round(sp_ai.width * a_sx)))
    ah = max(1, int(round(sp_ai.height * a_sy)))
    a_draw_img = sp_ai.resize((aw, ah), Image.Resampling.BILINEAR)
    a_hop = int(round(math.sin(t * 3.4) * height * 0.0025 - a_e * height * 0.018))
    ax = int(round(width * AI_CENTER_X_FRAC - aw / 2.0))
    ay = int(round(height * AI_BOTTOM_Y_FRAC - ah)) + a_hop
    canvas.alpha_composite(a_draw_img, (ax, ay))

    # 5. Humano (TÚ) sentado en la silla (derecha) — por defecto siempre usa sprite sentado
    req_pose = active.get("pose", "idle")
    if req_pose == "shock" and (allow_standing_poses or has_seated_shock):
        pose = "shock"
    elif req_pose == "laugh" and (allow_standing_poses or has_seated_laugh):
        pose = "laugh"
    else:
        pose = "idle"

    h_img = sp_human[pose]
    h_scale = 1.022 if human_speaking else 1.0
    hw = max(1, int(round(h_img.width * h_scale)))
    hh = max(1, int(round(h_img.height * h_scale)))
    h_draw_img = h_img.resize((hw, hh), Image.Resampling.BILINEAR) if h_scale != 1.0 else h_img
    h_bob = int(round(math.sin(t * 2.6) * height * 0.0025 - h_e * height * 0.005))
    hx = int(round(width * HUMAN_CENTER_X_FRAC - hw / 2.0))
    hy = int(round(height * HUMAN_BOTTOM_Y_FRAC - hh)) + h_bob
    canvas.alpha_composite(h_draw_img, (hx, hy))

    # Visema de boca sobre el sprite sentado sin boca
    if has_nomouth and pose != "laugh":
        overlay_draw = ImageDraw.Draw(canvas)
        mx_pct = 0.500 if pose == "shock" else 0.445
        my_pct = 0.352 if pose == "shock" else 0.342
        _draw_mouth_viseme(
            overlay_draw,
            hx + hw * mx_pct,
            hy + hh * my_pct,
            hw * 0.16,
            hh * 0.065,
            viseme,
            shocked=(pose == "shock"),
        )

    draw = ImageDraw.Draw(canvas)

    # 6. Pastilla HUD superior (saneada sin emojis rotos)
    hud_themes = {
        "default": ((20, 26, 46, 225), (96, 165, 250, 255), (241, 245, 249, 255)),
        "warn": ((34, 22, 48, 230), (232, 141, 103, 255), (255, 228, 214, 255)),
        "alert": ((128, 16, 16, 235), (239, 68, 68, 255), (255, 255, 255, 255)),
        "success": ((14, 58, 38, 235), (74, 222, 128, 255), (240, 253, 244, 255)),
    }
    hud_text = sanitize_hud_text(active.get("hud") or "")
    if hud_text:
        bg_c, bd_c, tx_c = hud_themes.get(active.get("hud_theme", "default"), hud_themes["default"])
        tb = draw.textbbox((0, 0), hud_text, font=hud_font)
        tw, th = tb[2] - tb[0], tb[3] - tb[1]
        pad_x, pad_y = int(width * 0.035), int(height * 0.011)
        pw = min(int(width * 0.90), tw + pad_x * 2)
        ph = th + pad_y * 2
        px = (width - pw) // 2
        py = int(height * 0.085)
        draw.rounded_rectangle(
            [px, py, px + pw, py + ph],
            radius=ph // 2,
            fill=bg_c,
            outline=bd_c,
            width=max(2, width // 360),
        )
        draw.text((px + (pw - tw) // 2, py + pad_y - tb[1]), hud_text, font=hud_font, fill=tx_c)

    # 7. Subtítulos karaoke en zona segura inferior (y ≈ 0.815 * H)
    active_chunk = None
    for ch in chunks:
        if ch["start"] <= t <= ch["end"]:
            active_chunk = ch
            break

    if active_chunk:
        sp_label = sanitize_hud_text(active_chunk["speaker"].upper())
        sp_color = (255, 255, 255, 255) if active_chunk["is_human"] else (56, 189, 248, 255)
        tag_bg = (30, 41, 59, 220) if active_chunk["is_human"] else (12, 74, 110, 230)

        lb = draw.textbbox((0, 0), sp_label, font=tag_font)
        lw_t, lh_t = lb[2] - lb[0], lb[3] - lb[1]
        lpx, lpy = int(width * 0.025), int(height * 0.006)
        tag_w = lw_t + lpx * 2
        tag_h = lh_t + lpy * 2
        tag_x = (width - tag_w) // 2
        tag_y = int(height * (CAPTION_Y_FRAC - 0.042))
        draw.rounded_rectangle(
            [tag_x, tag_y, tag_x + tag_w, tag_y + tag_h],
            radius=tag_h // 2,
            fill=tag_bg,
            outline=sp_color,
            width=2,
        )
        draw.text((tag_x + lpx, tag_y + lpy - lb[1]), sp_label, font=tag_font, fill=sp_color)

        words = active_chunk["words"]
        space_w = int(width * 0.018)
        max_line_w = int(width * 0.86)
        word_lines: list[list[dict]] = [[]]
        cur_w = 0
        for w_item in words:
            wt = w_item["t"]
            wb = draw.textbbox((0, 0), wt, font=cap_font)
            ww = wb[2] - wb[0]
            if word_lines[-1] and cur_w + space_w + ww > max_line_w:
                word_lines.append([w_item])
                cur_w = ww
            else:
                word_lines[-1].append(w_item)
                cur_w += (space_w if len(word_lines[-1]) > 1 else 0) + ww

        cap_y = int(height * CAPTION_Y_FRAC)
        line_step = int(width * 0.076)
        stroke_w = max(2, int(width * 0.006))
        for w_row in word_lines:
            row_widths = [
                draw.textbbox((0, 0), w["t"], font=cap_font)[2] - draw.textbbox((0, 0), w["t"], font=cap_font)[0]
                for w in w_row
            ]
            total_row_w = sum(row_widths) + space_w * max(0, len(w_row) - 1)
            cx = (width - total_row_w) // 2
            for w_item, ww in zip(w_row, row_widths):
                spoken = t >= w_item["s"]
                current = w_item["s"] <= t <= w_item["e"] + 0.06
                if current:
                    fill = (250, 204, 21, 255) if active_chunk["is_human"] else (125, 211, 252, 255)
                elif spoken:
                    fill = sp_color
                else:
                    fill = (203, 213, 225, 195)
                draw.text(
                    (cx, cap_y),
                    w_item["t"],
                    font=cap_font,
                    fill=fill,
                    stroke_width=stroke_w,
                    stroke_fill=(8, 12, 24, 255),
                )
                cx += ww + space_w
            cap_y += line_step

    return canvas


def render_duo_video(
    timeline: dict,
    motion: dict,
    master_wav: Path,
    sprites_dir: Path,
    out_mp4: Path,
    *,
    width: int = 1080,
    height: int = 1920,
    fps: int = 30,
    font_path: str | None = None,
    allow_standing_poses: bool = False,
    preview_frame_path: Path | None = None,
    preview_only: bool = False,
) -> None:
    sprites = _load_sprites(sprites_dir, width, height)
    bg_base: Image.Image = sprites["bg"]  # type: ignore[assignment]
    has_nomouth = bool(sprites["has_nomouth"])
    has_seated_shock = bool(sprites["has_seated_shock"])
    has_seated_laugh = bool(sprites["has_seated_laugh"])

    bold_font_path = _find_bold_font(font_path)
    mono_font_path = _find_mono_font()
    cap_font = _load_font(bold_font_path, int(width * 0.060))
    hud_font = _load_font(bold_font_path, int(width * 0.027))
    tag_font = _load_font(bold_font_path, int(width * 0.025))

    lines = timeline["lines"]
    chunks = _build_caption_chunks(lines, chunk_size=4)
    dur = float(timeline["dur"])
    n_frames = max(1, int(round(dur * fps)))

    human_viseme = motion["human_viseme"]
    human_energy = motion["human_energy"]
    ai_energy = motion["claude_energy"]

    human_target_h = int(round(height * HUMAN_TARGET_H_FRAC))
    ai_target_h = int(round(height * AI_TARGET_H_FRAC))

    def _fit_h(im: Image.Image, th: int) -> Image.Image:
        sc = th / max(1, im.height)
        return im.resize((max(1, int(round(im.width * sc))), th), Image.Resampling.LANCZOS)

    sp_human = {
        "idle": _fit_h(sprites["human_idle"], human_target_h),  # type: ignore[arg-type]
        "shock": _fit_h(sprites["human_shock"], human_target_h),  # type: ignore[arg-type]
        "laugh": _fit_h(sprites["human_laugh"], human_target_h),  # type: ignore[arg-type]
    }
    sp_ai = _fit_h(sprites["ai"], ai_target_h)  # type: ignore[arg-type]

    human_shadow = _make_contact_shadow(width, height, HUMAN_SHADOW_CENTER_FRAC, HUMAN_SHADOW_RADII_FRAC, alpha=130)
    ai_shadow = _make_contact_shadow(width, height, AI_SHADOW_CENTER_FRAC, AI_SHADOW_RADII_FRAC, alpha=135)

    frame_kwargs = dict(
        fps=fps,
        dur=dur,
        width=width,
        height=height,
        lines=lines,
        chunks=chunks,
        human_viseme=human_viseme,
        human_energy=human_energy,
        ai_energy=ai_energy,
        bg_base=bg_base,
        sp_human=sp_human,
        sp_ai=sp_ai,
        human_shadow=human_shadow,
        ai_shadow=ai_shadow,
        has_nomouth=has_nomouth,
        has_seated_shock=has_seated_shock,
        has_seated_laugh=has_seated_laugh,
        allow_standing_poses=allow_standing_poses,
        cap_font=cap_font,
        hud_font=hud_font,
        tag_font=tag_font,
        mono_font_path=mono_font_path,
        bold_font_path=bold_font_path,
    )

    # Verificación visual: guarda un frame representativo (donde ya hay voz, HUD y pantalla activa)
    if preview_frame_path is not None:
        sample_t = min(dur * 0.35, float(lines[min(1, len(lines) - 1)]["start"]) + 0.5)
        sample_f = min(n_frames - 1, max(0, int(round(sample_t * fps))))
        preview_im = _compose_frame(sample_f, **frame_kwargs).convert("RGB")
        preview_frame_path.parent.mkdir(parents=True, exist_ok=True)
        preview_im.save(preview_frame_path, optimize=True)
        if preview_only:
            return

    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    ff_cmd = [
        "ffmpeg",
        "-y",
        "-loglevel",
        "error",
        "-f",
        "rawvideo",
        "-vcodec",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        f"{width}x{height}",
        "-r",
        str(fps),
        "-i",
        "-",
        "-i",
        str(master_wav),
        "-map",
        "0:v:0",
        "-map",
        "1:a:0",
        "-c:v",
        "libx264",
        "-preset",
        "veryfast",
        "-crf",
        "20",
        "-pix_fmt",
        "yuv420p",
        "-c:a",
        "aac",
        "-b:a",
        "192k",
        "-ar",
        "48000",
        "-ac",
        "2",
        "-shortest",
        "-movflags",
        "+faststart",
        str(out_mp4),
    ]
    proc = subprocess.Popen(ff_cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    assert proc.stdin is not None

    try:
        for f in range(n_frames):
            canvas = _compose_frame(f, **frame_kwargs)
            proc.stdin.write(canvas.convert("RGB").tobytes())
    finally:
        proc.stdin.close()
        stderr = proc.stderr.read().decode("utf-8", errors="replace") if proc.stderr else ""
        rc = proc.wait()
        if rc != 0:
            raise RuntimeError(f"ffmpeg render Estilo A falló (rc={rc}):\n{stderr[-1200:]}")


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Pipeline ejecutable Estilo A — Dúo Animado con Imágenes IA + Monitor iMac Vivo + Lip-Sync."
    )
    parser.add_argument("--dialogue", required=True, type=Path, help="Ruta a dialogue.json")
    parser.add_argument("--out-dir", required=True, type=Path, help="Directorio de salida")
    parser.add_argument(
        "--sprites-dir",
        type=Path,
        default=DEFAULT_SPRITES_DIR,
        help="Carpeta con bg_desk.jpg + claude.png + human_*.png (default: templates/estilo-a-duo/sprites)",
    )
    parser.add_argument("--music", type=Path, default=None, help="Música de fondo opcional (si se omite usa synth lo-fi)")
    parser.add_argument("--history", type=Path, default=None, help="Historial anti-repetición (.video-viral/history.json)")
    parser.add_argument("--allow-duplicate", action="store_true", help="Permite repetir título en history.json")
    parser.add_argument(
        "--mock-tts",
        action="store_true",
        help="Solo para pruebas offline automatizadas (NUNCA usar en el render final).",
    )
    parser.add_argument("--rhubarb", default=None, help="Ruta opcional al binario rhubarb para lip-sync fonético")
    parser.add_argument("--width", type=int, default=1080)
    parser.add_argument("--height", type=int, default=1920)
    parser.add_argument("--fps", type=int, default=30)
    parser.add_argument("--font", default=None, help="Ruta a fuente .ttf bold personalizada")
    parser.add_argument(
        "--allow-standing-poses",
        action="store_true",
        help="Permite cambiar a sprites parados shock/laugh (por defecto el humano permanece sentado).",
    )
    parser.add_argument(
        "--preview-only",
        action="store_true",
        help="Genera únicamente preview_frame.png para verificación visual de encuadre sin renderizar el MP4.",
    )
    parser.add_argument("--skip-qc", action="store_true", help="Omite qc_check.py al final")
    args = parser.parse_args()

    dialogue = json.loads(args.dialogue.read_text(encoding="utf-8"))
    errs = validate_dialogue(dialogue)
    if errs:
        print("ERROR validando dialogue.json:\n- " + "\n- ".join(errs), file=sys.stderr)
        return 1

    title = str(dialogue.get("title", args.dialogue.stem)).strip()
    slug = slugify(title)
    allow_standing = bool(args.allow_standing_poses or dialogue.get("allow_standing_poses", False))

    history = None
    if args.history and not args.preview_only:
        history = load_history(args.history)
        dup = check_duplicate(history, title, slug)
        if dup and not args.allow_duplicate:
            print(
                f"ERROR: '{title}' ya existe en {args.history} ({dup.get('id')}). Usa --allow-duplicate para continuar.",
                file=sys.stderr,
            )
            return 1

    out_dir = args.out_dir
    audio_dir = out_dir / "audio"
    out_dir.mkdir(parents=True, exist_ok=True)

    master_wav, timeline = build_audio_and_timeline(
        dialogue, audio_dir, mock_tts=args.mock_tts, music_path=args.music
    )
    motion = build_lipsync_motion(timeline, audio_dir, fps=args.fps, rhubarb_bin=args.rhubarb)

    (out_dir / "duo_timeline.json").write_text(json.dumps(timeline, ensure_ascii=False, indent=2), encoding="utf-8")
    (out_dir / "duo_motion.json").write_text(json.dumps(motion), encoding="utf-8")

    preview_path = out_dir / "preview_frame.png"
    final_mp4 = out_dir / "final.mp4"
    render_duo_video(
        timeline,
        motion,
        master_wav,
        args.sprites_dir,
        final_mp4,
        width=args.width,
        height=args.height,
        fps=args.fps,
        font_path=args.font,
        allow_standing_poses=allow_standing,
        preview_frame_path=preview_path,
        preview_only=args.preview_only,
    )

    if args.preview_only:
        print(f"OK preview_frame generado para verificación visual: {preview_path}")
        return 0

    print(f"OK video Estilo A Dúo: {final_mp4} ({timeline['dur']:.2f}s) | preview: {preview_path}")

    if not args.skip_qc:
        qc_report = out_dir / "05_qc_report.json"
        qc_dir = out_dir / "qc"
        qc_proc = subprocess.run(
            [
                sys.executable,
                str(SCRIPTS_DIR / "qc_check.py"),
                "--video",
                str(final_mp4),
                "--qc-dir",
                str(qc_dir),
                "--report",
                str(qc_report),
                "--width",
                str(args.width),
                "--height",
                str(args.height),
                "--fps",
                str(args.fps),
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        if qc_proc.returncode != 0:
            print(qc_proc.stdout)
            print(qc_proc.stderr, file=sys.stderr)
            return qc_proc.returncode

        if args.history and history is not None:
            entry = append_history_entry(
                args.history,
                history,
                title=title,
                slug=slug,
                style="A",
                duration_sec=float(timeline["dur"]),
                video_path=final_mp4,
            )
            print(f"OK registrado en historial: {entry['id']}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
