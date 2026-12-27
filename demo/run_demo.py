#!/usr/bin/env python3
"""Run the demonstration scenarios through the real command and compare each answer with the expected one.

Usage:
  python3 -B demo/run_demo.py                     print the Markdown summary
  python3 -B demo/run_demo.py --output NEW_DIR    print it, then write results.json and summary.md into NEW_DIR

Every scenario is one `evaluate.py` process with a packet on standard input. Most packets are literal values. Two come
from examples/shapes.py, which draws the generated clips in its own process. PASS means that the exit code, the exact
output bytes and an empty standard error matched demo/scenarios.json. The expected answers are always literal values,
so exit 2 is the correct result for an invalid packet.

NEW_DIR must not exist, must not use a .. component and must not pass through a symbolic link. The runner creates
it exclusively. After a failed write, or Ctrl-C during the write, it removes the files it created and the directory
if nothing else is in it. A killed process can leave partial output.

Exit: 0 every scenario passed, 1 a scenario failed, 2 bad usage, unreadable scenarios or a failed write,
130 interrupted. Ctrl-C while Python starts or shuts down can end the run with Python's own message and exit code.
"""
import contextlib
import json
import os
import signal
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TIMEOUT_SECONDS = 60
KEYS = {"id", "title", "why", "expect_exit", "expect"}
LIMITS = [
    "Every clip, event and alarm is invented. Nothing here was measured on a camera or a trained detector.",
    "The counts describe these packets only. They say nothing about field accuracy or readiness for use.",
    "An event counts as found when an alarm lies within one frame. The cause of the alarm is not examined.",
]


class Refused(Exception):
    """The output directory cannot be used."""


def encode(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":")).encode("ascii")


def start(script, args, data=None):
    stream = {"stdin": subprocess.DEVNULL} if data is None else {"input": data}
    return subprocess.run([sys.executable, "-B", str(ROOT / script), *args], capture_output=True,
                          timeout=TIMEOUT_SECONDS, **stream)


def stdin_bytes(scenario):
    """A string is sent as it is, which allows malformed text. A packet is sent as JSON or drawn at a threshold."""
    if "drawn_at" in scenario:
        drawing = start("examples/shapes.py", [str(scenario["drawn_at"])])
        if drawing.returncode or drawing.stderr:
            raise ValueError("the drawing process failed")
        return drawing.stdout
    value = scenario["input"]
    return value.encode("ascii") if isinstance(value, str) else encode(value)


def load_scenarios():
    with open(ROOT / "demo" / "scenarios.json", encoding="utf-8") as handle:
        scenarios = json.load(handle)
    # The summary is ASCII, so any other character is refused here instead of failing later.
    json.dumps(scenarios, ensure_ascii=False).encode("ascii")
    if not isinstance(scenarios, list) or not scenarios or not all(map(well_formed, scenarios)):
        raise ValueError("wrong shape")
    return scenarios


def well_formed(scenario):
    return (isinstance(scenario, dict) and set(scenario) in (KEYS | {"input"}, KEYS | {"drawn_at"})
            and all(isinstance(scenario[key], str) for key in ("id", "title", "why"))
            and type(scenario["expect_exit"]) is int)


def run_scenario(scenario):
    result = {key: scenario[key] for key in ("id", "title", "why")}
    result.update({"input": scenario.get("input"), "exit": None, "output": None, "check": "FAIL"})
    try:
        data = stdin_bytes(scenario)
        if "drawn_at" in scenario:
            result["input"] = json.loads(data)
        proc = start("evaluate.py", [], data)
    except (OSError, ValueError, subprocess.TimeoutExpired):
        return result
    result["exit"] = proc.returncode
    try:
        result["output"] = json.loads(proc.stdout)
    except ValueError:
        pass
    if (proc.returncode, proc.stdout, proc.stderr) == (
            scenario["expect_exit"], encode(scenario["expect"]) + b"\n", b""):
        result["check"] = "PASS"
    return result


def ratio(pair):
    return "undefined" if pair is None else "%d of %d" % tuple(pair)


def tables(result):
    report = result["output"]
    if result["check"] != "PASS" or "total" not in report:
        # A wrong answer can have any shape, so it is shown as it came.
        return ["Output: `%s`" % json.dumps(report, sort_keys=True)]
    packet = result["input"]
    if isinstance(packet, str):
        packet = json.loads(packet)
    lines = ["Threshold: %d." % packet["threshold"], "",
             "| Clip | Matches | False alarms | Misses | Precision | Recall |", "|---|---|---|---|---|---|"]
    return lines + ["| %s | %d | %d | %d | %s | %s |" % (
        row.get("id", "total"), row["tp"], row["fp"], row["fn"], ratio(row["precision"]), ratio(row["recall"]))
        for row in report["clips"] + [report["total"]]]


def summary(results):
    passed = sum(r["check"] == "PASS" for r in results)
    lines = ["# Demonstration results", "",
             "Each scenario ran the real command once. PASS means the answer matched the expected one.", ""]
    for r in results:
        lines += ["## %s" % r["title"], "", "Scenario `%s`: exit %s, %s." % (r["id"], r["exit"], r["check"]), ""]
        lines += [r["why"], ""] + tables(r) + [""]
    lines += ["## Totals", "", "Scenarios: %d PASS, %d FAIL." % (passed, len(results) - passed), "", "## Limits", ""]
    return "\n".join(lines + ["- " + text for text in LIMITS]) + "\n"


def check_target(target):
    """Refuse an existing path, a .. component and any symbolic link among the parent directories."""
    if ".." in Path(target).parts:
        raise Refused("the output path must not use ..")
    if os.path.lexists(target):
        raise Refused("the output directory must not exist yet")
    if any(parent.is_symlink() for parent in Path(os.path.abspath(target)).parents):
        raise Refused("the output path must not pass through a symbolic link")


def remove(target, created):
    """Remove the files this run created, then the directory if it is empty. A file put in their place stays."""
    for path, identity in created:
        with contextlib.suppress(OSError):
            if os.path.samestat(os.lstat(path), identity):
                os.unlink(path)
    with contextlib.suppress(OSError):
        os.rmdir(target)


def write_files(target, files, created):
    os.mkdir(target)
    try:
        for name, text in files.items():
            path = os.path.join(target, name)
            with open(path, "x", encoding="ascii", newline="\n") as handle:
                created.append((path, os.lstat(path)))
                handle.write(text)
    except BaseException:
        remove(target, created)
        raise


def publish(target, files):
    """Create target and write every file, or remove what this call created.

    Ctrl-C is held until the write and any cleanup end. Otherwise it could arrive after a file exists but before it
    is recorded, or stop the cleanup halfway.
    """
    check_target(target)
    held, created = [], []
    hold = signal.getsignal(signal.SIGINT) is signal.default_int_handler
    if hold:
        signal.signal(signal.SIGINT, lambda number, frame: held.append(number))
    try:
        write_files(target, files, created)
        if held:
            remove(target, created)
    finally:
        if hold:
            signal.signal(signal.SIGINT, signal.default_int_handler)
    if held:
        raise KeyboardInterrupt


def complain(text):
    """Write one line to standard error. A failure there must not change the exit code."""
    with contextlib.suppress(OSError):
        os.write(2, (text + "\n").encode("ascii"))


def run(args):
    if args and (len(args) != 2 or args[0] != "--output"):
        complain("usage: python3 -B demo/run_demo.py [--output NEW_DIR]")
        return 2
    if args:
        try:
            check_target(args[1])
        except Refused as exc:
            complain(str(exc))
            return 2
        except OSError:
            complain("cannot write the output directory")
            return 2
    try:
        scenarios = load_scenarios()
    except (OSError, ValueError, RecursionError):
        complain("cannot read demo/scenarios.json")
        return 2
    results = [run_scenario(s) for s in scenarios]
    text = summary(results)
    if sys.stdout is None:
        complain("cannot write to standard output")
        return 2
    try:
        sys.stdout.write(text)
        sys.stdout.flush()
    except OSError:
        complain("cannot write to standard output")
        return 2
    if args:
        try:
            publish(args[1], {"results.json": json.dumps(results, indent=2, sort_keys=True) + "\n", "summary.md": text})
        except Refused as exc:
            complain(str(exc))
            return 2
        except OSError:
            complain("cannot write the output directory")
            return 2
    return 0 if all(r["check"] == "PASS" for r in results) else 1


def main(args):
    try:
        return run(args)
    except KeyboardInterrupt:
        return 130


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
