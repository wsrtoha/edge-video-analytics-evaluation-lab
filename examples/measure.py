#!/usr/bin/env python3
"""Optional measurement of the generated example in this one Python process.

Usage: python3 -B examples/measure.py

One unit of work draws the 64 frames of clip V02 into a list and runs detect on them. The program does this
WARMUP times without measuring, then SAMPLES times with time.perf_counter_ns around each unit. After that it runs one
more unit under tracemalloc, because tracing would slow the timed ones.

It prints one line of JSON. Times are in nanoseconds, memory is in bytes. traced_peak_bytes is the highest total of
Python allocations that tracemalloc saw. It is neither the raw pixel size nor the memory of the whole process. Times
differ from run to run, and the traced peak depends on the Python version. No test or committed file depends on either.

Exit: 0 printed, 2 bad usage, 3 a failed output stream, 130 interrupted.
"""
import os
import sys
import time
import tracemalloc

import shapes

CLIP = "V02"
WARMUP = 3
SAMPLES = 21


def work():
    """The fixed work: draw one clip into memory, then detect."""
    frames = [shapes.draw(CLIP, number) for number in range(shapes.FRAMES)]
    return shapes.detect(frames)


def timings():
    """Nanoseconds for each sample, shortest first."""
    for _ in range(WARMUP):
        work()
    results = []
    for _ in range(SAMPLES):
        begin = time.perf_counter_ns()
        work()
        results.append(time.perf_counter_ns() - begin)
    return sorted(results)


def traced_peak():
    """Peak bytes of Python allocations during one unit of work."""
    tracemalloc.start()
    try:
        work()
        return tracemalloc.get_traced_memory()[1]
    finally:
        tracemalloc.stop()


def main(args):
    if args:
        os.write(2, b"usage: python3 -B examples/measure.py\n")
        return 2
    times = timings()
    shapes.emit({"warmup": WARMUP, "samples": SAMPLES, "min_ns": times[0], "median_ns": times[SAMPLES // 2],
                 "max_ns": times[-1], "raw_pixel_bytes": shapes.raw_bytes(shapes.FRAMES),
                 "traced_peak_bytes": traced_peak()})
    return 0


if __name__ == "__main__":
    sys.exit(shapes.guarded(main, sys.argv[1:]))
