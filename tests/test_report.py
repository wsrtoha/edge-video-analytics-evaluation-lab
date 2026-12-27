"""Fields, fractions, pooled totals, ordering and exit codes of the report."""
import copy
import itertools
import json
import random
import unittest

from support import clip, encode, evaluate, packet, report, run_cli


class Report(unittest.TestCase):
    def test_the_report_has_exactly_the_specified_fields(self):
        result = report(packet())
        self.assertEqual(set(result), {"clips", "total"})
        numbers = {"tp", "fp", "fn", "precision", "recall"}
        self.assertEqual(set(result["clips"][0]), numbers | {"id"})
        self.assertEqual(set(result["total"]), numbers)

    def test_fractions_keep_their_counts_and_are_not_reduced(self):
        total = report(packet(clip([1, 4, 8, 9], [(0, 50), (5, 90), (14, 79), (17, 99)])))["total"]
        self.assertEqual((total["precision"], total["recall"]), ([2, 4], [2, 4]))
        self.assertEqual(evaluate.metrics(0, 3, 6), {"tp": 0, "fp": 3, "fn": 6, "precision": [0, 3], "recall": [0, 6]})

    def test_a_ratio_without_a_denominator_is_null_and_not_zero(self):
        for events, alarms, precision, recall in (([], [], None, None), ([2], [], None, [0, 1]),
                                                  ([], [(2, 75)], [0, 1], None), ([2], [(9, 75)], [0, 1], [0, 1]),
                                                  ([2], [(2, 49)], None, [0, 1])):
            total = report(packet(clip(events, alarms)))["total"]
            self.assertEqual((total["precision"], total["recall"]), (precision, recall))

    def test_totals_pool_the_counts_and_do_not_average_the_clips(self):
        value = packet(clip([1], [(1, 90)]), clip([], [(n * 3, 90) for n in range(9)], "V02"))
        result = report(value)
        self.assertEqual([row["precision"] for row in result["clips"]], [[1, 1], [0, 9]])
        self.assertEqual(result["total"], {"tp": 1, "fp": 9, "fn": 0, "precision": [1, 10], "recall": [1, 1]})

    def test_order_of_clips_events_predictions_and_keys_changes_no_byte(self):
        clips = [clip([2, 4, 9], [(3, 90), (1, 80), (9, 20)]), clip([5], [(5, 60), (5, 60)], "V02"), clip(name="V10")]
        expected = evaluate.respond(encode(packet(*clips)))
        chance = random.Random(3)
        for order in itertools.permutations(clips):
            order = copy.deepcopy(order)
            for one in order:
                chance.shuffle(one["truth"])
                chance.shuffle(one["predictions"])
            value = packet(*[dict(reversed(one.items())) for one in order])
            self.assertEqual(evaluate.respond(encode(dict(reversed(value.items())))), expected)
        self.assertEqual([row["id"] for row in json.loads(expected[1])["clips"]], ["V01", "V02", "V10"])

    def test_the_input_is_not_changed(self):
        value = packet(clip([4, 2], [(3, 90), (1, 10)], "V02"), clip())
        before = copy.deepcopy(value)
        report(value)
        self.assertEqual(value, before)

    def test_four_full_clips_fit_and_every_valid_packet_exits_0(self):
        full = packet(*[clip(range(32), [(n, 100) for n in range(32)], "V%02d" % n) for n in range(96, 100)])
        code, out, err = run_cli(encode(full))
        self.assertEqual((code, err), (0, b""))
        self.assertEqual(json.loads(out)["total"], {"tp": 128, "fp": 0, "fn": 0, "precision": [128, 128],
                                                    "recall": [128, 128]})
        for value in (packet(clip([1], [(9, 99)])), packet(clip()), packet(clip([1]))):
            self.assertEqual(run_cli(encode(value))[0], 0)


if __name__ == "__main__":
    unittest.main()
