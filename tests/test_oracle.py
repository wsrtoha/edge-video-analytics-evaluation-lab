"""The frozen acceptance oracle: its exact bytes, every case through the real command, and proof that a miss fails."""
import hashlib
import json
import unittest

from support import INVALID, ROOT, USAGE, run_cli

ORACLE = ROOT / "tests" / "oracle" / "acceptance-oracle-v1.0.json"
SHA256 = "e3142dd19b84c0a6c38bf48c676bac0c88e5944501f7696fc9c852e35307d112"


def matches(case, answer):
    return answer == (case["exit"], case["stdout"].encode("ascii"), case["stderr"].encode("ascii"))


class Oracle(unittest.TestCase):
    def setUp(self):
        self.cases = json.loads(ORACLE.read_bytes())["cases"]

    def test_the_oracle_is_the_frozen_file(self):
        self.assertEqual(hashlib.sha256(ORACLE.read_bytes()).hexdigest(), SHA256)
        self.assertEqual([c["id"] for c in self.cases], ["C%03d" % n for n in range(1, 139)])

    def test_the_oracle_holds_34_valid_103_invalid_and_one_usage_case(self):
        kinds = [case["stdout"] if case["exit"] else "valid" for case in self.cases]
        self.assertEqual([kinds.count(kind) for kind in ("valid", INVALID.decode(), USAGE.decode())], [34, 103, 1])

    def test_every_case_matches_exit_stdout_and_stderr(self):
        for case in self.cases:
            with self.subTest(case["id"]):
                answer = run_cli(bytes(case["stdin_bytes"]), case["argv"])
                self.assertTrue(matches(case, answer), answer)

    def test_a_wrong_exit_output_or_error_text_is_rejected(self):
        case = self.cases[0]
        code, out, err = good = run_cli(bytes(case["stdin_bytes"]), case["argv"])
        self.assertTrue(matches(case, good))
        for wrong in ((1, out, err), (code, out[:-1], err), (code, out + b"\n", err), (code, out[:-1] + b"\r\n", err),
                      (code, out.replace(b"V01", b"V02"), err), (code, out, b"\n")):
            self.assertFalse(matches(case, wrong), wrong)


if __name__ == "__main__":
    unittest.main()
