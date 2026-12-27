# Rules and assumptions

The limits and shapes are invented for this lab. They come from no product, standard or camera.

| Limit | Value |
|---|---|
| Largest distance between an alarm and its event, in frames | 1 |
| Frames per clip | 64 |
| Clips per packet | 4 |
| Events per clip | 32 |
| Predictions per clip | 32 |

## Assumptions about a packet

- Events and alarms of a clip use the same frame numbers. The program cannot see an offset between two clocks.
- An event is a single frame. It has no duration and no place in the picture.
- The list of events is complete and correct. An event that nobody listed turns a good alarm into a false one.
- Scores can be compared within a packet. The program does not know how they were made.

## Why every alarm counts

A person who gets three alarms for one event has to look three times. The lab therefore counts the two repeats as false alarms. A project that merges repeats before it notifies anyone should merge them before scoring as well.

## Why the largest number of pairs

Pairing by confidence or by distance can leave an event without a partner although another choice would serve both. The result would then depend on the pairing rule as well as on the alarms. The maximum follows from the frames of the events and the kept alarms alone.

## Why undefined is not zero

With no alarms there is nothing to be precise about. Reporting 0 would look like a detector that is always wrong, and reporting 1 like a perfect one.

## Why the generated events come from the plan

If the events came from the same pixel rule as the alarms, the score would compare the rule with itself. The plan gives the frame in which a square reaches the region even when it is too dim for the rule. In V02 the dim square arrives at frame 46 with a score of 6. The rule notices it one frame later, at 13.

## Why the alarm uses the highest score of its run

The first frame shows only the edge of a square and scores low. The highest score describes the whole square, but it is known only when the run is over. This suits scoring after the fact. A live system would have to alert later or with a lower score.
