"""Documents, diagram, examples and version agree with the code, and the workflow keeps its limits."""
import ast
import json
import re
import subprocess
import unittest
import zlib

from support import ROOT, evaluate, load, run_cli

shapes = load("shapes_for_documents", ROOT / "examples" / "shapes.py")


def read(path):
    return (ROOT / path).read_text(encoding="utf-8")


class Documents(unittest.TestCase):
    def test_the_readme_diagram_is_the_component_file(self):
        blocks = re.findall(r"```mermaid\n(.*?)```", read("README.md"), re.S)
        self.assertEqual(blocks, [read("architecture/components.mmd")])

    def test_every_command_in_the_readme_has_its_exact_output(self):
        for name in ("greedy-trap", "duplicate-alarm", "two-clips"):
            code, out, err = run_cli((ROOT / "examples" / (name + ".json")).read_bytes())
            self.assertEqual((code, err), (0, b""))
            start = "```\npython3 -B evaluate.py < examples/%s.json\n```\n" % name
            self.assertEqual(read("README.md").count(start), 1)
            section = read("README.md").split(start)[1]
            self.assertIn("\n```\n%s```" % out.decode("ascii"), section[:900])
        self.assertIn("```json\n%s```" % read("examples/greedy-trap.json"), read("README.md"))
        self.assertEqual({p.name for p in (ROOT / "examples").iterdir() if p.is_file()}, {
            "greedy-trap.json", "duplicate-alarm.json", "two-clips.json", "shapes.py", "measure.py"})

    def test_the_operating_point_table_matches_the_generated_clips(self):
        for threshold in (50, 70):
            self.assertIn("python3 -B examples/shapes.py %d | python3 -B evaluate.py\n" % threshold, read("README.md"))
            document = shapes.packet(threshold)
            total = evaluate.analyze(document)["total"]
            self.assertIn("| %d | %d | %d | %d | %d of %d | %d of %d |\n" % (
                threshold, total["tp"], total["fp"], total["fn"], *total["precision"], *total["recall"]),
                read("README.md"))
        drawn = {"V01": "nothing", "V02": "a white square, then a dim, slow one",
                 "V03": "a bright square, then a bar of light in the region",
                 "V04": "faint noise and a square that passes above the region"}
        for clip in document["clips"]:
            events = ", ".join(map(str, clip["truth"])) or "none"
            alarms = ", ".join("%d with %d" % tuple(pair) for pair in clip["predictions"]) or "none"
            row = "| %s | %s | %s | %s |\n" % (clip["id"], drawn[clip["id"]], events, alarms)
            self.assertIn(row, read("README.md"))

    def test_the_pixel_budget_table_is_arithmetic(self):
        self.assertIn("32 x 24 = %d bytes. The budget of %d bytes is invented" % (
            shapes.raw_bytes(1), shapes.BUDGET_BYTES), read("README.md"))
        for frames in (2, 64):
            size = shapes.raw_bytes(frames)
            self.assertIn("| %d frames | %d bytes | %s |\n" % (
                frames, size, "yes" if size <= shapes.BUDGET_BYTES else "no"), read("README.md"))

    def test_the_readme_tables_are_exact(self):
        for line in (
                "| `tp` | matched pairs |", "| `fp` | kept alarms left without a partner |",
                "| `fn` | events left without a partner |", "| `precision` | `[tp, tp + fp]` |",
                "| `recall` | `[tp, tp + fn]` |", "| `version` | 1 |", "| `threshold` | 0 to 100 |",
                "| `clips` | 1 to %d objects with different ids |" % evaluate.MAX_CLIPS,
                "| clip `id` | `V01` to `V99` |",
                "| clip `truth` | 0 to %d different frame numbers |" % evaluate.MAX_ITEMS,
                "| clip `predictions` | 0 to %d pairs of frame number and score, repeats allowed |" % (
                    evaluate.MAX_ITEMS),
                "| frame number | 0 to %d |" % (evaluate.FRAMES - 1), "| score | 0 to 100 |",
                "| 0 | the report, whatever the counts |",
                '| 2 | `{"error":"INVALID"}`, or `{"error":"USAGE"}` if any argument was given |',
                '| 3 | `{"error":"IO_ERROR"}` if standard input failed. '
                "If standard output failed, do not rely on any output |",
                "| 130 | interrupted by Ctrl-C. Do not rely on any output |"):
            self.assertIn("\n" + line + "\n", read("README.md"))

    def test_sentences_with_numbers_and_rules_are_exact(self):
        # The numbers were checked by hand or by another test. This keeps an edit from changing them unnoticed.
        for path, sentences in {
                "README.md": (
                    "from 50 to 70 removes the only false alarm in this repository's four generated clips",
                    "loses one of their three events", "the misleading light scores 62 and the dim object only 54",
                    "in the same clip when their frames differ by at most one", "score is at least the threshold",
                    "in percent, rounded down. Each run of frames that score 10 or more gives one alarm",
                    "3 times as a warm-up and 21 times with a timer", "four clips of 64 frames, 32 by 24 pixels each",
                    "The input has two events, at frames 2 and 4, and two alarms, at frames 3 and 1 with scores 90 "
                    "and 80:",
                    "Output, exit code 0:", "Each alarm and each event is used once at most",
                    "- If the earliest remaining alarm is more than one frame before the earliest event, it is a false "
                    "alarm.",
                    "- If the earliest remaining event is more than one frame before that alarm, it is a miss.",
                    "- Otherwise the two are paired.", "for each of 7776 small cases", "Squares of 8 by 8 pixels",
                    "| Buffer | Raw pixels | Within 8192 bytes |", "`5.0` and `1e1` are refused",
                    "`detect-secrets` 1.5.0", "five frames with at most two alarms per frame", "all 7776 arrangements",
                    "compares 3000 random clips", "nesting deeper than six levels",
                    "never adds a match or a false alarm on the same predictions", "Python 3.11 to 3.13"),
                "docs/assumptions.md": (
                    "at frame 46 with a score of 6. The rule notices it one frame later, at 13.",),
                "docs/known-limitations.md": (
                    "Up to 16384 bytes, the program waits", "Byte 16385 is refused at once.",
                    "Exit 3 or 130 is the only"),
                "docs/demo-guide.md": (
                    "exits 0 when every scenario passes and 1 when any fails", "wins and the others exit 2",
                    "the inputs of the first fourteen scenarios"),
                "SECURITY.md": ("one new directory with two files",),
                "docs/requirements-to-tests.md": (
                    "Windows skips four,", "on Ubuntu with Python 3.11 and 3.13 and on Windows with Python 3.12")}.items():
            for sentence in sentences:
                self.assertIn(sentence, read(path))

    def test_the_readme_counts_match_the_files(self):
        scenarios = json.loads(read("demo/scenarios.json"))
        self.assertEqual((len(scenarios), sum("input" in s for s in scenarios)), (16, 14))
        self.assertIn("\nSixteen scenarios run", read("README.md"))
        self.assertIn("Fourteen have literal inputs, and two are the generated clips", read("README.md"))
        cases = json.loads(read("tests/oracle/acceptance-oracle-v1.0.json"))["cases"]
        self.assertIn("runs %d frozen acceptance cases" % len(cases), read("README.md"))

    def test_the_examples_are_the_scenarios_of_the_same_name(self):
        inputs = {s["id"]: s.get("input") for s in json.loads(read("demo/scenarios.json"))}
        for path in (ROOT / "examples").glob("*.json"):
            self.assertEqual(json.loads(path.read_text(encoding="utf-8")), inputs[path.stem])

    def test_the_version_is_the_same_everywhere(self):
        self.assertEqual(evaluate.VERSION, "0.1.0")
        self.assertIn("Version 0.1.0.", read("README.md"))
        self.assertIn("version 0.1.0", read("docs/known-limitations.md"))

    def test_the_documented_limits_match_the_code(self):
        table = dict(re.findall(r"^\| ([^|]+) \| (\d+) \|$", read("docs/assumptions.md"), re.M))
        self.assertEqual(table, {
            "Largest distance between an alarm and its event, in frames": str(evaluate.TOLERANCE),
            "Frames per clip": str(evaluate.FRAMES), "Clips per packet": str(evaluate.MAX_CLIPS),
            "Events per clip": str(evaluate.MAX_ITEMS), "Predictions per clip": str(evaluate.MAX_ITEMS)})
        self.assertIn("at most %d bytes" % evaluate.MAX_BYTES, read("README.md"))
        self.assertIn("at most %d bytes" % (evaluate.MAX_BYTES + 1), read("SECURITY.md"))

    def test_the_demo_guide_lists_every_scenario_with_its_exit(self):
        listed = re.findall(r"^\| ([a-z0-9-]+) \| [^|]+ \| (\d) \|$", read("docs/demo-guide.md"), re.M)
        scenarios = json.loads(read("demo/scenarios.json"))
        self.assertEqual(listed, [(s["id"], str(s["expect_exit"])) for s in scenarios])

    def test_relative_links_and_the_requirements_map_resolve(self):
        for path in [ROOT / "README.md", ROOT / "SECURITY.md", *(ROOT / "docs").glob("*.md")]:
            for link in re.findall(r"\]\(([^)#]+)\)", path.read_text(encoding="utf-8")):
                self.assertTrue((path.parent / link).is_file(), (path.name, link))
        defined = set()
        for path in (ROOT / "tests").glob("test_*.py"):
            tree = ast.parse(path.read_text(encoding="utf-8"))
            defined |= {n.name for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name.startswith("test_")}
        text = read("docs/requirements-to-tests.md")
        self.assertEqual(set(re.findall(r"`(test_\w+)`", text)), defined)
        self.assertIn("%d test methods" % len(defined), text)

    def test_the_license_and_scanners_have_their_original_bytes(self):
        # A checksum that catches an accidental edit. It is no protection against a deliberate one.
        for path, expected in (("LICENSE", (11358, 2263004340)),
                               ("tests/credential_gate.py", (10734, 3849661914)),
                               ("tests/privacy_scan.py", (30111, 2507239988))):
            data = (ROOT / path).read_bytes()
            self.assertEqual((len(data), zlib.crc32(data)), expected, path)

    def test_the_scanner_scripts_are_tracked_as_executable(self):
        listed = subprocess.run(["git", "ls-files", "-s", "LICENSE", "tests/credential_gate.py",
                                 "tests/privacy_scan.py"],
                                cwd=ROOT, capture_output=True, text=True, timeout=60)
        if listed.returncode or not listed.stdout:
            self.skipTest("this copy is not a Git checkout")
        self.assertEqual([line.split()[0] for line in listed.stdout.splitlines()], ["100644", "100755", "100755"])

    def test_the_workflow_is_read_only_and_pinned(self):
        text = read(".github/workflows/ci.yml")
        self.assertIn("permissions:\n  contents: read\n", text)
        self.assertNotIn("write", re.sub(r"#.*", "", text))
        for escape in ("continue-on-error", "|| true", "|| :", "set +e"):
            self.assertNotIn(escape, text)
        # A checksum of the reviewed file. Any change to the workflow has to be made here as well.
        self.assertEqual(zlib.crc32(text.encode("utf-8")), 903256612)
        uses = re.findall(r"uses: (\S+)", text)
        self.assertEqual(len(uses), 7)
        for action in uses:
            self.assertRegex(action, r"^actions/[a-z-]+@[0-9a-f]{40}$")
        self.assertEqual(text.count("persist-credentials: false"), text.count("actions/checkout@"))
        for line in ("python -B -W always::ResourceWarning -m unittest discover -s tests -v 2>&1 | tee unit.log",
                     'test "${PIPESTATUS[0]}" -eq 0', 'if grep -q "ResourceWarning" unit.log; then', "exit 1; fi",
                     "          name: demo-results\n", "for run in demo-results demo-repeat; do",
                     'diff -u demo/results/results.json "${{ runner.temp }}/${run}/results.json"',
                     'diff -u demo/results/summary.md "${{ runner.temp }}/${run}/summary.md"',
                     "sha256sum results.json summary.md provenance.txt > SHA256SUMS.txt",
                     "python3 tests/credential_gate.py --self-test", "python3 tests/credential_gate.py --unfiltered",
                     'for mode in "" "--unfiltered"; do', "run: python tests/privacy_scan.py --self-test",
                     "on:\n  push:\n  pull_request:\n", 'os: ubuntu-24.04\n            python-version: "3.11"',
                     'os: ubuntu-24.04\n            python-version: "3.13"',
                     'os: windows-2025\n            python-version: "3.12"', "detect-secrets==1.5.0",
                     "printf 'contact: someone%sexample.org\\n' '@' >> README.md", "if: runner.os == 'Linux'",
                     'echo "commit: ${GITHUB_SHA}"', 'echo "run: ${GITHUB_RUN_ID} attempt ${GITHUB_RUN_ATTEMPT}"',
                     'echo "python: $(python3 --version)"', 'echo "runner image: ${ImageOS:-unknown}',
                     "path: ${{ runner.temp }}/demo-results"):
            self.assertIn(line, text)


if __name__ == "__main__":
    unittest.main()
