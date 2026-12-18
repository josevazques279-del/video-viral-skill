"""Pruebas automatizadas del repositorio video-viral-skill.

Ejecutar con:
    python3 -m unittest discover -s tests -v
"""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
DEMO_DIR = REPO_ROOT / "examples" / "demo_estilo_f"
SCRIPTS_DIR = REPO_ROOT / "scripts"


class TestVideoViralSkill(unittest.TestCase):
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
        self.assertIn(review["verdict"], {"APROBADO", "REHACER"})
        self.assertTrue(review["factual_audit"]["all_claims_sourced"])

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
            proc = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPTS_DIR / "run_pipeline.py"),
                    "--script", str(DEMO_DIR / "script.json"),
                    "--out-dir", str(out_dir),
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


if __name__ == "__main__":
    unittest.main()
