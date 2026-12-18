#!/usr/bin/env python3
"""Renderizador ejecutable para Estilo F (Explainer 2D Flat + Captions Karaoke con caja azul).

Lee un guion JSON (`script.json`), marcas de tiempo por palabra (`words.json`) y
un archivo de audio, y genera un video vertical H.264/AAC (por defecto 1080x1920 @ 30fps)
piping los frames RGB directamente a ffmpeg.

Uso:
    python3 scripts/render_estilo_f.py \
        --script examples/demo_estilo_f/script.json \
        --words out/words.json \
        --audio out/voice.wav \
        --out out/final.mp4
"""

import argparse
import json
import math
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

PALETTES = [
    ((14, 21, 48), (26, 86, 176)),     # noche -> plano azul
    ((31, 18, 71), (184, 59, 53)),     # atardecer
    ((30, 76, 156), (127, 181, 230)),  # día
    ((18, 28, 45), (47, 94, 46)),      # bosque/contraste
]

BLUE_BOX = (47, 111, 237)       # #2F6FED
RED_X = (217, 43, 43)           # #D92B2B
ACCENT_YELLOW = (242, 201, 76)  # #F2C94C
WHITE = (255, 255, 255)
MUTED_WHITE = (180, 192, 215)


def load_font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
    ]
    for path in candidates:
        if Path(path).exists():
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def make_gradient(width: int, height: int, top_rgb: tuple[int, int, int], bot_rgb: tuple[int, int, int]) -> Image.Image:
    y = np.linspace(0.0, 1.0, height, dtype=np.float32)[:, None, None]
    top = np.array(top_rgb, dtype=np.float32)[None, None, :]
    bot = np.array(bot_rgb, dtype=np.float32)[None, None, :]
    arr = np.clip(top * (1.0 - y) + bot * y, 0, 255).astype(np.uint8)
    arr = np.broadcast_to(arr, (height, width, 3)).copy()
    return Image.fromarray(arr, mode="RGB")


def normalize_word(w: str) -> str:
    return "".join(ch for ch in w.lower() if ch.isalnum())


def build_caption_cards(words: list[dict], max_words: int = 4) -> list[dict]:
    cards = []
    for i in range(0, len(words), max_words):
        chunk = words[i : i + max_words]
        if not chunk:
            continue
        cards.append(
            {
                "start": chunk[0]["start"],
                "end": chunk[-1]["end"],
                "words": chunk,
            }
        )
    return cards


def align_scenes(scenes: list[dict], total_duration: float) -> list[dict]:
    """Asigna start_sec/end_sec coherentes con la duración real del audio."""
    if not scenes:
        return []
    weights = [max(1, len(s.get("narration", "").split())) for s in scenes]
    total_w = sum(weights)
    aligned = []
    cur = 0.0
    for idx, (sc, w) in enumerate(zip(scenes, weights)):
        dur = total_duration * (w / total_w)
        end = total_duration if idx == len(scenes) - 1 else cur + dur
        item = dict(sc)
        item["start_sec"] = cur
        item["end_sec"] = end
        aligned.append(item)
        cur = end
    return aligned


def draw_blue_editor_box(draw: ImageDraw.ImageDraw, x0: int, y0: int, x1: int, y1: int, scale: float) -> None:
    """Dibuja la caja azul de selección (#2F6FED) con 8 manijas blancas y círculo de rotación."""
    pad = int(10 * scale)
    bx0, by0, bx1, by1 = x0 - pad, y0 - pad, x1 + pad, y1 + pad
    draw.rectangle([bx0, by0, bx1, by1], fill=(47, 111, 237), outline=(140, 185, 255), width=max(2, int(3 * scale)))

    hs = max(4, int(7 * scale))
    mx = (bx0 + bx1) // 2
    my = (by0 + by1) // 2
    handles = [
        (bx0, by0), (mx, by0), (bx1, by0),
        (bx0, my),             (bx1, my),
        (bx0, by1), (mx, by1), (bx1, by1),
    ]
    for hx, hy in handles:
        draw.rectangle([hx - hs, hy - hs, hx + hs, hy + hs], fill=WHITE, outline=BLUE_BOX, width=max(1, int(2 * scale)))

    # Tallo y círculo de rotación superior
    stem = int(22 * scale)
    r = max(4, int(7 * scale))
    draw.line([(mx, by0), (mx, by0 - stem)], fill=WHITE, width=max(2, int(3 * scale)))
    draw.ellipse([mx - r, by0 - stem - r, mx + r, by0 - stem + r], fill=WHITE, outline=BLUE_BOX, width=max(1, int(2 * scale)))


def draw_scene_card(
    draw: ImageDraw.ImageDraw,
    scene: dict,
    scene_idx: int,
    progress: float,
    width: int,
    height: int,
    scale: float,
    font_title: ImageFont.ImageFont,
    font_body: ImageFont.ImageFont,
    font_small: ImageFont.ImageFont,
) -> None:
    """Dibuja una tarjeta 2D flat limpia y animada en el 60% inferior del frame."""
    margin_x = int(84 * scale)
    card_top = int(height * 0.36)
    card_bot = int(height * 0.86)
    card_w = width - 2 * margin_x

    # Efecto push-in sutil
    grow = int(14 * scale * progress)
    x0 = margin_x - grow // 2
    y0 = card_top - grow // 2
    x1 = width - margin_x + grow // 2
    y1 = card_bot + grow // 2

    radius = int(32 * scale)
    draw.rounded_rectangle(
        [x0, y0, x1, y1],
        radius=radius,
        fill=(15, 23, 42),
        outline=(71, 85, 105),
        width=max(2, int(4 * scale)),
    )

    # Barra superior de tarjeta
    bar_h = int(68 * scale)
    draw.rounded_rectangle([x0, y0, x1, y0 + bar_h], radius=radius, fill=(30, 41, 59))
    draw.rectangle([x0, y0 + bar_h // 2, x1, y0 + bar_h], fill=(30, 41, 59))

    # Puntos tipo ventana
    dot_r = max(5, int(10 * scale))
    dot_y = y0 + bar_h // 2
    for idx_d, color in enumerate([(239, 68, 68), (245, 158, 11), (34, 197, 94)]):
        dx = x0 + int((34 + idx_d * 34) * scale)
        draw.ellipse([dx - dot_r, dot_y - dot_r, dx + dot_r, dot_y + dot_r], fill=color)

    badge = f"ESCENA {scene_idx + 1}"
    draw.text((x1 - int(220 * scale), y0 + int(18 * scale)), badge, fill=ACCENT_YELLOW, font=font_small)

    # Contenido visual principal según prop_type
    prop = scene.get("prop_type", "card")
    cx = (x0 + x1) // 2
    cy = (y0 + bar_h + y1) // 2

    title_text = scene.get("card_title", f"Escena {scene_idx + 1}")
    bbox = draw.textbbox((0, 0), title_text, font=font_title)
    tw = bbox[2] - bbox[0]
    draw.text((cx - tw // 2, y0 + bar_h + int(56 * scale)), title_text, fill=WHITE, font=font_title)

    # Ilustración geométrica 2D flat
    if prop == "red_x":
        box_w = int(card_w * 0.62)
        box_h = int(220 * scale)
        draw.rounded_rectangle(
            [cx - box_w // 2, cy - box_h // 2, cx + box_w // 2, cy + box_h // 2],
            radius=int(20 * scale),
            fill=(51, 65, 85),
            outline=(148, 163, 184),
            width=max(2, int(3 * scale)),
        )
        sub = scene.get("card_subtitle", "SIN VERIFICAR")
        sb = draw.textbbox((0, 0), sub, font=font_body)
        draw.text((cx - (sb[2] - sb[0]) // 2, cy - (sb[3] - sb[1]) // 2), sub, fill=WHITE, font=font_body)
        # X roja animada
        arm = int(130 * scale * min(1.0, progress * 2.2 + 0.25))
        w_x = max(8, int(22 * scale))
        draw.line([(cx - arm, cy - arm), (cx + arm, cy + arm)], fill=RED_X, width=w_x)
        draw.line([(cx + arm, cy - arm), (cx - arm, cy + arm)], fill=RED_X, width=w_x)
    elif prop == "checklist":
        items = scene.get("card_bullets", ["Resolución 1080x1920", "30 fps H.264 / AAC", "Audio normalizado"])
        start_y = cy - int(110 * scale)
        for i, item in enumerate(items[:4]):
            iy = start_y + int(i * 78 * scale)
            check_x = x0 + int(76 * scale)
            r = max(10, int(18 * scale))
            done = progress >= (i * 0.2)
            col = (34, 197, 94) if done else (100, 116, 139)
            draw.ellipse([check_x - r, iy - r, check_x + r, iy + r], fill=col)
            draw.text((check_x + int(36 * scale), iy - int(18 * scale)), item, fill=WHITE, font=font_body)
    else:
        # Tarjeta de terminal / dato clave
        sub = scene.get("card_subtitle", "")
        box_w = int(card_w * 0.84)
        box_h = int(190 * scale)
        draw.rounded_rectangle(
            [cx - box_w // 2, cy - box_h // 2, cx + box_w // 2, cy + box_h // 2],
            radius=int(20 * scale),
            fill=(2, 6, 23),
            outline=BLUE_BOX,
            width=max(2, int(4 * scale)),
        )
        sb = draw.textbbox((0, 0), sub, font=font_body)
        draw.text((cx - (sb[2] - sb[0]) // 2, cy - (sb[3] - sb[1]) // 2), sub, fill=ACCENT_YELLOW, font=font_body)

    # Fuente verificada en el pie de tarjeta (si aplica)
    source = scene.get("source_label", "")
    if source:
        src_txt = f"Fuente: {source}"
        sb = draw.textbbox((0, 0), src_txt, font=font_small)
        draw.text((cx - (sb[2] - sb[0]) // 2, y1 - int(66 * scale)), src_txt, fill=MUTED_WHITE, font=font_small)


def draw_karaoke_caption(
    draw: ImageDraw.ImageDraw,
    card: dict,
    t: float,
    highlight_set: set[str],
    width: int,
    height: int,
    scale: float,
    font_cap: ImageFont.ImageFont,
) -> None:
    """Dibuja captions karaoke centrados arriba (~18–28%) con flex-wrap y caja azul #2F6FED."""
    words = card["words"]
    if not words:
        return

    max_line_w = int(width * 0.84)
    space_w = int(18 * scale)

    # Envolver en 1–2 líneas
    lines: list[list[dict]] = [[]]
    cur_w = 0
    for w in words:
        wb = draw.textbbox((0, 0), w["word"], font=font_cap)
        ww = wb[2] - wb[0]
        if lines[-1] and cur_w + space_w + ww > max_line_w:
            lines.append([w])
            cur_w = ww
        else:
            if lines[-1]:
                cur_w += space_w
            lines[-1].append(w)
            cur_w += ww

    line_h = int(84 * scale)
    start_y = int(height * 0.14)

    for li, line in enumerate(lines):
        widths = [draw.textbbox((0, 0), w["word"], font=font_cap)[2] for w in line]
        total_w = sum(widths) + space_w * max(0, len(line) - 1)
        x = (width - total_w) // 2
        y = start_y + li * line_h

        for w, ww in zip(line, widths):
            wb = draw.textbbox((0, 0), w["word"], font=font_cap)
            wh = wb[3] - wb[1]
            spoken = t >= w["start"]
            is_hl = normalize_word(w["word"]) in highlight_set

            if is_hl and spoken:
                draw_blue_editor_box(draw, x, y, x + ww, y + wh + int(8 * scale), scale)

            color = WHITE if spoken else MUTED_WHITE
            # Sombra sutil para contraste
            draw.text((x + 2, y + 2), w["word"], fill=(10, 14, 28), font=font_cap)
            draw.text((x, y), w["word"], fill=color, font=font_cap)
            x += ww + space_w


def get_audio_duration(audio_path: Path) -> float:
    cmd = [
        "ffprobe",
        "-v", "error",
        "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1",
        str(audio_path),
    ]
    out = subprocess.check_output(cmd, text=True).strip()
    return float(out)


def render_video(
    script_path: Path,
    words_path: Path,
    audio_path: Path,
    out_path: Path,
    width: int = 1080,
    height: int = 1920,
    fps: int = 30,
) -> None:
    script = json.loads(script_path.read_text(encoding="utf-8"))
    words = json.loads(words_path.read_text(encoding="utf-8"))
    duration = get_audio_duration(audio_path)
    total_frames = max(1, int(math.ceil(duration * fps)))

    scenes = align_scenes(script.get("scenes", []), duration)
    cards = build_caption_cards(words, max_words=4)
    scale = width / 1080.0

    font_cap = load_font(max(18, int(62 * scale)))
    font_title = load_font(max(16, int(48 * scale)))
    font_body = load_font(max(14, int(34 * scale)))
    font_small = load_font(max(12, int(26 * scale)))

    # Pre-generar fondos degradados por paleta
    bg_cache = [make_gradient(width, height, p[0], p[1]) for p in PALETTES]

    out_path.parent.mkdir(parents=True, exist_ok=True)
    ffmpeg_cmd = [
        "ffmpeg", "-y",
        "-f", "rawvideo",
        "-vcodec", "rawvideo",
        "-pix_fmt", "rgb24",
        "-s", f"{width}x{height}",
        "-r", str(fps),
        "-i", "-",
        "-i", str(audio_path),
        "-c:v", "libx264",
        "-preset", "fast",
        "-crf", "20",
        "-pix_fmt", "yuv420p",
        "-c:a", "aac",
        "-ar", "48000",
        "-ac", "2",
        "-b:a", "192k",
        "-movflags", "+faststart",
        "-shortest",
        str(out_path),
    ]

    proc = subprocess.Popen(ffmpeg_cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    assert proc.stdin is not None

    try:
        for f_idx in range(total_frames):
            t = f_idx / fps

            # Escena actual
            scene_idx = 0
            scene = scenes[0]
            for idx, sc in enumerate(scenes):
                if sc["start_sec"] <= t <= sc["end_sec"]:
                    scene_idx = idx
                    scene = sc
                    break
                if t > sc["end_sec"]:
                    scene_idx = idx
                    scene = sc

            sc_dur = max(0.01, scene["end_sec"] - scene["start_sec"])
            progress = max(0.0, min(1.0, (t - scene["start_sec"]) / sc_dur))

            img = bg_cache[scene_idx % len(bg_cache)].copy()
            draw = ImageDraw.Draw(img)

            # Tarjeta 2D flat inferior
            draw_scene_card(
                draw, scene, scene_idx, progress, width, height, scale,
                font_title, font_body, font_small,
            )

            # Caption karaoke superior
            active_card = None
            for c in cards:
                if c["start"] - 0.12 <= t <= c["end"] + 0.25:
                    active_card = c
                    break
            if active_card is None and cards and t < cards[0]["start"]:
                active_card = cards[0]

            if active_card is not None:
                hl = {normalize_word(x) for x in scene.get("highlight_words", [])}
                draw_karaoke_caption(draw, active_card, t, hl, width, height, scale, font_cap)

            proc.stdin.write(img.tobytes())
    finally:
        proc.stdin.close()

    stderr_out = proc.stderr.read().decode("utf-8", errors="ignore") if proc.stderr else ""
    ret = proc.wait()
    if ret != 0:
        raise RuntimeError(f"ffmpeg falló (código {ret}):\n{stderr_out[-1000:]}")

    print(f"OK [render Estilo F]: {out_path} ({width}x{height} @ {fps}fps, {duration:.2f}s)")


def main() -> int:
    parser = argparse.ArgumentParser(description="Renderiza un video vertical Estilo F con Pillow + ffmpeg.")
    parser.add_argument("--script", type=Path, required=True, help="Ruta a script.json")
    parser.add_argument("--words", type=Path, required=True, help="Ruta a words.json")
    parser.add_argument("--audio", type=Path, required=True, help="Ruta al audio (.mp3 o .wav)")
    parser.add_argument("--out", type=Path, required=True, help="Ruta de salida .mp4")
    parser.add_argument("--width", type=int, default=1080)
    parser.add_argument("--height", type=int, default=1920)
    parser.add_argument("--fps", type=int, default=30)
    args = parser.parse_args()

    render_video(
        script_path=args.script,
        words_path=args.words,
        audio_path=args.audio,
        out_path=args.out,
        width=args.width,
        height=args.height,
        fps=args.fps,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
