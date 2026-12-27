# Demonstration guide

## Run it

From the repository root:

```
python3 -B demo/run_demo.py
python3 -B demo/run_demo.py --output demo-results
```

The second form also writes `results.json` and `summary.md` into a new directory. That path must not exist, contain `..` or pass through a symbolic link. Compare the files with the committed copies:

```
diff -u demo/results/results.json demo-results/results.json
diff -u demo/results/summary.md demo-results/summary.md
```

## Scenarios

| Scenario | What it shows | Exit |
|---|---|---|
| greedy-trap | pairing the most confident alarm first would lose a match | 0 |
| false-alarm | an alarm without an event | 0 |
| miss | an event without an alarm | 0 |
| one-frame-late | a distance of one frame and a score equal to the threshold | 0 |
| two-frames-late | one late alarm is a false alarm and a miss | 0 |
| first-and-last-frame | a clip does not wrap around | 0 |
| empty-scene | both fractions are undefined | 0 |
| duplicate-alarm | repeats are false alarms | 0 |
| shared-frame | two alarms in one frame serve two events | 0 |
| two-clips | clips never share events or alarms | 0 |
| mixed-clips | totals are pooled, not averaged | 0 |
| low-score-out-of-range | a bad prediction is refused even below the threshold | 2 |
| repeated-event | an event may appear only once | 2 |
| malformed | text that stops in the middle | 2 |
| drawn-at-50 | generated clips with one false alarm and no miss | 0 |
| drawn-at-70 | the same clips with no false alarm and one miss | 0 |

Explanations and expected answers are literal values in `demo/scenarios.json`, and so are the inputs of the first fourteen scenarios. For the last two, the runner starts `examples/shapes.py` and passes its packet on. The expected answers are never calculated by the runner.

## Read the result

PASS means that the exit code, the output bytes and the empty standard error all matched. Exit 2 from a scenario can therefore be a PASS. The runner itself exits 0 when every scenario passes and 1 when any fails.

If a write fails, or you press Ctrl-C while it writes, the runner removes the files it created. It leaves the directory in place when something else has written there. When several runs use the same new directory, the first to create it wins and the others exit 2. A killed run cannot clean up. Choose a parent directory that other users cannot change.
