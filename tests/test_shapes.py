"""The generated clips: pixels, planned events, scores, both operating points, pixel budget and the measurement."""
import ast
import json
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

from support import ROOT, encode, evaluate, load, run_cli

SCRIPT = ROOT / "examples" / "shapes.py"
MEASURE = ROOT / "examples" / "measure.py"
shapes = load("shapes", SCRIPT)
with mock.patch.dict(sys.modules, {"shapes": shapes}):
    measure = load("measure_under_test", MEASURE)


def frames(clip):
    return [shapes.draw(clip, number) for number in range(64)]


def at(pixels, x, y):
    return pixels[y * 32 + x]


def run(script, *args):
    with tempfile.TemporaryDirectory() as empty:
        proc = subprocess.run([sys.executable, "-B", str(script), *args], capture_output=True, cwd=empty, timeout=60)
    return proc.returncode, proc.stdout, proc.stderr


class Pixels(unittest.TestCase):
    def test_every_frame_is_32_by_24_bytes_and_the_same_on_every_call(self):
        for clip in shapes.SQUARES:
            first = frames(clip)
            self.assertEqual({(type(f), len(f)) for f in first}, {(bytes, 768)})
            self.assertEqual(first, frames(clip))

    def test_the_empty_clip_is_black(self):
        self.assertEqual(set(b"".join(frames("V01"))), {0})

    def test_each_clip_uses_only_its_planned_brightness_values(self):
        self.assertEqual({clip: set(b"".join(frames(clip))) for clip in shapes.SQUARES},
                         {"V01": {0}, "V02": {0, 140, 255}, "V03": {0, 230, 255}, "V04": {0, 20, 255}})

    def test_a_square_is_eight_by_eight_and_moves_as_planned(self):
        # The strong square of V02 starts at frame 1 and moves two columns per frame, so at frame 9 it fills 8 to 15.
        self.assertEqual({(x, y) for x in range(32) for y in range(24) if at(shapes.draw("V02", 9), x, y)},
                         {(x, y) for x in range(8, 16) for y in range(8, 16)})
        self.assertEqual(set(shapes.draw("V02", 1)), {0})
        self.assertEqual({(x, y) for x in range(32) for y in range(24) if at(shapes.draw("V02", 2), x, y)},
                         {(x, y) for x in range(2) for y in range(8, 16)})
        # The square of V04 starts at frame 5, stays in the top eight rows and fills columns 0 to 7 at frame 9.
        self.assertEqual({(x, y) for x in range(32) for y in range(24) if at(shapes.draw("V04", 9), x, y) == 255},
                         {(x, y) for x in range(8) for y in range(8)})
        # A square that has left does not come back on the other side or on the next row.
        self.assertEqual(set(shapes.draw("V02", 21)), {0})

    def test_the_bar_and_the_noise_are_where_the_text_says(self):
        for number in range(64):
            for row in (0, 23):
                lit = {x for x in range(32) if at(shapes.draw("V03", number), x, row) == 255}
                self.assertEqual(lit, set(range(21, 26)) if 40 <= number <= 43 else set(), (number, row))
        noise = shapes.draw("V04", 0)
        self.assertTrue(all(at(noise, x, y) == 20 * ((x + y) % 2) for x in range(32) for y in range(24)))


class Truth(unittest.TestCase):
    def test_planned_events_are_literal_frames(self):
        self.assertEqual({clip: shapes.planned_events(clip) for clip in shapes.SQUARES},
                         {"V01": [], "V02": [12, 46], "V03": [14], "V04": []})

    def test_an_event_is_the_first_frame_with_the_square_inside_the_region(self):
        for clip, event in (("V02", 12), ("V02", 46), ("V03", 14)):
            inside = [any(at(shapes.draw(clip, n), x, y) for x in range(20, 28) for y in range(8, 16))
                      for n in (event - 1, event)]
            self.assertEqual(inside, [False, True], (clip, event))

    def test_truth_does_not_look_at_pixels_and_detection_does_not_look_at_the_plan(self):
        with mock.patch.object(shapes, "draw", side_effect=AssertionError("pixels")), \
                mock.patch.object(shapes, "score", side_effect=AssertionError("score")):
            self.assertEqual(shapes.planned_events("V02"), [12, 46])
        drawn = frames("V02")
        with mock.patch.object(shapes, "SQUARES", None), mock.patch.object(shapes, "BARS", None):
            self.assertEqual(shapes.detect(drawn), [[12, 100], [47, 54]])

    def test_a_square_that_misses_the_region_or_arrives_too_late_is_no_event(self):
        for square, expected in (((5, 2, 0, 255), []), ((5, 2, 1, 255), [16]), ((5, 2, 15, 255), [16]),
                                 ((5, 2, 16, 255), []), ((42, 1, 8, 255), [63]), ((43, 1, 8, 255), [])):
            with mock.patch.dict(shapes.SQUARES, {"V02": [square]}):
                self.assertEqual(shapes.planned_events("V02"), expected, square)


class Detection(unittest.TestCase):
    def test_scores_are_whole_percentages_rounded_down(self):
        for clip, number, expected in (
                ("V02", 11, 0), ("V02", 12, 25), ("V02", 15, 100), ("V02", 18, 25), ("V02", 19, 0), ("V02", 46, 6),
                ("V02", 47, 13), ("V02", 53, 54), ("V03", 14, 22), ("V03", 17, 90), ("V03", 40, 62), ("V03", 44, 0),
                ("V04", 0, 3), ("V04", 20, 3)):
            self.assertEqual(shapes.score(shapes.draw(clip, number)), expected, (clip, number))

    def test_predictions_are_literal(self):
        self.assertEqual({clip: shapes.detect(frames(clip)) for clip in shapes.SQUARES},
                         {"V01": [], "V02": [[12, 100], [47, 54]], "V03": [[14, 90], [40, 62]], "V04": []})

    def test_a_run_starts_at_the_floor_and_keeps_its_first_frame_and_highest_score(self):
        values = [9, 10, 30, 20, 9, 9, 100, 0, 11]
        with mock.patch.object(shapes, "score", side_effect=values):
            self.assertEqual(shapes.detect(range(9)), [[1, 30], [6, 100], [8, 11]])


class OperatingPoints(unittest.TestCase):
    def totals(self, threshold):
        code, out, err = run(SCRIPT, str(threshold))
        self.assertEqual((code, err), (0, b""))
        code, report, err = run_cli(out)
        self.assertEqual((code, err), (0, b""))
        return json.loads(out), json.loads(report)

    def test_from_50_to_70_one_false_alarm_goes_and_one_event_is_missed(self):
        low, low_report = self.totals(50)
        high, high_report = self.totals(70)
        self.assertEqual(low_report["total"], {"tp": 3, "fp": 1, "fn": 0, "precision": [3, 4], "recall": [3, 3]})
        self.assertEqual(high_report["total"], {"tp": 2, "fp": 0, "fn": 1, "precision": [2, 2], "recall": [2, 3]})
        self.assertEqual(low["clips"], high["clips"])
        self.assertEqual((low["threshold"], high["threshold"]), (50, 70))
        self.assertEqual([row["id"] for row in low_report["clips"]], ["V01", "V02", "V03", "V04"])
        self.assertEqual([row["fp"] for row in low_report["clips"]], [0, 0, 1, 0])
        self.assertEqual([row["fn"] for row in high_report["clips"]], [0, 1, 0, 0])

    def test_no_threshold_removes_the_bar_and_keeps_every_event(self):
        for threshold in range(101):
            total = json.loads(evaluate.respond(encode(shapes.packet(threshold)))[1])["total"]
            self.assertFalse(total["fp"] == 0 and total["fn"] == 0, threshold)

    def test_the_lowest_and_highest_threshold_are_accepted(self):
        for threshold, total in ((0, (3, 1, 0)), (100, (1, 0, 2))):
            report = self.totals(threshold)[1]["total"]
            self.assertEqual((report["tp"], report["fp"], report["fn"]), total)

    def test_usage_errors(self):
        for args in ([], ["50", "70"], ["101"], ["-1"], ["5.0"], ["x"], [""], ["\u0665"]):
            self.assertEqual(run(SCRIPT, *args), (2, b"", b"usage: python3 -B examples/shapes.py THRESHOLD\n"), args)

    def test_a_failed_stream_and_ctrl_c_have_exit_codes(self):
        for error, code in ((OSError, 3), (KeyboardInterrupt, 130)):
            with mock.patch.object(shapes.os, "write", side_effect=error):
                self.assertEqual(shapes.guarded(shapes.main, ["50"]), code)


class Budget(unittest.TestCase):
    def test_two_frames_fit_the_invented_budget_and_64_do_not(self):
        self.assertEqual((shapes.raw_bytes(2), shapes.raw_bytes(64), shapes.BUDGET_BYTES), (1536, 49152, 8192))
        self.assertEqual(shapes.raw_bytes(64), sum(map(len, frames("V02"))))
        self.assertTrue(shapes.raw_bytes(10) <= shapes.BUDGET_BYTES < shapes.raw_bytes(11))


class Measurement(unittest.TestCase):
    def test_the_measurement_prints_every_field_once(self):
        # No timing or memory value is compared with a limit.
        code, out, err = run(MEASURE)
        self.assertEqual((code, err), (0, b""))
        result = json.loads(out)
        self.assertEqual(list(result), ["warmup", "samples", "min_ns", "median_ns", "max_ns", "raw_pixel_bytes",
                                        "traced_peak_bytes"])
        self.assertEqual({type(value) for value in result.values()}, {int})
        self.assertEqual((result["warmup"], result["samples"], result["raw_pixel_bytes"]), (3, 21, 49152))
        self.assertTrue(result["min_ns"] <= result["median_ns"] <= result["max_ns"])

    def test_times_are_differences_and_the_fields_hold_the_right_ones(self):
        # On this invented clock the 21 samples take 1 to 21 nanoseconds, in mixed order.
        ticks = []
        for number in range(21):
            ticks += [1000 * number, 1000 * number + (number * 5) % 21 + 1]
        with mock.patch.object(measure, "work"), mock.patch.object(measure.time, "perf_counter_ns", side_effect=ticks):
            self.assertEqual(measure.timings(), list(range(1, 22)))
        with mock.patch.object(measure, "timings", return_value=list(range(1, 22))), \
                mock.patch.object(measure, "traced_peak", return_value=77), \
                mock.patch.object(shapes, "emit") as emitted:
            self.assertEqual(measure.main([]), 0)
        emitted.assert_called_once_with({"warmup": 3, "samples": 21, "min_ns": 1, "median_ns": 11, "max_ns": 21,
                                         "raw_pixel_bytes": 49152, "traced_peak_bytes": 77})

    def test_the_work_is_fixed_and_bounded_and_tracing_stops(self):
        with mock.patch.object(measure, "work") as work:
            self.assertEqual(len(measure.timings()), 21)
            self.assertEqual(work.call_count, 24)
            measure.traced_peak()
            self.assertEqual(work.call_count, 25)
        with mock.patch.object(measure, "work", side_effect=KeyError), self.assertRaises(KeyError):
            measure.traced_peak()
        self.assertFalse(measure.tracemalloc.is_tracing())
        self.assertEqual(measure.work(), [[12, 100], [47, 54]])

    def test_an_argument_is_refused(self):
        self.assertEqual(run(MEASURE, "x"), (2, b"", b"usage: python3 -B examples/measure.py\n"))

    def test_the_examples_import_no_network_process_or_host_module(self):
        for path, expected in ((SCRIPT, {"json", "os", "re", "sys"}),
                               (MEASURE, {"os", "shapes", "sys", "time", "tracemalloc"})):
            tree = ast.parse(path.read_text(encoding="utf-8"))
            imports = {n.name for node in ast.walk(tree) if isinstance(node, ast.Import) for n in node.names}
            self.assertEqual(imports, expected)
            self.assertFalse([node for node in ast.walk(tree) if isinstance(node, ast.ImportFrom)])
            used = {node.attr for node in ast.walk(tree)
                    if isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name) and node.value.id == "os"}
            self.assertEqual(used, {"write"})
            self.assertFalse({node.id for node in ast.walk(tree) if isinstance(node, ast.Name)} & {
                "open", "exec", "eval", "compile", "__import__"})


if __name__ == "__main__":
    unittest.main()
