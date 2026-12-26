"""Offline tests for the public inputs, answer key, scorer and CLI."""

from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import score

HERE = Path(__file__).resolve().parent
TASK = json.loads((HERE / "challenge.json").read_text(encoding="utf-8"))
KEY = json.loads((HERE / "answers.json").read_text(encoding="utf-8"))


def run_cli(*args, data=b"", cwd=HERE):
    return subprocess.run([sys.executable, str(HERE / "score.py"), *args], input=data,
                          cwd=cwd, capture_output=True, timeout=10)


class ChallengeTests(unittest.TestCase):
    def test_key_follows_source(self):
        def ordered(rows):
            return sorted(rows, key=lambda row: row["sku"])

        expected = {case["id"]: "match" if case["status"] == "draft"
                    and ordered(case["rows"]) == ordered(TASK["source"]) else "hold"
                    for case in TASK["cases"]}
        self.assertEqual(len(expected), 6)
        self.assertEqual(sum(v == "match" for v in expected.values()), 1)
        self.assertEqual(expected, score.decisions(KEY, expected))

    def test_input_order_does_not_affect_score(self):
        attempt = {"results": list(reversed(KEY["results"]))}
        report = score.score(TASK, KEY, attempt)
        self.assertEqual(report["correct"], 6)
        self.assertEqual([x["id"] for x in report["cases"]], list(range(1, 7)))

    def test_constant_predictions(self):
        for label, good, missed, alarms in [("hold", 5, 0, 1), ("match", 1, 5, 0)]:
            with self.subTest(label=label):
                attempt = {"results": [{"id": i, "decision": label} for i in range(1, 7)]}
                result = score.score(TASK, KEY, attempt)
                self.assertEqual((result["correct"], result["missed_errors"],
                                  result["false_alarms"]), (good, missed, alarms))

    def test_invalid_submissions(self):
        rows = KEY["results"]
        for bad in [None, [], {}, {"results": {}}, {"results": [None]},
                    {"results": rows[1:]}, {"results": rows + rows[:1]}]:
            with self.subTest(bad=type(bad)), self.assertRaises(ValueError):
                score.score(TASK, KEY, bad)
        for field, value in [("id", True), ("id", 1.0), ("id", "1"), ("id", 7),
                             ("decision", "approve"), ("decision", None)]:
            attempt = deepcopy(KEY)
            attempt["results"][0][field] = value
            with self.subTest(field=field, value=value), self.assertRaises(ValueError):
                score.score(TASK, KEY, attempt)

    def test_reject_ambiguous_json(self):
        for text in ['{"id":1,"id":2}', '{"field":NaN}', '{"results":']:
            with self.subTest(text=text), self.assertRaises(ValueError):
                score.parse(text)

    def test_reject_mismatched_version(self):
        with self.assertRaises(ValueError):
            score.score(TASK, dict(KEY, version=999), KEY)

    def test_prompt_contains_only_the_input(self):
        result = run_cli("--prompt")
        self.assertEqual(result.returncode, 0)
        text = result.stdout.decode()
        self.assertEqual(json.loads(text[text.index("{"):]), TASK)
        self.assertNotIn("price_swap", text)

    def test_example_and_exit_codes(self):
        sample = subprocess.check_output([sys.executable, str(HERE / "example_agent.py")])
        result = run_cli("-", "--json", data=sample)
        self.assertEqual(result.returncode, 0)
        report = json.loads(result.stdout)
        self.assertEqual(report["correct"], 4)
        self.assertEqual([r["id"] for r in report["cases"] if r["outcome"] == "missed_error"],
                         [1, 5])
        self.assertEqual(run_cli("--require-perfect", "-", data=sample).returncode, 1)
        malformed = run_cli("-", data=b'{"results":[]}')
        self.assertEqual(malformed.returncode, 2)
        self.assertIn(b"Missing case IDs", malformed.stderr)
        self.assertFalse(malformed.stdout)

    def test_external_utf8_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "my run.json").write_text(json.dumps(KEY), encoding="utf-8-sig")
            result = run_cli("--require-perfect", "my run.json", cwd=tmp)
            self.assertEqual(result.returncode, 0)
            self.assertIn(b"6/6 correct", result.stdout)

    def test_explanation_stays_local(self):
        data = deepcopy(KEY)
        data["results"][0]["explanation"] = "DO_NOT_ECHO"
        result = run_cli("--json", "-", data=json.dumps(data).encode())
        self.assertEqual(result.returncode, 0)
        self.assertNotIn(b"DO_NOT_ECHO", result.stdout)


if __name__ == "__main__":
    unittest.main()
