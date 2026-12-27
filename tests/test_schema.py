"""Exact fields, types, bounds, clip identities, list lengths and refusal of the whole document."""
import copy
import unittest

from support import INVALID, clip, encode, evaluate, packet, run_cli

WRONG = [None, True, False, 1.5, "", "x", "1", {}, {"a": 1}]


class Schema(unittest.TestCase):
    def ok(self, value):
        evaluate.validate(value)

    def bad(self, value, note=None):
        with self.assertRaises(evaluate.Invalid, msg=note):
            evaluate.validate(value)

    def test_the_version_is_the_integer_1(self):
        self.ok(packet(version=1))
        for value in [0, 2, -1, 1.0, 10 ** 400, [], [1], *WRONG]:
            self.bad(packet(version=value), repr(value)[:20])

    def test_thresholds_and_confidences_from_0_to_100(self):
        for value in range(101):
            self.ok(packet(clip([], [(0, value)]), threshold=value))
        for value in [-1, 101, 50.0, 10 ** 400, [], [1], *WRONG]:
            self.bad(packet(threshold=value), repr(value)[:20])
            self.bad(packet(clip([], [(0, value)])), repr(value)[:20])

    def test_frames_from_0_to_63_in_events_and_predictions(self):
        for value in range(64):
            self.ok(packet(clip([value], [(value, 0)])))
        for value in [-1, 64, 5.0, 10 ** 400, [], [1], *WRONG]:
            self.bad(packet(clip([value])), repr(value)[:20])
            self.bad(packet(clip([], [(value, 50)])), repr(value)[:20])

    def test_one_to_four_clips(self):
        for count, check in ((0, self.bad), (1, self.ok), (4, self.ok), (5, self.bad)):
            check(packet(clips=[clip(name="V%02d" % n) for n in range(1, count + 1)]))

    def test_clip_ids_are_v01_to_v99(self):
        for number in range(1, 100):
            self.ok(packet(clip(name="V%02d" % number)))
        for value in ["V00", "V1", "V001", "V100", "v01", "V01 ", " V01", "V01\n", "V-1", "V+1", "V0\u0661", "\uff3601",
                      "V\uff10\uff11", "C01", 1, [], *WRONG]:
            self.bad(packet(clip(name=value)), repr(value))

    def test_a_repeated_clip_is_refused_even_with_other_contents(self):
        self.bad(packet(clip(), clip()))
        self.bad(packet(clip([1]), clip(name="V02"), clip([], [(9, 9)])))

    def test_zero_to_32_events_without_repeats(self):
        for count, check in ((0, self.ok), (32, self.ok), (33, self.bad)):
            check(packet(clip(range(count))))
        self.bad(packet(clip([5, 5])))
        self.bad(packet(clip([5, 9, 0, 5])))

    def test_zero_to_32_predictions_with_repeats(self):
        for count, check in ((0, self.ok), (32, self.ok), (33, self.bad)):
            check(packet(clip([], [(5, 50)] * count)))

    def test_a_prediction_is_a_list_of_exactly_two_integers(self):
        for value in [[], [1], [1, 2, 3], [[1, 2]], (1, 2), 1, "12", *WRONG]:
            value = packet(clips=[{"id": "V01", "truth": [], "predictions": [[1, 2], value]}])
            self.bad(value, repr(value))

    def test_a_bad_prediction_below_the_threshold_still_refuses_the_packet(self):
        for bad in ([64, 0], [5, -1], [5, 0, 0], [5]):
            value = packet(clip([5], [[5, 99], bad]), threshold=100)
            self.bad(value, bad)
            self.assertEqual(run_cli(encode(value)), (2, INVALID, b""))

    def test_an_error_in_the_last_item_of_the_last_clip_refuses_the_packet(self):
        clips = [clip(range(32), [(n, 50) for n in range(32)], "V%02d" % n) for n in range(1, 5)]
        self.ok(packet(*clips))
        for field, wrong in (("truth", 64), ("predictions", [0, 101])):
            broken = copy.deepcopy(clips)
            broken[3][field][31] = wrong
            self.bad(packet(*broken))
            self.assertEqual(run_cli(encode(packet(*broken))), (2, INVALID, b""))

    def test_containers_of_the_wrong_kind(self):
        for value in [1, *WRONG]:
            self.bad(value)
            self.bad(packet(clips=value), repr(value))
            self.bad(packet(clips=[value]), repr(value))
            self.bad(packet(dict(clip(), truth=value)), repr(value))
            self.bad(packet(dict(clip(), predictions=value)), repr(value))

    def test_missing_extra_and_misspelled_fields_at_both_levels(self):
        for place in (lambda d: d, lambda d: d["clips"][0]):
            for field in list(place(packet())):
                value = packet()
                kept = place(value).pop(field)
                self.bad(value, field)
                place(value)[field.upper()] = kept
                self.bad(value, field)
            value = packet()
            place(value)["note"] = 1
            self.bad(value)


if __name__ == "__main__":
    unittest.main()
