#!/usr/bin/env python3
"""Utilidades compartidas para los scripts de video-viral-skill."""

from __future__ import annotations

import datetime
import json
import re
import subprocess
from pathlib import Path

LANG_CONFIG: dict[str, dict[str, str]] = {
    "es": {
        "scene_label": "ESCENA",
        "source_prefix": "Fuente:",
        "unverified_label": "SIN VERIFICAR",
        "default_voice": "es-MX-JorgeNeural",
    },
    "en": {
        "scene_label": "SCENE",
        "source_prefix": "Source:",
        "unverified_label": "UNVERIFIED",
        "default_voice": "en-US-AndrewNeural",
    },
}


def get_lang_config(lang: str = "es") -> dict[str, str]:
    key = (lang or "es").strip().lower()
    if key not in LANG_CONFIG:
        supported = ", ".join(sorted(LANG_CONFIG))
        raise ValueError(f"Idioma no soportado: {lang!r}. Opciones válidas: {supported}")
    return LANG_CONFIG[key]


def run_ffmpeg(cmd: list[str], context: str = "ffmpeg") -> subprocess.CompletedProcess[str]:
    """Ejecuta ffmpeg/ffprobe capturando stderr y mostrando las últimas líneas si falla."""
    proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if proc.returncode != 0:
        stderr_lines = [ln for ln in (proc.stderr or "").splitlines() if ln.strip()]
        tail = "\n".join(stderr_lines[-15:]) if stderr_lines else "(sin salida en stderr)"
        raise RuntimeError(
            f"{context} falló (código {proc.returncode}):\n"
            f"Comando: {' '.join(cmd)}\n"
            f"Últimas líneas de stderr:\n{tail}"
        )
    return proc


def slugify(text: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return s or "untitled"


def load_history(history_path: Path) -> dict:
    if not history_path.exists():
        return {"schema_version": 1, "entries": []}
    data = json.loads(history_path.read_text(encoding="utf-8"))
    if isinstance(data, list):
        return {"schema_version": 1, "entries": data}
    data.setdefault("schema_version", 1)
    data.setdefault("entries", [])
    return data


def check_duplicate(history: dict, title: str, slug: str) -> dict | None:
    norm_title = title.strip().lower()
    norm_slug = slug.strip().lower()
    for entry in history.get("entries", []):
        if (
            str(entry.get("title", "")).strip().lower() == norm_title
            or str(entry.get("slug", "")).strip().lower() == norm_slug
        ):
            return entry
    return None


def next_video_id(history: dict) -> str:
    max_num = 0
    for entry in history.get("entries", []):
        m = re.match(r"^VV-(\d+)$", str(entry.get("id", "")))
        if m:
            max_num = max(max_num, int(m.group(1)))
    return f"VV-{max_num + 1:03d}"


def append_history_entry(
    history_path: Path,
    history: dict,
    *,
    title: str,
    slug: str,
    style: str,
    duration_sec: float,
    video_path: Path,
) -> dict:
    new_entry = {
        "id": next_video_id(history),
        "date": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "title": title,
        "slug": slug,
        "style": style,
        "duration_sec": duration_sec,
        "video_path": str(video_path),
    }
    history["entries"].append(new_entry)
    history_path.parent.mkdir(parents=True, exist_ok=True)
    history_path.write_text(json.dumps(history, ensure_ascii=False, indent=2), encoding="utf-8")
    return new_entry
