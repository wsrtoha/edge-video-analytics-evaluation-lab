"""Matching inside a clip: every five-frame case, larger random cases and the known traps."""
import itertools
import random
import unittest

from support import clip, counts, evaluate, packet, report


def brute_force(events, alarms):
    """Try every assignment: each event stays alone or takes any free alarm at most one frame away."""
    if not events:
        return 0
    best = brute_force(events[1:], alarms)
    for number, alarm in enumerate(alarms):
        if abs(alarm - events[0]) <= 1:
            best = max(best, 1 + brute_force(events[1:], alarms[:number] + alarms[number + 1:]))
    return best


def augmenting_paths(events, alarms):
    """Maximum bipartite matching by the textbook method, which knows nothing about time order."""
    taken = {}

    def place(event, tried):
        for number, alarm in enumerate(alarms):
            if abs(alarm - event) <= 1 and number not in tried:
                tried.add(number)
                if number not in taken or place(taken[number], tried):
                    taken[number] = event
                    return True
        return False
    return sum(place(event, set()) for event in events)


class Matching(unittest.TestCase):
    def test_all_7776_five_frame_configurations(self):
        checked = 0
        for cells in itertools.product(itertools.product((0, 1), (0, 1, 2)), repeat=5):
            events = [frame for frame, (event, _) in enumerate(cells) if event]
            alarms = [frame for frame, (_, count) in enumerate(cells) for _ in range(count)]
            tp = brute_force(events, alarms)
            self.assertEqual(counts(events, [(frame, 50) for frame in alarms]),
                             (tp, len(alarms) - tp, len(events) - tp), cells)
            checked += 1
        self.assertEqual(checked, 7776)

    def test_random_full_length_clips_in_any_order(self):
        chance = random.Random(24)
        for _ in range(3000):
            span = chance.choice((8, 24, 64))
            events = chance.sample(range(span), chance.randint(0, min(span, 32)))
            alarms = [chance.randrange(span) for _ in range(chance.randint(0, 32))]
            self.assertEqual(evaluate.count_matches(events, alarms), augmenting_paths(events, alarms), (events, alarms))

    def test_one_frame_is_close_enough_and_two_are_not(self):
        for distance in range(-3, 4):
            tp = int(abs(distance) <= 1)
            self.assertEqual(counts([10], [(10 + distance, 50)]), (tp, 1 - tp, 1 - tp), distance)

    def test_choosing_the_nearest_or_the_most_confident_alarm_first_would_lose_a_match(self):
        # The alarm at 3 is the more confident one and may take either event. Taking 2 leaves 4 without a partner.
        self.assertEqual(counts([2, 4], [(3, 90), (1, 80)], 70), (2, 0, 0))
        # Event 2 is nearest to alarm 2. Taking it leaves event 1 and alarm 3 two frames apart.
        self.assertEqual(counts([1, 2], [(2, 90), (3, 80)]), (2, 0, 0))

    def test_each_repeated_alarm_counts(self):
        self.assertEqual(counts([4], [(4, 60), (4, 60)]), (1, 1, 0))
        self.assertEqual(counts([3, 5], [(4, 60), (4, 60)]), (2, 0, 0))
        self.assertEqual(counts([4], [(4, 60)] * 32), (1, 31, 0))

    def test_one_alarm_serves_one_event(self):
        self.assertEqual(counts([1, 3], [(2, 99)]), (1, 0, 1))
        self.assertEqual(counts([1, 2, 3], [(2, 99)]), (1, 0, 2))

    def test_the_first_and_last_frame_are_not_neighbors(self):
        self.assertEqual(counts([63], [(0, 99)]), (0, 1, 1))
        self.assertEqual(counts([0, 63], [(1, 99), (62, 99)]), (2, 0, 0))

    def test_a_long_chain_needs_every_alarm_shifted(self):
        events = list(range(0, 64, 2))
        self.assertEqual(counts(events, [(frame + 1, 50) for frame in events]), (32, 0, 0))
        self.assertEqual(counts(list(range(32)), [(frame, 50) for frame in range(2, 34)]), (31, 1, 1))

    def test_clips_never_share_events_or_alarms(self):
        rows = report(packet(clip([2]), clip([], [(2, 80)], "V02")))
        self.assertEqual([(r["tp"], r["fp"], r["fn"]) for r in rows["clips"]], [(0, 0, 1), (0, 1, 0)])
        self.assertEqual((rows["total"]["tp"], rows["total"]["fp"], rows["total"]["fn"]), (0, 1, 1))


class Threshold(unittest.TestCase):
    def test_a_score_equal_to_the_threshold_is_kept(self):
        for threshold in range(1, 101):
            self.assertEqual(counts([5], [(5, threshold)], threshold), (1, 0, 0))
            self.assertEqual(counts([5], [(5, threshold - 1)], threshold), (0, 0, 1))
        self.assertEqual(counts([5], [(5, 0)], 0), (1, 0, 0))

    def test_a_higher_threshold_never_adds_a_match_or_a_false_alarm(self):
        chance = random.Random(7)
        for _ in range(60):
            events = chance.sample(range(24), 10)
            predictions = [(chance.randrange(24), chance.randint(0, 100)) for _ in range(20)]
            results = [counts(events, predictions, threshold) for threshold in range(101)]
            for (tp, fp, _), (later, later_fp, _) in zip(results, results[1:]):
                self.assertLessEqual(later, tp)
                self.assertLessEqual(later_fp, fp)


if __name__ == "__main__":
    unittest.main()
