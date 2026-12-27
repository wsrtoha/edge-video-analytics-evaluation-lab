# Edge video analytics evaluation lab

Raising the score threshold from 50 to 70 removes the only false alarm in this repository's four generated clips. It also loses one of their three events. No threshold avoids both, because the misleading light scores 62 and the dim object only 54. This offline Python lab makes that trade visible by comparing time-stamped alarms with known events.

Version 0.1.0. Every clip, event and alarm is invented. The frames are simple shapes drawn in memory. There is no camera, footage or trained model here.

## Quick start

Python 3.11 to 3.13, no packages to install. From the repository root in a POSIX shell or `cmd` (on Windows, use `python` if `python3` is not found):

```
python3 -B evaluate.py < examples/greedy-trap.json
```

The input has two events, at frames 2 and 4, and two alarms, at frames 3 and 1 with scores 90 and 80:

```json
{"version": 1, "threshold": 70, "clips": [
 {"id": "V01", "truth": [2, 4], "predictions": [[3, 90], [1, 80]]}
]}
```

Output, exit code 0:

```
{"clips":[{"fn":0,"fp":0,"id":"V01","precision":[2,2],"recall":[2,2],"tp":2}],"total":{"fn":0,"fp":0,"precision":[2,2],"recall":[2,2],"tp":2}}
```

`tp` counts matches, `fp` false alarms and `fn` misses. Both events are found.

## Matching

An alarm is kept when its score is at least the threshold. A kept alarm matches an event in the same clip when their frames differ by at most one. Each alarm and each event is used once at most, and the program finds the largest possible number of pairs.

The quick start shows why the choice of pairs matters. The alarm at frame 3 fits both events. If the most confident alarm chose first and took the event at frame 2, the alarm at frame 1 would be left over. The event at frame 4 would then count as missed. The program walks events and alarms in time order instead:

- If the earliest remaining alarm is more than one frame before the earliest event, it is a false alarm.
- If the earliest remaining event is more than one frame before that alarm, it is a miss.
- Otherwise the two are paired.

This needs one sort of each list and one pass over both. It always reaches the maximum, because every event accepts the same distance. The tests compare it with a search through all pairings for each of 7776 small cases.

## Counts and fractions

| Field | Meaning |
|---|---|
| `tp` | matched pairs |
| `fp` | kept alarms left without a partner |
| `fn` | events left without a partner |
| `precision` | `[tp, tp + fp]` |
| `recall` | `[tp, tp + fn]` |

Precision is the share of kept alarms that matched an event. Recall is the share of events that were found. The fractions are not reduced, so a precision of `[2,4]` still shows that there were four alarms. A fraction with a zero denominator is `null`, which is different from zero. `total` adds the counts of all clips and builds both fractions from the sums. It does not average the clips.

### Repeated alarms

`examples/duplicate-alarm.json` has one event at frame 4 and three identical alarms:

```
python3 -B evaluate.py < examples/duplicate-alarm.json
```

```
{"clips":[{"fn":0,"fp":2,"id":"V01","precision":[1,3],"recall":[1,1],"tp":1}],"total":{"fn":0,"fp":2,"precision":[1,3],"recall":[1,1],"tp":1}}
```

One alarm matches and the other two are false. A detector that repeats itself pays for it in precision.

### Clips stay apart

In `examples/two-clips.json` the event is at frame 2 of V01 and the alarm at frame 2 of V02:

```
python3 -B evaluate.py < examples/two-clips.json
```

```
{"clips":[{"fn":1,"fp":0,"id":"V01","precision":null,"recall":[0,1],"tp":0},{"fn":0,"fp":1,"id":"V02","precision":[0,1],"recall":null,"tp":0}],"total":{"fn":1,"fp":1,"precision":[0,1],"recall":[0,1],"tp":0}}
```

Clip V01 has a miss, V02 has a false alarm and nothing matches.

## Two operating points

`examples/shapes.py` draws four clips of 64 frames, 32 by 24 pixels each. Squares of 8 by 8 pixels move from left to right past a fixed watched region of the same size. An event is the first frame in which a square touches the region. It is calculated from the planned motion, never from pixels.

A separate rule looks only at pixels. The score of a frame is the average brightness of the region in percent, rounded down. Each run of frames that score 10 or more gives one alarm. The alarm carries the first frame of the run and the highest score in it.

| Clip | What is drawn | Events | Alarms and scores |
|---|---|---|---|
| V01 | nothing | none | none |
| V02 | a white square, then a dim, slow one | 12, 46 | 12 with 100, 47 with 54 |
| V03 | a bright square, then a bar of light in the region | 14 | 14 with 90, 40 with 62 |
| V04 | faint noise and a square that passes above the region | none | none |

The threshold is copied into the packet and changes nothing else, so both runs score the same alarms:

```
python3 -B examples/shapes.py 50 | python3 -B evaluate.py
python3 -B examples/shapes.py 70 | python3 -B evaluate.py
```

| Threshold | Matches | False alarms | Misses | Precision | Recall |
|---|---|---|---|---|---|
| 50 | 3 | 1 | 0 | 3 of 4 | 3 of 3 |
| 70 | 2 | 0 | 1 | 2 of 2 | 2 of 3 |

At 70 every kept alarm is right, but one event is missed. Whether that is better depends on what a miss costs, and the lab cannot answer that. A higher threshold never adds a match or a false alarm on the same predictions.

## Three numbers that are easy to confuse

An event score, a pixel score and a measurement of the running program answer different questions.

| Number | What it describes | Where |
|---|---|---|
| precision and recall | alarms compared with known events | `evaluate.py` |
| brightness score | one operation on synthetic pixels | `examples/shapes.py` |
| nanoseconds and traced bytes | this Python process on this machine | `examples/measure.py` |

The size of raw pixels is plain arithmetic. At one byte per pixel, a frame has 32 x 24 = 768 bytes. The budget of 8192 bytes is invented:

| Buffer | Raw pixels | Within 8192 bytes |
|---|---|---|
| 2 frames | 1536 bytes | yes |
| 64 frames | 49152 bytes | no |

This leaves out what Python needs for its own objects. `python3 -B examples/measure.py` is optional and measures that side. It draws clip V02 and detects its alarms 3 times as a warm-up and 21 times with a timer, then once more while tracing memory. The result is one line with times in nanoseconds and the peak of traced Python allocations in bytes. The times change with every run and the peak depends on the Python version, so neither is recorded here. The peak is not the memory of the whole process or of an accelerator, and the times do not predict the speed of an edge device.

## Input

One JSON object of at most 16384 bytes, with exactly these fields. All limits are inclusive.

| Field | Value |
|---|---|
| `version` | 1 |
| `threshold` | 0 to 100 |
| `clips` | 1 to 4 objects with different ids |
| clip `id` | `V01` to `V99` |
| clip `truth` | 0 to 32 different frame numbers |
| clip `predictions` | 0 to 32 pairs of frame number and score, repeats allowed |
| frame number | 0 to 63 |
| score | 0 to 100 |

Numbers must be plain integers, so `5.0` and `1e1` are refused. A duplicate key, a byte order mark, nesting deeper than six levels or one bad item rejects the whole document. That includes a bad prediction below the threshold. The error message never repeats the input.

| Exit | Output |
|---|---|
| 0 | the report, whatever the counts |
| 2 | `{"error":"INVALID"}`, or `{"error":"USAGE"}` if any argument was given |
| 3 | `{"error":"IO_ERROR"}` if standard input failed. If standard output failed, do not rely on any output |
| 130 | interrupted by Ctrl-C. Do not rely on any output |

## Safety boundary

The lab opens no camera or video file and recognizes nobody. A good score here says nothing about a real detector, and no report should be read as approval to deploy one.

## Architecture

```mermaid
flowchart LR
    literal["packet as JSON"] --> parse["parse: strict JSON, 16384 bytes"]
    plan["planned motion"] --> truth["truth: first frame in the region"]
    plan --> pixels["pixels: 64 frames per clip"]
    pixels --> alarms["alarms: region brightness as a score"]
    truth --> parse
    alarms --> parse
    parse --> validate["validate: fields, frames and scores"]
    validate --> keep["keep scores at or above the threshold"]
    keep --> pair["pair one to one inside each clip"]
    pair --> counts["matches, false alarms, misses and fractions"]
    counts --> reader["report for a reader"]
    parse -->|refused| invalid["INVALID, exit 2"]
    validate -->|refused| invalid
```

`parse`, `validate` and `analyze` in `evaluate.py` are pure functions. The planned motion and everything drawn from it live in `examples/shapes.py`.

## Demonstration

```
python3 -B demo/run_demo.py
```

Sixteen scenarios run through the real command and are compared with literal expected answers. Fourteen have literal inputs, and two are the generated clips at both thresholds. The committed output is in [demo/results/summary.md](demo/results/summary.md), and [docs/demo-guide.md](docs/demo-guide.md) explains how to reproduce it.

## Testing

```
python3 -B -W always::ResourceWarning -m unittest discover -s tests
python3 tests/privacy_scan.py
```

The suite runs 138 frozen acceptance cases through the command. For clips of five frames with at most two alarms per frame, it compares all 7776 arrangements with a brute-force search. It also compares 3000 random clips with a second matching method. [docs/requirements-to-tests.md](docs/requirements-to-tests.md) maps each requirement to its tests.

Run `python3 tests/privacy_scan.py --self-test` on Linux, because it checks Unix permissions and named pipes. The credential gate needs `detect-secrets` 1.5.0: `python3 tests/credential_gate.py`, then the same with `--unfiltered`.

## Provenance

This is personal work with invented data. The implementation is AI-assisted: AI models wrote the code, tests and documents from a written specification, and the author directed the work. No real footage, person, site or trained model was used. [docs/review-history.md](docs/review-history.md) records what was checked, [docs/assumptions.md](docs/assumptions.md) explains the rules and [docs/known-limitations.md](docs/known-limitations.md) lists what the scores cannot tell you.

## License

Apache License 2.0. See `LICENSE`.
