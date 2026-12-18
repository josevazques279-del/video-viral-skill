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
            self.assertIn("audio_analysis", qc)
            self.assertTrue(qc["audio_analysis"]["lufs_ok"])
            self.assertTrue(qc["audio_analysis"]["true_peak_ok"])
            self.assertTrue(qc["audio_analysis"]["silence_ok"])
            self.assertEqual(qc["defects"], [])

    # --- 5 nuevos tests de la mejora puntual v3.1 ---

    def test_align_scenes_uses_real_word_timestamps_with_unequal_pauses(self) -> None:
        """Alineación por timestamps reales de words.json con pausas desiguales + fallback proporcional."""
        render_mod = _load_script_module("render_estilo_f", "render_estilo_f.py")
        scenes = [
            {"id": 1, "narration": "Hola mundo"},
            {"id": 2, "narration": "Pausa larga aquí"},
            {"id": 3, "narration": "Cierre final"},
        ]
        # Escena 1 corta (0.1–0.9s), gran pausa hasta 4.0s, escena 2 (4.0–5.2s), escena 3 (8.0–9.0s)
        words = [
            {"word": "Hola", "start": 0.1, "end": 0.4},
            {"word": "mundo", "start": 0.5, "end": 0.9},
            {"word": "Pausa", "start": 4.0, "end": 4.4},
            {"word": "larga", "start": 4.5, "end": 4.8},
            {"word": "aquí", "start": 4.9, "end": 5.2},
            {"word": "Cierre", "start": 8.0, "end": 8.4},
            {"word": "final", "start": 8.5, "end": 9.0},
        ]
        aligned = render_mod.align_scenes(scenes, total_duration=10.0, words=words)
        self.assertEqual(aligned[0]["start_sec"], 0.0)
        self.assertEqual(aligned[1]["start_sec"], 4.0)
        self.assertEqual(aligned[2]["start_sec"], 8.0)
        self.assertEqual(aligned[2]["end_sec"], 10.0)

        # Fallback proporcional cuando words está vacío
        fallback = render_mod.align_scenes(scenes, total_duration=7.0, words=[])
        self.assertAlmostEqual(fallback[0]["end_sec"], 2.0, places=2)
        self.assertAlmostEqual(fallback[1]["end_sec"], 5.0, places=2)
        self.assertAlmostEqual(fallback[2]["end_sec"], 7.0, places=2)

    def test_render_estilo_f_empty_scenes_raises_value_error(self) -> None:
        """render_video lanza ValueError claro cuando `scenes` está vacío."""
        render_mod = _load_script_module("render_estilo_f", "render_estilo_f.py")
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            script_path = tmp_path / "empty.json"
            script_path.write_text(json.dumps({"style": "F", "scenes": []}), encoding="utf-8")
            words_path = tmp_path / "words.json"
            words_path.write_text("[]", encoding="utf-8")
            audio_path = tmp_path / "dummy.wav"
            audio_path.write_bytes(b"RIFF")

            with self.assertRaises(ValueError) as ctx:
                render_mod.render_video(script_path, words_path, audio_path, tmp_path / "out.mp4")
            self.assertIn("scenes", str(ctx.exception))

    def test_qc_check_detects_long_silence_and_bad_lufs(self) -> None:
        """qc_check.py detecta silencios largos anormales y sonoridad fuera de rango en audio_analysis."""
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            silent_mp4 = tmp_path / "silent.mp4"
            qc_dir = tmp_path / "qc"
            qc_report = tmp_path / "05_qc_report.json"

            # Video brillante de 4.5s pero con pista de audio completamente silenciosa
            subprocess.run(
                [
                    "ffmpeg", "-y",
                    "-f", "lavfi", "-i", "color=c=0x1A56B0:s=360x640:r=15:d=4.5",
                    "-f", "lavfi", "-i", "anullsrc=channel_layout=stereo:sample_rate=48000",
                    "-t", "4.5",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p",
                    "-c:a", "aac", "-ar", "48000", "-ac", "2",
                    str(silent_mp4),
                ],
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )

            p_qc = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPTS_DIR / "qc_check.py"),
                    "--video", str(silent_mp4),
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
            self.assertNotEqual(p_qc.returncode, 0)
            report = json.loads(qc_report.read_text(encoding="utf-8"))
            self.assertEqual(report["verdict"], "CORREGIR")
            self.assertIn("audio_analysis", report)
            self.assertFalse(report["audio_analysis"]["silence_ok"])
            self.assertFalse(report["audio_analysis"]["lufs_ok"])
            self.assertGreaterEqual(len(report["audio_analysis"]["long_silences"]), 1)

    def test_tts_mock_extension_handling_real_mp3_and_wav_fallback(self) -> None:
        """synthesize_mock codifica MP3 real para .mp3 y cae a .wav con aviso para extensiones raras."""
        tts_mod = _load_script_module("tts_palabras", "tts_palabras.py")
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            mp3_path = tmp_path / "voz.mp3"
            words_path = tmp_path / "words.json"

            out = tts_mod.synthesize_mock("Hola prueba mp3 real.", mp3_path, words_path)
            self.assertEqual(out, mp3_path)
            self.assertTrue(mp3_path.exists())

            # Verificar con ffprobe que realmente es códec mp3 (no bytes WAV disfrazados)
            probe = json.loads(
                subprocess.check_output(
                    [
                        "ffprobe", "-v", "error",
                        "-select_streams", "a:0",
                        "-show_entries", "stream=codec_name",
                        "-of", "json",
                        str(mp3_path),
                    ],
                    text=True,
                )
            )
            self.assertEqual(probe["streams"][0]["codec_name"], "mp3")

            # Extensión no soportada -> fuerza .wav
            weird_path = tmp_path / "voz.ogg"
            out_wav = tts_mod.synthesize_mock("Fallback wav.", weird_path, tmp_path / "words2.json")
            self.assertEqual(out_wav.suffix, ".wav")
            self.assertTrue(out_wav.exists())

    def test_concat_clips_plan_validation_and_history_parity(self) -> None:
        """concat_clips.py valida --plan, bloquea duplicados en --history y registra VV-001 tras QC LISTO."""
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            clip1 = tmp_path / "clip1.mp4"
            clip2 = tmp_path / "clip2.mp4"
            history_file = tmp_path / "history.json"

            for clip, col, freq in [(clip1, "0x1A56B0", 440), (clip2, "0x2F5E2E", 330)]:
                subprocess.run(
                    [
                        "ffmpeg", "-y",
                        "-f", "lavfi", "-i", f"color=c={col}:s=360x640:r=15:d=2",
                        "-f", "lavfi", "-i", f"sine=frequency={freq}:sample_rate=48000:duration=2",
                        "-c:v", "libx264", "-pix_fmt", "yuv420p",
                        "-c:a", "aac", "-ar", "48000", "-ac", "2",
                        str(clip),
                    ],
                    check=True,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                )

            # Plan inválido (clip faltante) debe fallar
            bad_plan = tmp_path / "bad_plan.json"
            bad_plan.write_text(
                json.dumps({"mode": "CLIPS_IA", "title": "Historia Demo", "clips": [{"order": 1, "file": "no_existe.mp4"}]}),
                encoding="utf-8",
            )
            p_bad = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPTS_DIR / "concat_clips.py"),
                    "--plan", str(bad_plan),
                    "--out", str(tmp_path / "bad.mp4"),
                ],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertNotEqual(p_bad.returncode, 0)

            # Plan válido + history -> registra VV-001 tras QC LISTO
            good_plan = tmp_path / "04_clips_plan.json"
            good_plan.write_text(
                json.dumps(
                    {
                        "mode": "CLIPS_IA",
                        "title": "Historia IA Demo",
                        "clips": [
                            {"order": 1, "file": "clip1.mp4"},
                            {"order": 2, "file": "clip2.mp4"},
                        ],
                    }
                ),
                encoding="utf-8",
            )
            out1 = tmp_path / "run1" / "final.mp4"
            p_ok = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPTS_DIR / "concat_clips.py"),
                    "--plan", str(good_plan),
                    "--history", str(history_file),
                    "--out", str(out1),
                    "--width", "360",
                    "--height", "640",
                    "--fps", "15",
                ],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(p_ok.returncode, 0, msg=f"STDOUT:\n{p_ok.stdout}\nSTDERR:\n{p_ok.stderr}")
            hist = json.loads(history_file.read_text(encoding="utf-8"))
            self.assertEqual(len(hist["entries"]), 1)
            self.assertEqual(hist["entries"][0]["id"], "VV-001")

            # Segunda corrida sin --allow-duplicate -> bloqueada
            p_dup = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPTS_DIR / "concat_clips.py"),
                    "--plan", str(good_plan),
                    "--history", str(history_file),
                    "--out", str(tmp_path / "run2" / "final.mp4"),
                    "--width", "360",
                    "--height", "640",
                    "--fps", "15",
                ],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertNotEqual(p_dup.returncode, 0)
            self.assertIn("--allow-duplicate", p_dup.stderr)

    def test_gravitas_regressions_rate_validation_captions_and_silent_qc(self) -> None:
        """Regresiones GRAVITAS: --rate negativo, --ducking, URL/duración inválida, audio silencioso -inf y captions sin solapamiento."""
        import qc_check
        import render_estilo_f
        import run_pipeline

        # 1. Validación estricta: rechaza duración <= 0, NaN y URL sin host
        for bad_dur in (0, -10, float("nan"), float("inf")):
            errs = run_pipeline.validate_script_data({
                "scenes": [{"narration": "Hola"}],
                "verified_facts": [{"source_url": "https://", "source_label": "X"}],
                "dramatization_notes": [],
                "target_duration_sec": bad_dur,
            })
            self.assertTrue(any("source_url" in e for e in errs))
            self.assertTrue(any("target_duration_sec" in e for e in errs))

        # 2. normalize_word ignora tildes (fútbol == futbol)
        self.assertEqual(render_estilo_f.normalize_word("¡Fútbol!"), "futbol")
        self.assertEqual(render_estilo_f.normalize_word("fútbol"), render_estilo_f.normalize_word("futbol"))

        # 3. build_caption_cards no solapa tarjetas consecutivas
        cards = render_estilo_f.build_caption_cards([
            {"word": "a", "start": 0.0, "end": 0.5},
            {"word": "b", "start": 0.5, "end": 1.0},
            {"word": "c", "start": 1.0, "end": 1.5},
            {"word": "d", "start": 1.5, "end": 2.0},
            {"word": "NEXT", "start": 2.05, "end": 2.4},
        ], max_words=4)
        self.assertLessEqual(cards[0]["display_end"], cards[1]["display_start"])
        active = next((c for c in cards if c["display_start"] <= 2.15 < c["display_end"]), None)
        self.assertIsNotNone(active)
        self.assertEqual([w["word"] for w in active["words"]], ["NEXT"])

        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            # 4. tts_palabras.py acepta --rate negativo (-5%) sin fallar argparse
            txt = tmp_path / "t.txt"
            txt.write_text("Hola mundo prueba", encoding="utf-8")
            p_rate = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPTS_DIR / "tts_palabras.py"),
                    str(txt),
                    str(tmp_path / "v.wav"),
                    str(tmp_path / "w.json"),
                    "es-MX-JorgeNeural",
                    "--rate", "-5%",
                    "--mock",
                ],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(p_rate.returncode, 0, msg=p_rate.stderr)

            # 5. qc_check.py en video silencioso no marca true_peak_ok=True ni emite -Infinity
            sil_mp4 = tmp_path / "sil.mp4"
            subprocess.run(
                [
                    "ffmpeg", "-y", "-loglevel", "error",
                    "-f", "lavfi", "-i", "color=c=blue:s=360x640:r=15:d=2",
                    "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo",
                    "-t", "2", "-c:v", "libx264", "-pix_fmt", "yuv420p",
                    "-c:a", "aac", "-ar", "48000", str(sil_mp4),
                ],
                check=True,
            )
            rep_path = tmp_path / "qc_sil.json"
            rep = qc_check.run_qc(
                sil_mp4,
                tmp_path / "qc_sil",
                rep_path,
                expected_width=360,
                expected_height=640,
                expected_fps=15,
            )
            self.assertEqual(rep["verdict"], "CORREGIR")
            self.assertFalse(rep["audio_analysis"]["true_peak_ok"])
            self.assertIsNone(rep["audio_analysis"]["integrated_lufs"])
            self.assertIsNone(rep["audio_analysis"]["true_peak_dbtp"])
            # JSON estricto sin Infinity
            self.assertNotIn("Infinity", rep_path.read_text(encoding="utf-8"))

            # 6. concat_clips.py acepta flag documentado --ducking
            p_duck = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPTS_DIR / "concat_clips.py"),
                    "--clips", str(sil_mp4),
                    "--out", str(tmp_path / "out_duck.mp4"),
                    "--ducking",
                    "--width", "360",
                    "--height", "640",
                    "--fps", "15",
                ],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(p_duck.returncode, 0, msg=p_duck.stderr)

    def test_prep_puppets_chroma_key_and_mouth_erase(self) -> None:
        """prep_puppets.py quita fondo verde #00FF00, recorta y borra boca para lip-sync."""
        from PIL import Image

        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            raw_img = tmp_path / "raw_char.png"
            out_img = tmp_path / "char_nomouth.png"

            im = Image.new("RGB", (200, 200), (0, 255, 0))
            for y in range(40, 160):
                for x in range(60, 140):
                    im.putpixel((x, y), (220, 175, 145))
            # Boca oscura en el centro-arriba del sprite
            for y in range(80, 90):
                for x in range(90, 110):
                    im.putpixel((x, y), (40, 10, 10))
            im.save(raw_img)

            proc = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPTS_DIR / "prep_puppets.py"),
                    "--input", str(raw_img),
                    "--output", str(out_img),
                    "--pad", "4",
                    "--erase-mouth", "0.50,0.38,0.18,0.08",
                ],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc.returncode, 0, msg=proc.stderr)
            self.assertTrue(out_img.exists())
            res = Image.open(out_img).convert("RGBA")
            self.assertLess(res.width, 200)
            self.assertEqual(res.getpixel((0, 0))[3], 0)
            # Centro del personaje sigue opaco
            self.assertGreater(res.getpixel((res.width // 2, res.height // 2))[3], 200)

    def test_estilo_a_duo_end_to_end_render_and_qc(self) -> None:
        """render_estilo_a_duo.py genera video Dúo con sprites IA, lip-sync, QC LISTO y registro en history.json."""
        duo_dialogue = REPO_ROOT / "examples" / "demo_estilo_a_duo" / "dialogue.json"
        self.assertTrue(duo_dialogue.exists())

        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            out_dir = tmp_path / "duo_run"
            history_file = tmp_path / "history.json"
            proc = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPTS_DIR / "render_estilo_a_duo.py"),
                    "--dialogue", str(duo_dialogue),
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
            self.assertTrue((out_dir / "preview_frame.png").exists())
            self.assertTrue((out_dir / "duo_timeline.json").exists())
            self.assertTrue((out_dir / "duo_motion.json").exists())
            self.assertTrue((out_dir / "qc" / "contact_sheet.png").exists())

            qc = json.loads((out_dir / "05_qc_report.json").read_text(encoding="utf-8"))
            self.assertEqual(qc["verdict"], "LISTO", msg=qc)
            self.assertEqual(qc["defects"], [])

            hist = json.loads(history_file.read_text(encoding="utf-8"))
            self.assertEqual(len(hist["entries"]), 1)
            self.assertEqual(hist["entries"][0]["id"], "VV-001")
            self.assertEqual(hist["entries"][0]["style"], "A")

            # Verificar saneamiento de emojis en HUD y constantes de composición calibradas
            duo_mod = _load_script_module("render_estilo_a_duo", "render_estilo_a_duo.py")
            cleaned = duo_mod.sanitize_hud_text("🚨 ALERTA ⚡ OK ✅")
            self.assertNotIn("🚨", cleaned)
            self.assertNotIn("⚡", cleaned)
            self.assertNotIn("✅", cleaned)
            self.assertIn("[ALERTA]", cleaned)
            self.assertIn("[OK]", cleaned)
            self.assertEqual(duo_mod.HUMAN_TARGET_H_FRAC, 0.36)
            self.assertEqual(duo_mod.HUMAN_CENTER_X_FRAC, 0.77)
            self.assertEqual(duo_mod.HUMAN_BOTTOM_Y_FRAC, 0.81)
            self.assertEqual(duo_mod.AI_TARGET_H_FRAC, 0.145)
            self.assertEqual(duo_mod.AI_CENTER_X_FRAC, 0.285)
            self.assertEqual(duo_mod.AI_BOTTOM_Y_FRAC, 0.678)


if __name__ == "__main__":
    unittest.main()
