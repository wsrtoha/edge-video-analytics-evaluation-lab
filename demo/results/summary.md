# Demonstration results

Each scenario ran the real command once. PASS means the answer matched the expected one.

## Two events, two alarms, one wrong way to pair them

Scenario `greedy-trap`: exit 0, PASS.

The alarm at frame 3 could serve either event. If it took the event at frame 2, the alarm at frame 1 would be left over. Pairing 1 with 2 and 3 with 4 finds both events.

Threshold: 70.

| Clip | Matches | False alarms | Misses | Precision | Recall |
|---|---|---|---|---|---|
| V01 | 2 | 0 | 0 | 2 of 2 | 2 of 2 |
| total | 2 | 0 | 0 | 2 of 2 | 2 of 2 |

## An alarm without an event

Scenario `false-alarm`: exit 0, PASS.

There is no event, so the alarm is false. Recall has no denominator and is undefined.

Threshold: 50.

| Clip | Matches | False alarms | Misses | Precision | Recall |
|---|---|---|---|---|---|
| V01 | 0 | 1 | 0 | 0 of 1 | undefined |
| total | 0 | 1 | 0 | 0 of 1 | undefined |

## An event without an alarm

Scenario `miss`: exit 0, PASS.

No alarm was raised. Precision has no denominator and is undefined, which is different from 0.

Threshold: 50.

| Clip | Matches | False alarms | Misses | Precision | Recall |
|---|---|---|---|---|---|
| V01 | 0 | 0 | 1 | undefined | 0 of 1 |
| total | 0 | 0 | 1 | undefined | 0 of 1 |

## An alarm one frame late, exactly at the threshold

Scenario `one-frame-late`: exit 0, PASS.

A distance of one frame matches, and a score equal to the threshold is kept.

Threshold: 70.

| Clip | Matches | False alarms | Misses | Precision | Recall |
|---|---|---|---|---|---|
| V01 | 1 | 0 | 0 | 1 of 1 | 1 of 1 |
| total | 1 | 0 | 0 | 1 of 1 | 1 of 1 |

## An alarm two frames late

Scenario `two-frames-late`: exit 0, PASS.

Two frames are too far apart. The same alarm is now a false alarm, and the event is a miss.

Threshold: 70.

| Clip | Matches | False alarms | Misses | Precision | Recall |
|---|---|---|---|---|---|
| V01 | 0 | 1 | 1 | 0 of 1 | 0 of 1 |
| total | 0 | 1 | 1 | 0 of 1 | 0 of 1 |

## Frame 63 and frame 0 are not neighbors

Scenario `first-and-last-frame`: exit 0, PASS.

A clip does not wrap around. The alarm at frame 0 cannot match the event at frame 63.

Threshold: 50.

| Clip | Matches | False alarms | Misses | Precision | Recall |
|---|---|---|---|---|---|
| V01 | 0 | 1 | 1 | 0 of 1 | 0 of 1 |
| total | 0 | 1 | 1 | 0 of 1 | 0 of 1 |

## Nothing happened and nothing was reported

Scenario `empty-scene`: exit 0, PASS.

Both fractions are undefined. An empty clip is no proof that a detector works.

Threshold: 50.

| Clip | Matches | False alarms | Misses | Precision | Recall |
|---|---|---|---|---|---|
| V01 | 0 | 0 | 0 | undefined | undefined |
| total | 0 | 0 | 0 | undefined | undefined |

## Three identical alarms for one event

Scenario `duplicate-alarm`: exit 0, PASS.

One alarm matches. The two repeats count as false alarms.

Threshold: 60.

| Clip | Matches | False alarms | Misses | Precision | Recall |
|---|---|---|---|---|---|
| V01 | 1 | 2 | 0 | 1 of 3 | 1 of 1 |
| total | 1 | 2 | 0 | 1 of 3 | 1 of 1 |

## Two identical alarms between two events

Scenario `shared-frame`: exit 0, PASS.

Each alarm serves one event, so both events are found.

Threshold: 60.

| Clip | Matches | False alarms | Misses | Precision | Recall |
|---|---|---|---|---|---|
| V01 | 2 | 0 | 0 | 2 of 2 | 2 of 2 |
| total | 2 | 0 | 0 | 2 of 2 | 2 of 2 |

## The same frame number in two clips

Scenario `two-clips`: exit 0, PASS.

The event is in V01 and the alarm is in V02. They never match, although both have frame 2.

Threshold: 50.

| Clip | Matches | False alarms | Misses | Precision | Recall |
|---|---|---|---|---|---|
| V01 | 0 | 0 | 1 | undefined | 0 of 1 |
| V02 | 0 | 1 | 0 | 0 of 1 | undefined |
| total | 0 | 1 | 1 | 0 of 1 | 0 of 1 |

## Totals are pooled, not averaged

Scenario `mixed-clips`: exit 0, PASS.

V01 has a precision of 1 of 1 and V03 of 0 of 3. The total is 1 of 4, while the average of the two would be one half.

Threshold: 50.

| Clip | Matches | False alarms | Misses | Precision | Recall |
|---|---|---|---|---|---|
| V01 | 1 | 0 | 0 | 1 of 1 | 1 of 1 |
| V02 | 0 | 0 | 2 | undefined | 0 of 2 |
| V03 | 0 | 3 | 0 | 0 of 3 | undefined |
| total | 1 | 3 | 2 | 1 of 4 | 1 of 3 |

## A bad prediction below the threshold

Scenario `low-score-out-of-range`: exit 2, PASS.

Frame 64 does not exist. The score of 10 would have been dropped anyway, but the packet is still refused as a whole.

Output: `{"error": "INVALID"}`

## The same event listed twice

Scenario `repeated-event`: exit 2, PASS.

Alarms may repeat, but events may not.

Output: `{"error": "INVALID"}`

## Text that stops in the middle

Scenario `malformed`: exit 2, PASS.

The document is not complete JSON.

Output: `{"error": "INVALID"}`

## Generated clips at threshold 50

Scenario `drawn-at-50`: exit 0, PASS.

All three planned events are found, the dim square one frame late. The bright bar in V03 scores 62 and causes a false alarm.

Threshold: 50.

| Clip | Matches | False alarms | Misses | Precision | Recall |
|---|---|---|---|---|---|
| V01 | 0 | 0 | 0 | undefined | undefined |
| V02 | 2 | 0 | 0 | 2 of 2 | 2 of 2 |
| V03 | 1 | 1 | 0 | 1 of 2 | 1 of 1 |
| V04 | 0 | 0 | 0 | undefined | undefined |
| total | 3 | 1 | 0 | 3 of 4 | 3 of 3 |

## Generated clips at threshold 70

Scenario `drawn-at-70`: exit 0, PASS.

The predictions are the same as at 50. The bar is gone, and so is the dim square in V02, whose best score is 54.

Threshold: 70.

| Clip | Matches | False alarms | Misses | Precision | Recall |
|---|---|---|---|---|---|
| V01 | 0 | 0 | 0 | undefined | undefined |
| V02 | 1 | 0 | 1 | 1 of 1 | 1 of 2 |
| V03 | 1 | 0 | 0 | 1 of 1 | 1 of 1 |
| V04 | 0 | 0 | 0 | undefined | undefined |
| total | 2 | 0 | 1 | 2 of 2 | 2 of 3 |

## Totals

Scenarios: 16 PASS, 0 FAIL.

## Limits

- Every clip, event and alarm is invented. Nothing here was measured on a camera or a trained detector.
- The counts describe these packets only. They say nothing about field accuracy or readiness for use.
- An event counts as found when an alarm lies within one frame. The cause of the alarm is not examined.
