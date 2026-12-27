#!/usr/bin/env python3
"""Four generated clips of moving squares, scored by a simple pixel rule.

Usage: python3 -B examples/shapes.py THRESHOLD | python3 -B evaluate.py

Prints one packet for evaluate.py. THRESHOLD is a whole number from 0 to 100. It is copied into the packet and
changes nothing else, so every threshold sees the same predictions.

Each clip has 64 grayscale frames of 32 by 24 pixels, one byte per pixel, drawn in memory. An event is the first
frame in which a square touches the watched region. planned_events works that out from the planned motion and never
looks at a pixel. detect works only on pixels and never looks at the plan.

Exit: 0 printed, 2 bad usage, 3 a failed output stream, 130 interrupted.
"""
import json
import os
import re
import sys

WIDTH, HEIGHT, FRAMES = 32, 24, 64
SIDE = 8
# The watched region is 8 by 8 pixels.
LEFT, RIGHT = 20, 28
TOP, BOTTOM = 8, 16
WHITE = 255
ALARM_FLOOR = 10
BUDGET_BYTES = 8192

# Squares enter from the left edge: (frame before the first visible one, columns per frame, top row, brightness).
SQUARES = {
    "V01": [],
    "V02": [(1, 2, 8, 255), (25, 1, 8, 140)],
    "V03": [(3, 2, 8, 230)],
    "V04": [(5, 2, 0, 255)],
}
# A bright vertical bar, like a reflection: (first frame, last frame, first column, last column). It is no event.
BARS = {"V03": (40, 43, 21, 25)}
# A faint checkerboard behind everything else.
NOISE = {"V04": 20}


def raw_bytes(frames):
    """Pixel bytes for this many frames. Python's own object overhead comes on top."""
    return WIDTH * HEIGHT * frames


def draw(clip, frame):
    """Return one frame as WIDTH * HEIGHT bytes, row by row."""
    noise = NOISE.get(clip, 0)
    pixels = bytearray(noise * ((x + y) % 2) for y in range(HEIGHT) for x in range(WIDTH))

    def fill(left, right, top, bottom, brightness):
        left, right = max(left, 0), min(right, WIDTH)
        if left < right:
            for y in range(top, bottom):
                pixels[y * WIDTH + left:y * WIDTH + right] = bytes([brightness]) * (right - left)

    if clip in BARS:
        first, last, left, right = BARS[clip]
        if first <= frame <= last:
            fill(left, right + 1, 0, HEIGHT, WHITE)
    for start, speed, top, brightness in SQUARES[clip]:
        edge = speed * (frame - start)
        fill(edge - SIDE, edge, top, top + SIDE, brightness)
    return bytes(pixels)


def planned_events(clip):
    """Frames in which a square first touches the region, from the motion alone."""
    events = []
    for start, speed, top, _ in SQUARES[clip]:
        # This holds up to 8 columns per frame. A much faster square could jump over the region between two frames.
        # The right edge stands at speed * (frame - start) and has to pass the column before the region.
        frame = start + LEFT // speed + 1
        if top < BOTTOM and top + SIDE > TOP and frame < FRAMES:
            events.append(frame)
    return events


def score(pixels):
    """Average brightness of the region as a whole percentage of white, rounded down."""
    total = sum(sum(pixels[y * WIDTH + LEFT:y * WIDTH + RIGHT]) for y in range(TOP, BOTTOM))
    return total * 100 // (WHITE * (RIGHT - LEFT) * (BOTTOM - TOP))


def detect(frames):
    """Return [frame, confidence] pairs, one for each run of frames that score at least ALARM_FLOOR.

    The alarm carries the first frame of the run. Its confidence is the highest score in the run, which is known only
    when the run has ended. This is an offline rule and could not raise a live alarm on that first frame.
    """
    alarms, running = [], False
    for number, pixels in enumerate(frames):
        value = score(pixels)
        if value < ALARM_FLOOR:
            running = False
        elif running:
            alarms[-1][1] = max(alarms[-1][1], value)
        else:
            alarms.append([number, value])
            running = True
    return alarms


def packet(threshold):
    """The complete document for evaluate.py."""
    return {"version": 1, "threshold": threshold, "clips": [
        {"id": clip, "truth": planned_events(clip), "predictions": detect(draw(clip, n) for n in range(FRAMES))}
        for clip in SQUARES]}


def emit(value):
    """Write one line of JSON to standard output. Raise OSError if that fails."""
    data = (json.dumps(value) + "\n").encode("ascii")
    while data:
        data = data[os.write(1, data):]


def main(args):
    if len(args) != 1 or not re.fullmatch(r"[0-9]{1,3}", args[0]) or int(args[0]) > 100:
        os.write(2, b"usage: python3 -B examples/shapes.py THRESHOLD\n")
        return 2
    emit(packet(int(args[0])))
    return 0


def guarded(run, args):
    """Turn a failed output stream and Ctrl-C into exit codes."""
    try:
        return run(args)
    except OSError:
        return 3
    except KeyboardInterrupt:
        return 130


if __name__ == "__main__":
    sys.exit(guarded(main, sys.argv[1:]))
