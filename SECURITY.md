# Security

## What a run can do

One run of `evaluate.py` reads at most 16385 bytes from standard input and writes one line to standard output. It opens no other file for data, starts no process and uses no network. It reads nothing about the machine it runs on. The rules ignore the clock and the environment. Tests check this with a Python audit hook and a review of the source.

`examples/shapes.py` draws frames in memory and prints one packet. `examples/measure.py` also reads a timer and Python's own allocation counter. Neither writes a file or looks up the name or hardware of the machine.

`demo/run_demo.py` starts `evaluate.py` and `examples/shapes.py` as child processes. With `--output` it also creates one new directory with two files. The parent of that directory must be one that no hostile user can change during the run.

## Untrusted input

- Input is treated as hostile text. Size and nesting are bounded before the JSON decoder runs.
- Any malformed byte, duplicate key, wrong type or value out of range rejects the whole document.
- Error messages are fixed strings. Input never reaches an error message.
- A valid report holds only clip ids, integers and `null`, so it cannot carry free text.

The Python interpreter and the checkout are trusted. A changed `evaluate.py` or a hostile interpreter is out of scope.

## The trust boundary of a report

Validation checks the form of a packet, not its truth. Anyone who can edit it can drop an event or an alarm and improve the score. Protect the events, the predictions and their history outside this program.

## Reporting a problem

Open an issue in this repository. Use invented packets like those in `examples/`. Please leave out real footage, camera names, locations, people, credentials and logs.
