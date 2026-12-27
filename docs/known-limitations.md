# Known limitations

These limits apply to version 0.1.0.

| ID | Limitation |
|---|---|
| L-1 | All data is synthetic. Nothing here was tested against a real camera, detector or site. |
| L-2 | The counts describe one packet. Three events are far too few to estimate how often a detector is wrong. |
| L-3 | A match means that the frames are close. An alarm with an unrelated cause still matches if it falls within one frame of an event. |
| L-4 | The program cannot tell whether an event is missing from the list or was added to it. |
| L-5 | Events have no duration, position or type, and the report shows only counts. It does not say which alarm matched which event. |
| L-6 | The pixel rule is a toy. It measures brightness, so a bright bar looks like an object. A square slower or dimmer than those in the clips can cause an alarm too late to match. |
| L-7 | The generated clips have no camera noise, motion blur, shadows, compression or lost frames. |
| L-8 | The pixel budget counts raw bytes only. Python objects, decoders, models and copies of a frame need more. |
| L-9 | `examples/measure.py` measures one Python process on one machine. It does not show process memory, accelerator memory or the speed of an edge device. |
| L-10 | If standard output fails partway, the reader may hold an incomplete line. The same can happen after Ctrl-C during the write. Exit 3 or 130 is the only reliable sign. |
| L-11 | Python can fail before `evaluate.py` starts, for example when standard input is a directory. Python then prints its own message and exit code. Ctrl-C behaves the same way while Python starts, while it compiles and loads `evaluate.py`, or while it shuts down. The two example programs have the same limit for Ctrl-C. |
| L-12 | Up to 16384 bytes, the program waits until the sender closes the stream. It has no timeout. Byte 16385 is refused at once. If the output pipe is full and nobody reads it, the program waits as well. |
| L-13 | The demonstration runner trusts the parent of its output directory. Another user who can change that parent during the run could redirect the files. |
| L-14 | A killed demonstration run can leave partial output behind. Ctrl-C after the runner's final interrupt check leaves the complete output. While Python starts or shuts down, Ctrl-C can end the runner with Python's own message and exit code. |
