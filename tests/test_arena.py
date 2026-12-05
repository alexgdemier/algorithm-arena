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
                    if name == "knapsack" and cell.contender == "greedy_ratio":
                        continue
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


class TestKnapsackSuite(unittest.TestCase):
    def setUp(self) -> None:
        self.suite = SUITES["knapsack"]

    def test_known_optimal_solution(self) -> None:
        payload = ([(10, 60), (20, 100), (30, 120)], 50)

        self.assertEqual(self.suite.oracle(payload), 220)

        for name in ("dp_01", "memoized", "branch_and_bound"):
            with self.subTest(contender=name):
                self.assertEqual(
                    self.suite.contenders[name](payload),
                    220,
                )

        self.assertEqual(
            self.suite.contenders["greedy_ratio"](payload),
            160,
        )

    def test_edge_cases(self) -> None:
        cases = [
            (([], 10), 0),
            (([(2, 5)], 0), 0),
            (([(10, 100)], 5), 0),
            (([(2, 5)], 2), 5),
            (([(2, 5)], 10), 5),
            (([(2, 5), (3, 8)], 5), 13),
        ]

        for payload, expected in cases:
            self.assertEqual(self.suite.oracle(payload), expected)

            for name, contender in self.suite.contenders.items():
                with self.subTest(contender=name, payload=payload):
                    self.assertEqual(contender(payload), expected)

    def test_exact_algorithms_across_distributions(self) -> None:
        for dist in self.suite.distributions:
            for size in (5, 10, 20):
                for seed in (1, 42, 123):
                    payload = self.suite.generator(size, dist, seed)
                    expected = self.suite.oracle(payload)

                    for name, contender in self.suite.contenders.items():
                        with self.subTest(
                            contender=name,
                            distribution=dist,
                            size=size,
                            seed=seed,
                        ):
                            result = contender(payload)

                            if name == "greedy_ratio":
                                self.assertGreaterEqual(result, 0)
                                self.assertLessEqual(result, expected)
                            else:
                                self.assertEqual(result, expected)

    def test_greedy_is_disqualified_when_suboptimal(self) -> None:
        from dataclasses import replace

        suite = replace(
            self.suite,
            generator=lambda size, dist, seed: (
                [(10, 60), (20, 100), (30, 120)],
                50,
            ),
        )

        report = run_fight(
            suite,
            sizes=[3],
            distributions=["uniform"],
            trials=1,
            warmup=0,
        )

        summaries = {
            summary.name: summary
            for summary in report.analysis.contender_summaries
        }

        self.assertTrue(summaries["greedy_ratio"].disqualified)

        for name in ("dp_01", "memoized", "branch_and_bound"):
            self.assertFalse(summaries[name].disqualified)

    def test_generator_is_deterministic(self) -> None:
        for dist in self.suite.distributions:
            first = self.suite.generator(20, dist, 42)
            second = self.suite.generator(20, dist, 42)
            self.assertEqual(first, second)
            self.assertEqual(len(first[0]), 20)

    def test_unknown_distribution(self) -> None:
        with self.assertRaises(ValueError):
            self.suite.generator(10, "unknown", 42)


class TestRLECompressionSuite(unittest.TestCase):
    def setUp(self) -> None:
        self.suite = SUITES["rle-compress"]

    @staticmethod
    def decode(encoded: bytes) -> bytes:
        return b"".join(
            bytes([encoded[i + 1]]) * encoded[i]
            for i in range(0, len(encoded), 2)
        )

    def test_known_encoding(self) -> None:
        data = b"AAABBCCCC"
        expected = bytes([3, 65, 2, 66, 4, 67])

        self.assertEqual(self.suite.oracle(data), expected)

        for name, contender in self.suite.contenders.items():
            with self.subTest(contender=name):
                self.assertEqual(contender(data), expected)

    def test_long_runs(self) -> None:
        for length in (254, 255, 256, 510, 511, 1024):
            data = b"A" * length
            full_runs, remainder = divmod(length, 255)

            expected = bytes([255, 65]) * full_runs

            if remainder:
                expected += bytes([remainder, 65])

            self.assertEqual(self.suite.oracle(data), expected)

            for name, contender in self.suite.contenders.items():
                with self.subTest(contender=name, length=length):
                    self.assertEqual(contender(data), expected)

    def test_edge_cases_and_round_trip(self) -> None:
        cases = [
            b"",
            b"A",
            b"\x00",
            b"\xff",
            b"ABABAB",
            bytes(range(256)),
            b"\x00" * 1000,
            b"A" * 250 + b"B" * 300 + b"C" * 10,
        ]

        for data in cases:
            expected = self.suite.oracle(data)

            for name, contender in self.suite.contenders.items():
                with self.subTest(contender=name, size=len(data)):
                    encoded = contender(data)

                    self.assertEqual(encoded, expected)
                    self.assertEqual(len(encoded) % 2, 0)
                    self.assertTrue(all(encoded[::2]))
                    self.assertEqual(self.decode(encoded), data)

    def test_generated_distributions(self) -> None:
        for dist in self.suite.distributions:
            for size in (0, 1, 100, 1000):
                data = self.suite.generator(size, dist, 42)

                self.assertEqual(len(data), size)
                self.assertEqual(
                    data,
                    self.suite.generator(size, dist, 42),
                )

                expected = self.suite.oracle(data)

                for name, contender in self.suite.contenders.items():
                    with self.subTest(
                        contender=name,
                        distribution=dist,
                        size=size,
                    ):
                        encoded = contender(data)
                        self.assertEqual(encoded, expected)
                        self.assertEqual(self.decode(encoded), data)

    def test_unknown_distribution(self) -> None:
        with self.assertRaises(ValueError):
            self.suite.generator(10, "unknown", 42)


if __name__ == "__main__":
    unittest.main()
