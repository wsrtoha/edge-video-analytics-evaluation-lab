# Review history

## v0.1.0 author checks

These are checks by the author side. None is a second-party review.

- The 138 frozen acceptance cases matched on the first run of the program.
- A separate AI agent with a fresh context audited the candidate. It wrote its own matching model and compared 80,000 valid and 20,000 invalid random packets without a difference. It reported no defect in `evaluate.py`.
- The audit found that the demonstration runner ignored a failure of the drawing process and crashed on some malformed scenario files. It also found four imprecise statements in the README and gaps in the tests. The runner and the statements were corrected and the tests extended.
- A mutation spot-check ran 86 deliberate faults before those corrections. The tests stopped 81. Four led to stricter tests of the generated clips. The last one changed nothing, and the redundant line behind it was removed.

On Linux, the tests ran on Python 3.11, 3.12 and 3.13 as root, and on 3.13 as an unprivileged user without network. One test is skipped in the unprivileged run, because that copy is not a Git checkout.

## Scope of this record

These results cover the implementation at handoff. For hosted Linux and Windows results, see the Actions run for the commit you are reviewing.
