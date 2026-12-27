"""Offline scoring of alarms against known events in short synthetic clips.

Usage: python3 -B evaluate.py < packet.json

One run reads one JSON document from standard input and writes one line of JSON to standard output. parse,
validate and analyze are pure functions: they take values, return new values and touch no file, network, clock or
environment. Only the functions below the "command" line read or write a stream.

Every clip is invented. The counts describe one packet and are no verdict on a camera, a detector or a site.

Exit: 0 the packet was scored, whatever the counts, 2 bad arguments or an invalid document, 3 a failed stream,
130 interrupted.
"""
import sys

try:
    import json
    import os
    import re
    import select
except KeyboardInterrupt:
    # Ctrl-C can arrive while these load, before main() is there to handle it.
    sys.exit(130)

VERSION = "0.1.0"
MAX_BYTES = 16384
MAX_DEPTH = 6
MAX_CLIPS = 4
FRAMES = 64
MAX_ITEMS = 32
TOLERANCE = 1

CLIP_ID = re.compile(r"V(?!00)[0-9]{2}")


class Invalid(ValueError):
    """The document is refused as a whole."""


# ---------------------------------------------------------------- strict JSON

def _check_structure(text):
    """Bound the nesting before the decoder recurses, and refuse any non-ASCII character outside a string."""
    depth, in_string, escaped = 0, False, False
    for char in text:
        if in_string:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == '"':
                in_string = False
        elif char == '"':
            in_string = True
        elif char in "[{":
            depth += 1
            if depth > MAX_DEPTH:
                raise Invalid("nesting")
        elif char in "]}":
            depth -= 1
        elif char > "\x7f":
            raise Invalid("token")


def _object(pairs):
    # Keys arrive decoded, so an escaped spelling of a key counts as the same key.
    value = dict(pairs)
    if len(value) != len(pairs):
        raise Invalid("duplicate key")
    return value


def _refuse(token):
    raise Invalid("number")


def parse(raw):
    """Decode one strict JSON document from bytes. Raise Invalid for anything else."""
    if len(raw) > MAX_BYTES:
        raise Invalid("size")
    try:
        text = raw.decode("utf-8")
        _check_structure(text)
        return json.loads(text, object_pairs_hook=_object, parse_float=_refuse, parse_constant=_refuse)
    except Invalid:
        raise
    except ValueError:
        raise Invalid("json") from None


# ---------------------------------------------------------------- schema

def _fields(value, keys):
    if type(value) is not dict or set(value) != set(keys):
        raise Invalid("fields")


def _whole(value, low, high):
    # bool is a subclass of int, so the exact type is compared.
    if type(value) is not int or not low <= value <= high:
        raise Invalid("integer")


def _list(value, low, high):
    if type(value) is not list or not low <= len(value) <= high:
        raise Invalid("list")


def validate(document):
    """Raise Invalid unless the decoded document matches the schema exactly, down to the last prediction.

    Predictions below the threshold are checked like any other.
    """
    _fields(document, ("version", "threshold", "clips"))
    _whole(document["version"], 1, 1)
    _whole(document["threshold"], 0, 100)
    _list(document["clips"], 1, MAX_CLIPS)
    seen = set()
    for clip in document["clips"]:
        _fields(clip, ("id", "truth", "predictions"))
        if type(clip["id"]) is not str or not CLIP_ID.fullmatch(clip["id"]):
            raise Invalid("id")
        if clip["id"] in seen:
            raise Invalid("repeated id")
        seen.add(clip["id"])
        _list(clip["truth"], 0, MAX_ITEMS)
        for frame in clip["truth"]:
            _whole(frame, 0, FRAMES - 1)
        if len(set(clip["truth"])) != len(clip["truth"]):
            raise Invalid("repeated event")
        _list(clip["predictions"], 0, MAX_ITEMS)
        for prediction in clip["predictions"]:
            _list(prediction, 2, 2)
            _whole(prediction[0], 0, FRAMES - 1)
            _whole(prediction[1], 0, 100)


# ---------------------------------------------------------------- analysis

def count_matches(events, alarms):
    """Return the largest number of one-to-one pairs whose frames differ by at most TOLERANCE.

    Both lists are walked in time order. If the earliest alarm and the earliest event are too far apart, the earlier
    of the two cannot pair with anything later either, so it is dropped. Otherwise they are paired. Every event
    accepts the same distance, so giving the earliest event the earliest alarm it can use never costs a later pair.
    The cost is two sorts and one pass.
    """
    events, alarms = sorted(events), sorted(alarms)
    matches = event = alarm = 0
    while event < len(events) and alarm < len(alarms):
        distance = alarms[alarm] - events[event]
        if distance < -TOLERANCE:
            alarm += 1
        elif distance > TOLERANCE:
            event += 1
        else:
            matches, event, alarm = matches + 1, event + 1, alarm + 1
    return matches


def metrics(tp, fp, fn):
    """Counts with both fractions as unreduced [numerator, denominator] pairs, or None for a zero denominator."""
    return {"tp": tp, "fp": fp, "fn": fn,
            "precision": [tp, tp + fp] if tp + fp else None, "recall": [tp, tp + fn] if tp + fn else None}


def analyze(document):
    """Return the report for a validated document. The document is not changed."""
    rows = []
    for clip in sorted(document["clips"], key=lambda clip: clip["id"]):
        alarms = [frame for frame, score in clip["predictions"] if score >= document["threshold"]]
        tp = count_matches(clip["truth"], alarms)
        rows.append({"id": clip["id"], **metrics(tp, len(alarms) - tp, len(clip["truth"]) - tp)})
    return {"clips": rows, "total": metrics(*(sum(row[key] for row in rows) for key in ("tp", "fp", "fn")))}


def render(value):
    """One line of ASCII JSON with sorted keys and no spaces."""
    return (json.dumps(value, sort_keys=True, separators=(",", ":")) + "\n").encode("ascii")


def respond(raw):
    """Return (exit code, output bytes) for the bytes of one document."""
    try:
        document = parse(raw)
        validate(document)
    except Invalid:
        return 2, render({"error": "INVALID"})
    return 0, render(analyze(document))


# ---------------------------------------------------------------- command

def read_document():
    """Read to end of file, or stop at the first byte over the limit without waiting for the rest."""
    data = b""
    while len(data) <= MAX_BYTES:
        try:
            chunk = os.read(0, MAX_BYTES + 1 - len(data))
        except BlockingIOError:
            select.select([0], [], [])
            continue
        if not chunk:
            break
        data += chunk
    return data


def write_all(data):
    """Write every byte to standard output, waiting when a non-blocking stream is full."""
    while data:
        try:
            sent = os.write(1, data)
        except BlockingIOError:
            select.select([], [1], [])
            continue
        if sent <= 0:
            raise OSError("no progress")
        data = data[sent:]


def main(args):
    try:
        try:
            code, output = (2, render({"error": "USAGE"})) if args else respond(read_document())
        except OSError:
            code, output = 3, render({"error": "IO_ERROR"})
        try:
            write_all(output)
        except OSError:
            # Standard output itself failed. A second message could only land after a partial first one.
            return 3
        return code
    except KeyboardInterrupt:
        return 130


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
