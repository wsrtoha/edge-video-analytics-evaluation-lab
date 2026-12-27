"""Shared helpers: the module under test, small document builders and a runner for the real command."""
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EVALUATE = ROOT / "evaluate.py"


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


evaluate = load("evaluate_under_test", EVALUATE)
INVALID = b'{"error":"INVALID"}\n'
USAGE = b'{"error":"USAGE"}\n'
IO_ERROR = b'{"error":"IO_ERROR"}\n'


def clip(truth=(), predictions=(), name="V01"):
    return {"id": name, "truth": list(truth), "predictions": [list(pair) for pair in predictions]}


def packet(*clips, **changes):
    """A valid packet. Without arguments it holds one clip with one event and one alarm that match."""
    value = {"version": 1, "threshold": 50, "clips": list(clips) or [clip([5], [(6, 80)])]}
    value.update(changes)
    return value


def encode(value):
    return json.dumps(value).encode("utf-8")


def report(value):
    """The report for a packet that must be valid."""
    evaluate.validate(value)
    return evaluate.analyze(value)


def counts(truth, predictions, threshold=50):
    """Matches, unmatched alarms and unmatched events of one clip."""
    total = report(packet(clip(truth, predictions), threshold=threshold))["total"]
    return total["tp"], total["fp"], total["fn"]


def run_cli(data=b"", args=(), **options):
    proc = subprocess.run([sys.executable, "-B", str(EVALUATE), *args], input=data, capture_output=True, timeout=60,
                          **options)
    return proc.returncode, proc.stdout, proc.stderr
