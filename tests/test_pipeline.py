"""Pruebas automatizadas del repositorio video-viral-skill (v3).

Ejecutar con:
    python3 -m unittest discover -s tests -v
"""

import asyncio
import importlib.util
import json
import subprocess
import sys
import tempfile
import types
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
DEMO_DIR = REPO_ROOT / "examples" / "demo_estilo_f"
SCRIPTS_DIR = REPO_ROOT / "scripts"


def _load_script_module(name: str, filename: str):
    spec = importlib.util.spec_from_file_location(name, SCRIPTS_DIR / filename)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class TestVideoViralSkill(unittest.TestCase):
    # --- 3 tests originales conservados ---

    def test_example_json_files_are_valid_and_sourced(self) -> None:
        script = json.loads((DEMO_DIR / "script.json").read_text(encoding="utf-8"))
        self.assertEqual(script["style"], "F")
        self.assertGreaterEqual(len(script["scenes"]), 1)
        self.assertGreaterEqual(len(script["verified_facts"]), 1)
        for fact in script["verified_facts"]:
            self.assertTrue(fact["source_url"].startswith("https://"))
        self.assertIn("dramatization_notes", script)

        review = json.loads((DEMO_DIR / "expected_review.json").read_text(encoding="utf-8"))
        self.assertLessEqual(review["creative_potential_score"], 95)
        self.assertEqual(review["verdict"], "APROBADO")
        self.assertTrue(review["factual_audit"]["all_claims_sourced"])

        rejected = json.loads((DEMO_DIR / "expected_review_rejected.json").read_text(encoding="utf-8"))
        self.assertLess(rejected["creative_potential_score"], 85)
        self.assertEqual(rejected["verdict"], "REHACER")
        self.assertGreater(len(rejected["critical_issues"]), 0)

        history_tpl = json.loads((REPO_ROOT / "examples" / "history_template.json").read_text(encoding="utf-8"))
        self.assertEqual(history_tpl["schema_version"], 1)
        self.assertGreaterEqual(len(history_tpl["entries"]), 1)

        words = json.loads((DEMO_DIR / "words_sample.json").read_text(encoding="utf-8"))
        self.assertGreater(len(words), 0)
        for item in words:
            self.assertIn("word", item)
            self.assertGreaterEqual(item["end"], item["start"])

    def test_tts_palabras_mock_offline(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            txt = tmp_path / "texto.txt"
            txt.write_text("Prueba corta de voz y subtítulos sincronizados.", encoding="utf-8")
            audio = tmp_path / "voz.wav"
            words = tmp_path / "palabras.json"

            proc = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPTS_DIR / "tts_palabras.py"),
                    str(txt),
                    str(audio),
                    str(words),
                    "--mock",
                ],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc.returncode, 0, msg=proc.stderr)
            self.assertTrue(audio.exists())
            self.assertGreater(audio.stat().st_size, 1000)

            parsed = json.loads(words.read_text(encoding="utf-8"))
            self.assertEqual(len(parsed), 7)
            self.assertEqual(parsed[0]["word"], "Prueba")

    def test_end_to_end_demo_render_and_qc(self) -> None:
        """Ejecuta el pipeline completo en resolución reducida (360x640 @ 15fps) para validar todo el flujo."""
        with tempfile.TemporaryDirectory() as tmp:
            out_dir = Path(tmp) / "demo_run"
            history_file = Path(tmp) / "history.json"
            proc = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPTS_DIR / "run_pipeline.py"),
                    "--script", str(DEMO_DIR / "script.json"),
                    "--out-dir", str(out_dir),
                    "--history", str(history_file),
                    "--mock-tts",
                    "--width", "360",
                    "--height", "640",
                    "--fps", "15",
                ],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc.returncode, 0, msg=f"STDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}")
            self.assertTrue((out_dir / "final.mp4").exists())
            self.assertTrue((out_dir / "qc" / "contact_sheet.png").exists())

            qc_report = json.loads((out_dir / "05_qc_report.json").read_text(encoding="utf-8"))
            self.assertEqual(qc_report["verdict"], "LISTO", msg=qc_report)
            self.assertTrue(qc_report["ffprobe_ok"])
            self.assertEqual(qc_report["metrics"]["width"], 360)
            self.assertEqual(qc_report["metrics"]["height"], 640)
            self.assertEqual(qc_report["metrics"]["audio_codec"], "aac")
            self.assertEqual(qc_report["metrics"]["audio_sample_rate"], 48000)
            self.assertEqual(qc_report["defects"], [])

    # --- 5 nuevos tests v3 ---

    def test_script_prevalidation_rejects_bad_url_and_excess_duration(self) -> None:
        """1. Validación previa de script.json falla con URL inválida o duración > 180 s."""
        base = json.loads((DEMO_DIR / "script.json").read_text(encoding="utf-8"))

        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            history_file = tmp_path / "history.json"

            # Caso A: source_url inválida (http:// en lugar de https://)
            bad_url = json.loads(json.dumps(base))
            bad_url["verified_facts"][0]["source_url"] = "http://ejemplo-inseguro.test/fuente"
            bad_url_path = tmp_path / "bad_url.json"
            bad_url_path.write_text(json.dumps(bad_url), encoding="utf-8")

            p1 = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPTS_DIR / "run_pipeline.py"),
                    "--script", str(bad_url_path),
                    "--out-dir", str(tmp_path / "out1"),
                    "--history", str(history_file),
                    "--mock-tts",
                ],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertNotEqual(p1.returncode, 0)
            self.assertIn("https://", p1.stderr)

            # Caso B: target_duration_sec > 180
            too_long = json.loads(json.dumps(base))
            too_long["target_duration_sec"] = 240
            too_long_path = tmp_path / "too_long.json"
            too_long_path.write_text(json.dumps(too_long), encoding="utf-8")

            p2 = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPTS_DIR / "run_pipeline.py"),
                    "--script", str(too_long_path),
                    "--out-dir", str(tmp_path / "out2"),
                    "--history", str(history_file),
                    "--mock-tts",
                ],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertNotEqual(p2.returncode, 0)
            self.assertIn("180", p2.stderr)

    def test_history_duplicate_detection_and_auto_registration(self) -> None:
        """2. Detección de duplicados en history.json y registro automático tras pasar QC."""
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            history_file = tmp_path / "history.json"

            # Primera corrida: debe pasar QC y registrar VV-001
            p1 = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPTS_DIR / "run_pipeline.py"),
                    "--script", str(DEMO_DIR / "script.json"),
                    "--out-dir", str(tmp_path / "run1"),
                    "--history", str(history_file),
                    "--mock-tts",
                    "--width", "360",
                    "--height", "640",
                    "--fps", "15",
                ],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(p1.returncode, 0, msg=p1.stderr)
            self.assertTrue(history_file.exists())
            hist = json.loads(history_file.read_text(encoding="utf-8"))
            self.assertEqual(len(hist["entries"]), 1)
            self.assertEqual(hist["entries"][0]["id"], "VV-001")

            # Segunda corrida sin --allow-duplicate: debe abortar por duplicado
            p2 = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPTS_DIR / "run_pipeline.py"),
                    "--script", str(DEMO_DIR / "script.json"),
                    "--out-dir", str(tmp_path / "run2"),
                    "--history", str(history_file),
                    "--mock-tts",
                    "--width", "360",
                    "--height", "640",
                    "--fps", "15",
                ],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertNotEqual(p2.returncode, 0)
            self.assertIn("--allow-duplicate", p2.stderr)

            # Tercera corrida con --allow-duplicate: debe completar y registrar VV-002
            p3 = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPTS_DIR / "run_pipeline.py"),
                    "--script", str(DEMO_DIR / "script.json"),
                    "--out-dir", str(tmp_path / "run3"),
                    "--history", str(history_file),
                    "--allow-duplicate",
                    "--mock-tts",
                    "--width", "360",
                    "--height", "640",
                    "--fps", "15",
                ],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(p3.returncode, 0, msg=p3.stderr)
            hist2 = json.loads(history_file.read_text(encoding="utf-8"))
            self.assertEqual(len(hist2["entries"]), 2)
            self.assertEqual(hist2["entries"][1]["id"], "VV-002")

    def test_render_estilo_f_long_spanish_texts_passes_qc(self) -> None:
        """3. Render de Estilo F con textos largos en español no crashea y pasa qc_check.py."""
        long_script = {
            "version": 1,
            "style": "F",
            "title": "Prueba de textos largos en español",
            "target_duration_sec": 12,
            "verified_facts": [
                {
                    "claim": "Dato de prueba con fuente válida.",
                    "source_url": "https://example.org/fuente-larga",
                    "source_label": "Instituto Internacional de Documentación Técnica (2026)",
                }
            ],
            "dramatization_notes": ["Tarjetas de prueba para comprobar salto de línea y auto-ajuste."],
            "scenes": [
                {
                    "id": 1,
                    "narration": "Texto corto de narración para probar título y subtítulo muy extensos.",
                    "prop_type": "red_x",
                    "card_title": "ESTE ES UN TÍTULO EXTRAORDINARIAMENTE LARGO EN ESPAÑOL QUE DEBE ENVOLVERSE SIN CORTARSE",
                    "card_subtitle": "SUBTÍTULO EXTENSO CON PALABRAS COMPUESTAS COMO ANTICONSTITUCIONALIDAD Y EXPLICACIONES DETALLADAS",
                    "highlight_words": ["título", "extensos"],
                    "source_label": "Instituto Internacional de Documentación Técnica (2026)",
                },
                {
                    "id": 2,
                    "narration": "Segunda escena con viñetas largas en formato checklist.",
                    "prop_type": "checklist",
                    "card_title": "LISTA DE VERIFICACIÓN COMPLETA PARA TEXTOS LARGOS EN TARJETAS VERTICALES",
                    "card_bullets": [
                        "Primera viñeta sumamente larga que describe múltiples pasos de validación automática sin desbordar el margen derecho",
                        "Segunda viñeta con detalles adicionales sobre contraste tipográfico, fuentes multiplataforma y lectura en móvil",
                        "Tercera viñeta comprobando que tres elementos extensos conviven sin solaparse verticalmente",
                    ],
                    "highlight_words": ["viñetas", "checklist"],
                    "source_label": "Instituto Internacional de Documentación Técnica (2026)",
                },
            ],
        }

        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            script_path = tmp_path / "long_script.json"
            script_path.write_text(json.dumps(long_script, ensure_ascii=False), encoding="utf-8")
            out_dir = tmp_path / "long_out"
            history_file = tmp_path / "history.json"

            proc = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPTS_DIR / "run_pipeline.py"),
                    "--script", str(script_path),
                    "--out-dir", str(out_dir),
                    "--history", str(history_file),
                    "--mock-tts",
                    "--width", "360",
                    "--height", "640",
                    "--fps", "15",
                ],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc.returncode, 0, msg=f"STDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}")
            qc = json.loads((out_dir / "05_qc_report.json").read_text(encoding="utf-8"))
            self.assertEqual(qc["verdict"], "LISTO", msg=qc)
            self.assertEqual(qc["defects"], [])

    def test_tts_edge_raises_when_zero_words_received(self) -> None:
        """4. synthesize_edge_tts lanza RuntimeError cuando no llegan eventos WordBoundary (sin internet)."""
        tts_mod = _load_script_module("tts_palabras", "tts_palabras.py")

        class FakeCommunicate:
            def __init__(self, *args, **kwargs):
                pass

            async def stream(self):
                # Emite bytes de audio válidos pero 0 eventos WordBoundary
                yield {"type": "audio", "data": b"\xff\xfb\x90\x00" * 64}

        fake_edge_tts = types.ModuleType("edge_tts")
        fake_edge_tts.Communicate = FakeCommunicate  # type: ignore[attr-defined]

        prev = sys.modules.get("edge_tts")
        sys.modules["edge_tts"] = fake_edge_tts
        try:
            with tempfile.TemporaryDirectory() as tmp:
                tmp_path = Path(tmp)
                audio_out = tmp_path / "out.mp3"
                words_out = tmp_path / "words.json"
                with self.assertRaises(RuntimeError) as ctx:
                    asyncio.run(tts_mod.synthesize_edge_tts("Hola mundo", audio_out, words_out))
                self.assertIn("0 palabras", str(ctx.exception))
                self.assertFalse(words_out.exists())
        finally:
            if prev is not None:
                sys.modules["edge_tts"] = prev
            else:
                sys.modules.pop("edge_tts", None)

    def test_concat_clips_joins_synthetic_clips_and_passes_qc(self) -> None:
        """5. concat_clips.py une 2 clips sintéticos (incluyendo música opcional) y pasa qc_check.py."""
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            clip1 = tmp_path / "clip1.mp4"
            clip2 = tmp_path / "clip2.mp4"
            music = tmp_path / "music.wav"
            final_mp4 = tmp_path / "assembled.mp4"
            qc_dir = tmp_path / "qc"
            qc_report = tmp_path / "05_qc_report.json"

            # Clip 1: con video y audio (2s)
            subprocess.run(
                [
                    "ffmpeg", "-y",
                    "-f", "lavfi", "-i", "color=c=0x1A56B0:s=360x640:r=15:d=2",
                    "-f", "lavfi", "-i", "sine=frequency=440:sample_rate=48000:duration=2",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p",
                    "-c:a", "aac", "-ar", "48000", "-ac", "2",
                    str(clip1),
                ],
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            # Clip 2: solo video sin pista de audio (2s, común en clips IA)
            subprocess.run(
                [
                    "ffmpeg", "-y",
                    "-f", "lavfi", "-i", "color=c=0xB83B35:s=360x640:r=15:d=2",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p",
                    str(clip2),
                ],
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            # Música sintética de fondo (3s)
            subprocess.run(
                [
                    "ffmpeg", "-y",
                    "-f", "lavfi", "-i", "sine=frequency=220:sample_rate=48000:duration=3",
                    "-ar", "48000", "-ac", "2",
                    str(music),
                ],
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )

            p_concat = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPTS_DIR / "concat_clips.py"),
                    "--clips", str(clip1), str(clip2),
                    "--music", str(music),
                    "--out", str(final_mp4),
                    "--width", "360",
                    "--height", "640",
                    "--fps", "15",
                ],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(p_concat.returncode, 0, msg=f"STDOUT:\n{p_concat.stdout}\nSTDERR:\n{p_concat.stderr}")

            p_qc = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPTS_DIR / "qc_check.py"),
                    "--video", str(final_mp4),
                    "--qc-dir", str(qc_dir),
                    "--report", str(qc_report),
                    "--width", "360",
                    "--height", "640",
                    "--fps", "15",
                ],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(p_qc.returncode, 0, msg=f"STDOUT:\n{p_qc.stdout}\nSTDERR:\n{p_qc.stderr}")
            qc = json.loads(qc_report.read_text(encoding="utf-8"))
            self.assertEqual(qc["verdict"], "LISTO", msg=qc)
            self.assertGreaterEqual(qc["metrics"]["duration_sec"], 3.5)
            self.assertEqual(qc["defects"], [])


if __name__ == "__main__":
    unittest.main()
