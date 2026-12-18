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
        --out out/final.mp4 \
        [--font /ruta/a/fuente.ttf] [--lang es]
"""

import argparse
import json
import math
import subprocess
import sys
import tempfile
import unicodedata
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import get_lang_config, run_ffmpeg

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

DEFAULT_FONT_CANDIDATES = [
    # Linux
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    # macOS
    "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
    "/Library/Fonts/Arial Bold.ttf",
    # Windows
    r"C:\Windows\Fonts\arialbd.ttf",
    r"C:\Windows\Fonts\segoeuib.ttf",
]


def resolve_font_path(custom_font: Path | None = None) -> str | None:
    if custom_font is not None:
        if not custom_font.exists():
            raise FileNotFoundError(f"No existe la fuente especificada en --font: {custom_font}")
        return str(custom_font)
    for candidate in DEFAULT_FONT_CANDIDATES:
        if Path(candidate).exists():
            return candidate
    return None


def load_font(size: int, font_path: str | None = None) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    size = max(10, int(size))
    if font_path:
        return ImageFont.truetype(font_path, size)
    return ImageFont.load_default()


def _text_metrics(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.ImageFont) -> tuple[int, int, int, int]:
    """Devuelve (width, height, x_offset, y_offset) reales desde textbbox."""
    bbox = draw.textbbox((0, 0), text, font=font)
    return bbox[2] - bbox[0], bbox[3] - bbox[1], bbox[0], bbox[1]


def wrap_text(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.ImageFont, max_width: int) -> list[str]:
    """Envuelve texto respetando max_width usando bbox[2] - bbox[0]."""
    words = text.split()
    if not words:
        return []

    lines: list[str] = []
    current = ""
    for word in words:
        trial = f"{current} {word}".strip()
        tw, _, _, _ = _text_metrics(draw, trial, font)
        if tw <= max_width:
            current = trial
        else:
            if current:
                lines.append(current)
            word_w, _, _, _ = _text_metrics(draw, word, font)
            if word_w > max_width:
                chunk = ""
                for ch in word:
                    cand_w, _, _, _ = _text_metrics(draw, chunk + ch, font)
                    if chunk and cand_w > max_width:
                        lines.append(chunk)
                        chunk = ch
                    else:
                        chunk += ch
                current = chunk
            else:
                current = word
    if current:
        lines.append(current)
    return lines


def fit_wrapped_text(
    draw: ImageDraw.ImageDraw,
    text: str,
    font_path: str | None,
    base_size: int,
    min_size: int,
    max_width: int,
    max_height: int,
    line_spacing: float = 1.22,
) -> tuple[ImageFont.ImageFont, list[str], int]:
    """Ajusta tamaño de fuente y saltos de línea hasta que el texto quepa dentro de max_width x max_height."""
    size = max(min_size, base_size)
    best_font = load_font(size, font_path)
    best_lines = wrap_text(draw, text, best_font, max_width)
    line_h = max(12, int(size * line_spacing))

    while size >= min_size:
        font = load_font(size, font_path)
        lines = wrap_text(draw, text, font, max_width)
        line_h = max(12, int(size * line_spacing))
        total_h = len(lines) * line_h
        max_w_seen = max((_text_metrics(draw, ln, font)[0] for ln in lines), default=0)
        if total_h <= max_height and max_w_seen <= max_width:
            return font, lines, line_h
        best_font, best_lines = font, lines
        if font_path is None:
            break
        size -= 2

    max_lines = max(1, max_height // max(1, line_h))
    if len(best_lines) > max_lines:
        best_lines = best_lines[:max_lines]
        last = best_lines[-1]
        while len(last) > 1 and _text_metrics(draw, last + "…", best_font)[0] > max_width:
            last = last[:-1]
        best_lines[-1] = last.rstrip() + "…"
    return best_font, best_lines, line_h


def draw_centered_lines(
    draw: ImageDraw.ImageDraw,
    lines: list[str],
    font: ImageFont.ImageFont,
    cx: int,
    top_y: int,
    line_h: int,
    fill: tuple[int, int, int],
) -> None:
    for idx, line in enumerate(lines):
        tw, _, ox, oy = _text_metrics(draw, line, font)
        draw.text((cx - tw // 2 - ox, top_y + idx * line_h - oy), line, fill=fill, font=font)


def make_gradient(width: int, height: int, top_rgb: tuple[int, int, int], bot_rgb: tuple[int, int, int]) -> Image.Image:
    y = np.linspace(0.0, 1.0, height, dtype=np.float32)[:, None, None]
    top = np.array(top_rgb, dtype=np.float32)[None, None, :]
    bot = np.array(bot_rgb, dtype=np.float32)[None, None, :]
    arr = np.clip(top * (1.0 - y) + bot * y, 0, 255).astype(np.uint8)
    arr = np.broadcast_to(arr, (height, width, 3)).copy()
    return Image.fromarray(arr, mode="RGB")


def normalize_word(w: str) -> str:
    decomposed = unicodedata.normalize("NFKD", w.lower())
    stripped = "".join(ch for ch in decomposed if not unicodedata.combining(ch))
    return "".join(ch for ch in stripped if ch.isalnum())


def build_caption_cards(words: list[dict], max_words: int = 4) -> list[dict]:
    cards = []
    for i in range(0, len(words), max_words):
        chunk = words[i : i + max_words]
        if not chunk:
            continue
        cards.append(
            {
                "start": float(chunk[0]["start"]),
                "end": float(chunk[-1]["end"]),
                "words": chunk,
            }
        )
    # Precalcular ventanas de visualización sin solapamiento entre tarjetas consecutivas
    for idx, c in enumerate(cards):
        prev_end = cards[idx - 1]["display_end"] if idx > 0 else 0.0
        next_start = cards[idx + 1]["start"] if idx + 1 < len(cards) else None
        c["display_start"] = max(prev_end, c["start"] - 0.12) if idx > 0 else max(0.0, c["start"] - 0.12)
        end_bound = c["end"] + 0.25
        if next_start is not None:
            end_bound = min(end_bound, next_start)
        c["display_end"] = max(c["display_start"], end_bound)
    return cards


def _align_scenes_proportional(scenes: list[dict], total_duration: float) -> list[dict]:
    weights = [max(1, len(s.get("narration", "").split())) for s in scenes]
    total_w = sum(weights)
    aligned = []
    cur = 0.0
    for idx, (sc, w) in enumerate(zip(scenes, weights)):
        dur = total_duration * (w / total_w)
        end = total_duration if idx == len(scenes) - 1 else cur + dur
        item = dict(sc)
        item["start_sec"] = round(cur, 3)
        item["end_sec"] = round(end, 3)
        aligned.append(item)
        cur = end
    return aligned


def align_scenes(scenes: list[dict], total_duration: float, words: list[dict] | None = None) -> list[dict]:
    """Alinea inicio/fin de cada escena usando los timestamps reales de `words.json`.

    Hace matching secuencial de los tokens normalizados de `narration` contra `words`.
    Si `words` está vacío o no alcanza para alinear todas las escenas, cae a reparto proporcional.
    """
    if not scenes:
        return []
    if not words:
        return _align_scenes_proportional(scenes, total_duration)

    norm_words = [normalize_word(str(w.get("word", ""))) for w in words]
    n_words = len(words)
    cursor = 0
    matched_spans: list[tuple[int, int] | None] = []

    for sc in scenes:
        nar_tokens = [normalize_word(tok) for tok in str(sc.get("narration", "")).split()]
        nar_tokens = [t for t in nar_tokens if t]
        if not nar_tokens or cursor >= n_words:
            matched_spans.append(None)
            continue

        first_idx: int | None = None
        last_idx: int | None = None
        for tok in nar_tokens:
            found: int | None = None
            limit = min(n_words, cursor + 4)
            for j in range(cursor, limit):
                if norm_words[j] == tok:
                    found = j
                    break
            if found is not None:
                if first_idx is None:
                    first_idx = found
                last_idx = found
                cursor = found + 1
            elif cursor < n_words:
                # Tolerancia si TTS partió o alteró un token puntual
                if first_idx is None:
                    first_idx = cursor
                last_idx = cursor
                cursor += 1

        if first_idx is not None and last_idx is not None:
            matched_spans.append((first_idx, last_idx))
        else:
            matched_spans.append(None)

    # Si alguna escena no pudo alinearse con words, usar fallback proporcional
    if any(span is None for span in matched_spans):
        return _align_scenes_proportional(scenes, total_duration)

    aligned: list[dict] = []
    for idx, (sc, span) in enumerate(zip(scenes, matched_spans)):
        assert span is not None
        start_i, end_i = span
        item = dict(sc)
        if idx == 0:
            start_sec = 0.0
        else:
            prev_span = matched_spans[idx - 1]
            assert prev_span is not None
            prev_end = float(words[prev_span[1]]["end"])
            cur_start = float(words[start_i]["start"])
            # Mantener monotonicidad estricta respecto a la escena previa
            start_sec = max(aligned[-1]["start_sec"], prev_end, cur_start)
        item["start_sec"] = round(min(start_sec, total_duration), 3)
        aligned.append(item)

    for idx in range(len(aligned)):
        if idx < len(aligned) - 1:
            end_sec = max(aligned[idx]["start_sec"], aligned[idx + 1]["start_sec"])
        else:
            end_sec = total_duration
        aligned[idx]["end_sec"] = round(end_sec, 3)

    return aligned


def draw_blue_editor_box(draw: ImageDraw.ImageDraw, x0: int, y0: int, x1: int, y1: int, scale: float) -> None:
    """Dibuja la caja azul de selección (#2F6FED) con 8 manijas blancas y círculo de rotación."""
    pad = int(10 * scale)
    bx0, by0, bx1, by1 = x0 - pad, y0 - pad, x1 + pad, y1 + pad
    draw.rectangle([bx0, by0, bx1, by1], fill=BLUE_BOX, outline=(140, 185, 255), width=max(2, int(3 * scale)))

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
    font_path: str | None,
    lang_cfg: dict[str, str],
) -> None:
    """Dibuja una tarjeta 2D flat limpia y animada con auto-ajuste de textos largos."""
    margin_x = int(84 * scale)
    card_top = int(height * 0.36)
    card_bot = int(height * 0.86)

    grow = int(14 * scale * progress)
    x0 = max(int(24 * scale), margin_x - grow // 2)
    y0 = card_top - grow // 2
    x1 = min(width - int(24 * scale), width - margin_x + grow // 2)
    y1 = card_bot + grow // 2
    inner_w = max(80, (x1 - x0) - int(96 * scale))

    radius = int(32 * scale)
    draw.rounded_rectangle(
        [x0, y0, x1, y1],
        radius=radius,
        fill=(15, 23, 42),
        outline=(71, 85, 105),
        width=max(2, int(4 * scale)),
    )

    bar_h = int(68 * scale)
    draw.rounded_rectangle([x0, y0, x1, y0 + bar_h], radius=radius, fill=(30, 41, 59))
    draw.rectangle([x0, y0 + bar_h // 2, x1, y0 + bar_h], fill=(30, 41, 59))

    dot_r = max(5, int(10 * scale))
    dot_y = y0 + bar_h // 2
    for idx_d, color in enumerate([(239, 68, 68), (245, 158, 11), (34, 197, 94)]):
        dx = x0 + int((34 + idx_d * 34) * scale)
        draw.ellipse([dx - dot_r, dot_y - dot_r, dx + dot_r, dot_y + dot_r], fill=color)

    font_small = load_font(max(12, int(26 * scale)), font_path)
    badge = f"{lang_cfg['scene_label']} {scene_idx + 1}"
    bw, _, box_x, box_y = _text_metrics(draw, badge, font_small)
    draw.text((x1 - bw - int(32 * scale) - box_x, y0 + int(20 * scale) - box_y), badge, fill=ACCENT_YELLOW, font=font_small)

    cx = (x0 + x1) // 2

    title_text = scene.get("card_title", f"{lang_cfg['scene_label'].title()} {scene_idx + 1}")
    title_top = y0 + bar_h + int(34 * scale)
    title_max_h = int(140 * scale)
    font_title, title_lines, title_lh = fit_wrapped_text(
        draw,
        title_text,
        font_path,
        base_size=max(16, int(46 * scale)),
        min_size=max(12, int(24 * scale)),
        max_width=inner_w,
        max_height=title_max_h,
    )
    draw_centered_lines(draw, title_lines, font_title, cx, title_top, title_lh, WHITE)

    body_top = title_top + len(title_lines) * title_lh + int(28 * scale)
    footer_h = int(84 * scale) if scene.get("source_label") else int(36 * scale)
    body_bot = y1 - footer_h
    body_h = max(int(140 * scale), body_bot - body_top)
    cy = body_top + body_h // 2

    prop = scene.get("prop_type", "card")

    if prop == "red_x":
        box_w = int((x1 - x0) * 0.84)
        box_h = min(int(260 * scale), body_h - int(20 * scale))
        bx0, by0 = cx - box_w // 2, cy - box_h // 2
        bx1, by1 = cx + box_w // 2, cy + box_h // 2
        draw.rounded_rectangle(
            [bx0, by0, bx1, by1],
            radius=int(20 * scale),
            fill=(51, 65, 85),
            outline=(148, 163, 184),
            width=max(2, int(3 * scale)),
        )
        sub = scene.get("card_subtitle", lang_cfg["unverified_label"])
        f_sub, sub_lines, sub_lh = fit_wrapped_text(
            draw,
            sub,
            font_path,
            base_size=max(14, int(34 * scale)),
            min_size=max(11, int(20 * scale)),
            max_width=box_w - int(48 * scale),
            max_height=box_h - int(36 * scale),
        )
        sub_y = cy - (len(sub_lines) * sub_lh) // 2
        draw_centered_lines(draw, sub_lines, f_sub, cx, sub_y, sub_lh, WHITE)

        arm = int(min(box_w, box_h) * 0.42 * min(1.0, progress * 2.2 + 0.25))
        w_x = max(6, int(20 * scale))
        draw.line([(cx - arm, cy - arm), (cx + arm, cy + arm)], fill=RED_X, width=w_x)
        draw.line([(cx + arm, cy - arm), (cx - arm, cy + arm)], fill=RED_X, width=w_x)

    elif prop == "checklist":
        items = scene.get("card_bullets", ["1080x1920", "30 fps H.264 / AAC", "-14 LUFS"])[:4]
        slot_h = max(int(48 * scale), body_h // max(1, len(items)))
        check_x = x0 + int(68 * scale)
        text_x = check_x + int(38 * scale)
        avail_w = max(80, x1 - text_x - int(40 * scale))
        r = max(8, int(15 * scale))

        for i, item in enumerate(items):
            row_top = body_top + i * slot_h
            f_bul, bul_lines, bul_lh = fit_wrapped_text(
                draw,
                str(item),
                font_path,
                base_size=max(13, int(32 * scale)),
                min_size=max(10, int(18 * scale)),
                max_width=avail_w,
                max_height=max(24, slot_h - int(12 * scale)),
            )
            block_h = len(bul_lines) * bul_lh
            text_y = row_top + max(0, (slot_h - block_h) // 2)
            cy_dot = text_y + bul_lh // 2
            done = progress >= (i * 0.2)
            col = (34, 197, 94) if done else (100, 116, 139)
            draw.ellipse([check_x - r, cy_dot - r, check_x + r, cy_dot + r], fill=col)
            for li, ln in enumerate(bul_lines):
                _, _, ox, oy = _text_metrics(draw, ln, f_bul)
                draw.text((text_x - ox, text_y + li * bul_lh - oy), ln, fill=WHITE, font=f_bul)

    else:
        sub = scene.get("card_subtitle", "")
        box_w = int((x1 - x0) * 0.88)
        box_h = min(int(260 * scale), body_h - int(20 * scale))
        bx0, by0 = cx - box_w // 2, cy - box_h // 2
        bx1, by1 = cx + box_w // 2, cy + box_h // 2
        draw.rounded_rectangle(
            [bx0, by0, bx1, by1],
            radius=int(20 * scale),
            fill=(2, 6, 23),
            outline=BLUE_BOX,
            width=max(2, int(4 * scale)),
        )
        f_sub, sub_lines, sub_lh = fit_wrapped_text(
            draw,
            sub,
            font_path,
            base_size=max(14, int(34 * scale)),
            min_size=max(11, int(20 * scale)),
            max_width=box_w - int(48 * scale),
            max_height=box_h - int(36 * scale),
        )
        sub_y = cy - (len(sub_lines) * sub_lh) // 2
        draw_centered_lines(draw, sub_lines, f_sub, cx, sub_y, sub_lh, ACCENT_YELLOW)

    source = scene.get("source_label", "")
    if source:
        src_txt = f"{lang_cfg['source_prefix']} {source}"
        f_src, src_lines, src_lh = fit_wrapped_text(
            draw,
            src_txt,
            font_path,
            base_size=max(11, int(24 * scale)),
            min_size=max(10, int(16 * scale)),
            max_width=inner_w,
            max_height=int(56 * scale),
        )
        draw_centered_lines(draw, src_lines, f_src, cx, y1 - int(62 * scale), src_lh, MUTED_WHITE)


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
    """Dibuja captions karaoke centrados arriba (~14–28%) usando bbox[2]-bbox[0] y compensando bbox[1]."""
    words = card["words"]
    if not words:
        return

    max_line_w = int(width * 0.84)
    space_w = int(18 * scale)

    lines: list[list[dict]] = [[]]
    cur_w = 0
    for w in words:
        ww, _, _, _ = _text_metrics(draw, w["word"], font_cap)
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
        metrics = [_text_metrics(draw, w["word"], font_cap) for w in line]
        total_w = sum(m[0] for m in metrics) + space_w * max(0, len(line) - 1)
        x = (width - total_w) // 2
        y = start_y + li * line_h

        for w, (ww, wh, ox, oy) in zip(line, metrics):
            spoken = t >= w["start"]
            is_hl = normalize_word(w["word"]) in highlight_set

            if is_hl and spoken:
                draw_blue_editor_box(draw, x, y, x + ww, y + wh, scale)

            color = WHITE if spoken else MUTED_WHITE
            draw_x = x - ox
            draw_y = y - oy
            draw.text((draw_x + 2, draw_y + 2), w["word"], fill=(10, 14, 28), font=font_cap)
            draw.text((draw_x, draw_y), w["word"], fill=color, font=font_cap)
            x += ww + space_w


def get_audio_duration(audio_path: Path) -> float:
    proc = run_ffmpeg(
        [
            "ffprobe",
            "-v", "error",
            "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1",
            str(audio_path),
        ],
        context="ffprobe audio duration",
    )
    return float(proc.stdout.strip())


def render_video(
    script_path: Path,
    words_path: Path,
    audio_path: Path,
    out_path: Path,
    width: int = 1080,
    height: int = 1920,
    fps: int = 30,
    custom_font: Path | None = None,
    lang: str = "es",
) -> None:
    script = json.loads(script_path.read_text(encoding="utf-8"))
    raw_scenes = script.get("scenes", [])
    if not raw_scenes:
        raise ValueError(f"El guion {script_path} no contiene escenas en 'scenes'.")

    words = json.loads(words_path.read_text(encoding="utf-8"))
    duration = get_audio_duration(audio_path)
    total_frames = max(1, int(math.ceil(duration * fps)))

    scenes = align_scenes(raw_scenes, duration, words=words)
    cards = build_caption_cards(words, max_words=4)
    scale = width / 1080.0

    lang_cfg = get_lang_config(lang)
    font_path = resolve_font_path(custom_font)
    font_cap = load_font(max(18, int(62 * scale)), font_path)

    bg_cache = [make_gradient(width, height, p[0], p[1]) for p in PALETTES]

    out_path.parent.mkdir(parents=True, exist_ok=True)
    ffmpeg_cmd = [
        "ffmpeg", "-y",
        "-loglevel", "error",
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

    with tempfile.TemporaryFile() as stderr_file:
        proc = subprocess.Popen(ffmpeg_cmd, stdin=subprocess.PIPE, stderr=stderr_file)
        assert proc.stdin is not None

        try:
            for f_idx in range(total_frames):
                t = f_idx / fps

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

                draw_scene_card(draw, scene, scene_idx, progress, width, height, scale, font_path, lang_cfg)

                active_card = None
                for c in cards:
                    if c["display_start"] <= t < c["display_end"]:
                        active_card = c
                        break
                if active_card is None and cards and t < cards[0]["display_start"]:
                    active_card = cards[0]

                if active_card is not None:
                    hl = {normalize_word(x) for x in scene.get("highlight_words", [])}
                    draw_karaoke_caption(draw, active_card, t, hl, width, height, scale, font_cap)

                proc.stdin.write(img.tobytes())
        finally:
            proc.stdin.close()

        ret = proc.wait()
        stderr_file.seek(0)
        stderr_out = stderr_file.read().decode("utf-8", errors="ignore")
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
    parser.add_argument("--font", type=Path, default=None, help="Ruta opcional a archivo .ttf/.otf")
    parser.add_argument("--lang", default="es", help="Idioma para etiquetas UI (es, en)")
    args = parser.parse_args()

    render_video(
        script_path=args.script,
        words_path=args.words,
        audio_path=args.audio,
        out_path=args.out,
        width=args.width,
        height=args.height,
        fps=args.fps,
        custom_font=args.font,
        lang=args.lang,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
