#!/usr/bin/env python3
"""Prepara sprites generados con IA (fondo verde #00FF00) para Estilo A — Dúo.

Quita el fondo verde chroma-key con supresión de spill, recorta con margen
y opcionalmente borra la boca estática para animar visemas de lip-sync.

Ejemplos:
    python3 scripts/prep_puppets.py --input raw_human.jpg --output sprites/human_idle.png
    python3 scripts/prep_puppets.py --input raw_human.jpg --output sprites/human_idle_nomouth.png \
        --erase-mouth 0.445,0.342,0.085,0.032
    python3 scripts/prep_puppets.py --input-dir ./raw_sprites --output-dir ./sprites
"""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
from PIL import Image


def chroma_key_and_crop(
    src_path: Path,
    dst_path: Path,
    *,
    pad: int = 16,
    low_excess: float = 35.0,
    high_excess: float = 95.0,
) -> Image.Image:
    """Elimina fondo verde (#00FF00), suprime spill verde y recorta al contenido."""
    im = Image.open(src_path).convert("RGBA")
    arr = np.array(im, dtype=np.float32)
    r, g, b = arr[..., 0], arr[..., 1], arr[..., 2]

    rb_max = np.maximum(r, b)
    green_excess = g - rb_max

    denom = max(1.0, high_excess - low_excess)
    alpha = np.clip((high_excess - green_excess) / denom, 0.0, 1.0)

    spill_mask = green_excess > 12.0
    arr[..., 1] = np.where(spill_mask, np.minimum(g, rb_max + 8.0), g)
    arr[..., 3] = (alpha * 255.0).astype(np.float32)

    out_im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGBA")
    bbox = out_im.getbbox()
    if bbox:
        x0, y0, x1, y1 = bbox
        x0 = max(0, x0 - pad)
        y0 = max(0, y0 - pad)
        x1 = min(out_im.width, x1 + pad)
        y1 = min(out_im.height, y1 + pad)
        out_im = out_im.crop((x0, y0, x1, y1))

    dst_path.parent.mkdir(parents=True, exist_ok=True)
    out_im.save(dst_path, optimize=True)
    return out_im


def erase_mouth(
    im_path: Path,
    out_path: Path,
    *,
    cx_pct: float,
    cy_pct: float,
    rx_pct: float,
    ry_pct: float,
) -> Image.Image:
    """Pinta un parche suave con el tono de piel cercano para borrar la boca estática."""
    im = Image.open(im_path).convert("RGBA")
    arr = np.array(im, dtype=np.float32)
    h, w = arr.shape[:2]
    cx, cy = int(w * cx_pct), int(h * cy_pct)
    rx, ry = max(1, int(w * rx_pct)), max(1, int(h * ry_pct))

    y_start = min(h - 1, max(0, cy + ry + 2))
    y_end = min(h, max(y_start + 1, cy + ry + 14))
    x_start = max(0, cx - rx)
    x_end = min(w, max(x_start + 1, cx + rx))
    ring = arr[y_start:y_end, x_start:x_end, :3]
    skin_rgb = np.median(ring.reshape(-1, 3), axis=0)

    yy, xx = np.ogrid[:h, :w]
    dist = ((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2
    blend = np.clip((1.15 - dist) / 0.45, 0.0, 1.0)[..., None]
    arr[..., :3] = arr[..., :3] * (1.0 - blend) + skin_rgb * blend

    out_im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGBA")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_im.save(out_path, optimize=True)
    return out_im


def _parse_mouth_spec(spec: str) -> tuple[float, float, float, float]:
    parts = [p.strip() for p in spec.split(",")]
    if len(parts) != 4:
        raise ValueError("--erase-mouth requiere 4 números: cx,cy,rx,ry (en fracciones 0..1)")
    vals = tuple(float(p) for p in parts)
    return vals  # type: ignore[return-value]


def main() -> int:
    parser = argparse.ArgumentParser(description="Chroma-key verde (#00FF00) y preparación de puppets IA para Estilo A Dúo.")
    parser.add_argument("--input", type=Path, help="Imagen individual a recortar (JPG/PNG/WEBP)")
    parser.add_argument("--output", type=Path, help="Ruta de salida PNG transparente")
    parser.add_argument("--input-dir", type=Path, help="Carpeta con imágenes raw a procesar en lote")
    parser.add_argument("--output-dir", type=Path, help="Carpeta de salida para modo --input-dir")
    parser.add_argument("--pad", type=int, default=16, help="Margen en píxeles alrededor del recorte (default: 16)")
    parser.add_argument(
        "--erase-mouth",
        default=None,
        help="Borra boca estática tras recortar: 'cx,cy,rx,ry' en fracciones 0..1 (ej: 0.445,0.342,0.085,0.032)",
    )
    args = parser.parse_args()

    if args.input and args.output:
        im = chroma_key_and_crop(args.input, args.output, pad=args.pad)
        print(f"OK sprite: {args.output} ({im.size[0]}x{im.size[1]})")
        if args.erase_mouth:
            cx, cy, rx, ry = _parse_mouth_spec(args.erase_mouth)
            erase_mouth(args.output, args.output, cx_pct=cx, cy_pct=cy, rx_pct=rx, ry_pct=ry)
            print(f"OK boca borrada: {args.output} @ ({cx},{cy})")
        return 0

    if args.input_dir and args.output_dir:
        exts = {".jpg", ".jpeg", ".png", ".webp"}
        files = sorted(p for p in args.input_dir.iterdir() if p.is_file() and p.suffix.lower() in exts)
        if not files:
            raise SystemExit(f"No se encontraron imágenes en {args.input_dir}")
        for f in files:
            out_path = args.output_dir / f"{f.stem}.png"
            im = chroma_key_and_crop(f, out_path, pad=args.pad)
            print(f"OK sprite: {out_path} ({im.size[0]}x{im.size[1]})")
        return 0

    parser.error("Debes pasar (--input y --output) o (--input-dir y --output-dir).")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
