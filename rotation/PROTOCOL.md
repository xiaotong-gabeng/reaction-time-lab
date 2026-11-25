# Spatial rotation pilot protocol

## Research question

Do correct same-pattern judgments take longer at 90° or 180° than at 0° within the same session? A positive difference is the expected direction. Analyze mirror trials separately because their angle is the programmed turn after reflection.

## Session procedure

1. Use a desktop browser and a physical keyboard. Keep the browser and device setup consistent across sessions where possible.
2. Assign unique session numbers in advance. Alternate the response mapping by session number, beginning with an odd and an even assignment before expanding the set. Keep one recorded session per participant if the unit of analysis will be a participant.
3. Ask the participant to judge whether the right pattern can match the left pattern through rotation alone. Have them complete the six practice trials using the displayed key assignment before starting the 24 recorded trials.
4. Save the trial export after the recorded block and check its `key_mapping` field against the assignment. Use a session code in the filename. The export contains trial events and excludes practice trials.

## Analysis decisions

- Use same-pattern trials for the primary descriptive comparisons at 90° and 180° against the session's own 0° result. Compute a median reaction time per condition, subtract the baseline within each eligible session, then report the median of the session-level differences.
- Use correct responses that meet the browser's 100 ms eligibility rule. Require at least two usable trials in both conditions for a comparison. Exclude interrupted trials from the accuracy denominator and report timeouts and wrong keys as non-correct scored trials.
- Report the number of eligible and total sessions with every comparison. Repeat the analysis at 100 and 150 ms, each with minima of two, three, and four eligible trials per condition. A change can reflect different retained sessions as well as different trial medians.
- Inspect mirror conditions as descriptive secondary outputs. With four recorded trials per condition and only three base patterns, the task is suited to a pilot of the workflow. Keyboard latency, browser scheduling, and pattern choice may affect measurements.

The bundled examples are synthetic. Before collecting data from people for research, agree on recruitment, consent, data storage, and review requirements with the supervising institution.
