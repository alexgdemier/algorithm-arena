"""Unit and integration tests for Algorithm Arena."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from algorithm_arena.cli import main  # noqa: E402
from algorithm_arena.engine import run_fight  # noqa: E402
from algorithm_arena.loader import resolve_suite  # noqa: E402
from algorithm_arena.reporter import render_report  # noqa: E402
from algorithm_arena.suites import SUITES  # noqa: E402


class TestAlgorithmArena(unittest.TestCase):
    def test_builtin_suites_pass_oracle(self) -> None:
        for name, suite in SUITES.items():
            with self.subTest(suite=name):
                report = run_fight(
                    suite,
                    sizes=[suite.default_sizes[0], suite.default_sizes[1]],
                    distributions=[suite.distributions[0]],
                    trials=2,
                    warmup=0,
                )
                self.assertFalse(report.dry_run)
                self.assertIsNotNone(report.analysis.overall_champion)
                for cell in report.cells:
                    self.assertTrue(cell.passed, f"{name}/{cell.contender} failed: {cell.error_message}")
                    self.assertGreaterEqual(cell.median_ms, 0.0)
                    self.assertGreater(cell.function_calls, 0)

    def test_custom_fight_disqualifies_buggy_contender(self) -> None:
        custom_file = ROOT / "skills" / "arena" / "examples" / "custom_fight.py"
        suite = resolve_suite(file_path=str(custom_file))
        report = run_fight(
            suite,
            sizes=[30, 120],
            distributions=["random", "no_solution"],
            trials=2,
            warmup=0,
        )
        summaries = {s.name: s for s in report.analysis.contender_summaries}
        self.assertTrue(summaries["optimistic_liar"].disqualified)
        self.assertFalse(summaries["hash_set"].disqualified)
        self.assertIn("hash_set", report.analysis.pareto_frontier)

    def test_reporters_all_formats(self) -> None:
        report = run_fight(
            SUITES["dedup"],
            sizes=[30, 120],
            distributions=["low_duplicates", "high_duplicates"],
            trials=2,
            warmup=0,
        )
        text_out = render_report(report, fmt="text", verbose=True)
        self.assertIn("TALE OF THE TAPE", text_out)
        self.assertIn("RAW CELL TELEMETRY", text_out)

        json_out = json.loads(render_report(report, fmt="json"))
        self.assertEqual(json_out["suite_name"], "dedup")
        self.assertIn("analysis", json_out)

        md_out = render_report(report, fmt="markdown")
        self.assertIn("# Algorithm Arena Report", md_out)

        html_out = render_report(report, fmt="html")
        self.assertIn("<svg", html_out)
        self.assertIn("Tale of the Tape", html_out)

    def test_cli_commands_and_install_host(self) -> None:
        self.assertEqual(main(["list"]), 0)
        self.assertEqual(main(["fight", "sort", "--dry-run"]), 0)

        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            out_json = tmp_path / "demo.json"
            self.assertEqual(main(["demo", "--format", "json", "--output", str(out_json)]), 0)
            self.assertTrue(out_json.exists())

            init_dir = tmp_path / "scaffold"
            self.assertEqual(main(["init", str(init_dir), "--dry-run"]), 0)
            self.assertFalse((init_dir / "arena_fight.py").exists())
            self.assertEqual(main(["init", str(init_dir)]), 0)
            self.assertTrue((init_dir / "arena_fight.py").exists())
            self.assertTrue((init_dir / "arena.json").exists())

            ws_dir = tmp_path / "workspace"
            self.assertEqual(main(["install-host", "antigravity", "--workspace", str(ws_dir)]), 0)
            self.assertTrue((ws_dir / ".agent" / "skills" / "arena" / "SKILL.md").exists())
            self.assertTrue((ws_dir / ".agent" / "skills" / "arena" / "scripts" / "algorithm_arena" / "cli.py").exists())


if __name__ == "__main__":
    unittest.main()
