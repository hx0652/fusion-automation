"""离线测试只校验工具调用参数，不伪造 Fusion 返回值。"""

import json
import os
import subprocess
import sys
import unittest
from pathlib import Path

from scripts.prepare import prepare, preflight, valid_dims

DIMS = "120 80 10 6.5 10 3".split()
CHANGE = "150 90 12 8 12 4".split()
DOC = ["--document", "example|含空格 的标题"]


class PrepareTests(unittest.TestCase):
    def test_readonly_contract(self):
        for mode in [["inspect"], ["check", *DOC, "--mm", *DIMS]]:
            self.assertTrue(prepare(mode)["object"]["readOnly"])
        for mode in [
            ["plate", "--mm", *DIMS],
            ["change", *DOC, "--before", *DIMS, "--mm", *CHANGE],
        ]:
            self.assertFalse(prepare(mode)["object"]["readOnly"])

    def test_dimension_limits(self):
        for sample in [
            [120, 80, 10, 20, 10, 3],
            [120, 80, 10, 5, 10, 12],
            [26, 80, 10, 6, 10, 3],
            [120, 80, 0, 6, 10, 3],
            [float("nan"), 80, 10, 6, 10, 3],
            [120, 80, 10, float("inf"), 10, 3],
        ]:
            with self.subTest(sample=sample), self.assertRaises(ValueError):
                valid_dims(sample)

    def test_equal_radii_allowed(self):
        dims = valid_dims(list(map(float, CHANGE)))
        self.assertEqual(dims["BoreDia"], 2 * dims["CornerRadius"])

    def test_reject_invalid_source(self):
        for src in [
            "pass",
            "def run(a,b):pass",
            "async def run(c):pass",
            "def run(c):pass\ndef run(d):pass",
            "def run(c):assert True",
        ]:
            with self.subTest(src=src), self.assertRaises(ValueError):
                preflight(src)
        with self.assertRaises(SyntaxError):
            preflight("def run(:")

    def test_safe_literal(self):
        name = "x'\nprint(1)\n#"
        payload = prepare(["check", "--document", name, "--mm", *DIMS])
        self.assertIn(repr(name), payload["object"]["script"].splitlines()[0])

    def test_export_only_requested_format(self):
        target = Path.cwd() / ("test-unwritten-" + str(os.getpid()))
        args = prepare(["export", *DOC, "--stem", str(target), "--formats", "step"])
        self.assertFalse(args["object"]["readOnly"])
        self.assertIn(repr(str(target) + ".step"), args["object"]["script"])
        self.assertNotIn(repr(str(target) + ".f3d"), args["object"]["script"])
        self.assertFalse(target.with_suffix(".step").exists())

    def test_refuse_incomplete_or_relative_path(self):
        with self.assertRaises(ValueError):
            prepare(["export", *DOC, "--stem", "relative", "--formats", "step"])
        with self.assertRaises(ValueError):
            prepare(
                [
                    "roundtrip",
                    *DOC,
                    "--mm",
                    *DIMS,
                    "--stem",
                    str(Path.cwd() / "absent-plate"),
                    "--formats",
                    "step",
                ]
            )
        with self.assertRaises(ValueError):
            prepare(
                [
                    "export",
                    *DOC,
                    "--stem",
                    str(Path.cwd() / "x"),
                    "--formats",
                    "step",
                    "step",
                ]
            )

    def test_cli_request(self):
        raw = subprocess.check_output(
            [sys.executable, "-B", "scripts/prepare.py", "inspect"]
        )
        parsed = json.loads(raw)
        self.assertEqual(parsed["featureType"], "script")
        self.assertEqual(parsed["object"]["language"], "python")
        preflight(parsed["object"]["script"])


if __name__ == "__main__":
    unittest.main()
