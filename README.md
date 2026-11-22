# Reaction Time Lab

Reaction Time Lab is a browser-based choice reaction time task for a cognitive-science coursework portfolio. Participants identify two shapes with a physical keyboard and see a summary of their own responses. The app runs offline and uses plain HTML, CSS, and JavaScript.

## Run it

Open `index.html` in a desktop browser. Press **F** for a circle and **J** for a square. Finish the practice block, start the recorded block, and use **Download trial CSV** to save the recorded trials. The app requests no participant identifiers and keeps trial records in page memory. Reloading or starting a new session clears them.

## Task design

- The practice block contains three presentations of each shape. The recorded block contains twelve of each shape. The order is shuffled separately for each block.
- Each trial starts with a fixation cross for a randomly selected 550–950 ms interval. The shape then appears for at most 1,600 ms. A short blank interval separates trials.
- The first eligible F or J press settles the trial. A key held from an earlier state cannot register as a new response. If the browser loses focus during fixation or stimulus presentation, that trial is marked interrupted and the session pauses.
- Accuracy is the proportion correct among non-interrupted recorded trials. Timeouts and wrong keys count as non-correct. The median reaction time uses correct responses of at least 100 ms, evaluated before display rounding.

## CSV and reproducible example

`examples/simulated-trials.csv` contains synthetic records that illustrate correct trials, a wrong key, a timeout, an interrupted trial, and a correct response faster than 100 ms.

| Shape | Scored trials | Accuracy | Median correct RT |
| --- | ---: | ---: | ---: |
| Circle | 12 | 83.3% | 319.0 ms |
| Square | 11 | 100.0% | 334.0 ms |

The CSV includes trial number, shape condition, assigned fixation delay, expected and observed keys, reaction time in milliseconds, outcome, correctness, and an indicator for inclusion in the reaction-time summary. Missing values are blank. Practice data is excluded. The fixation column represents the assigned delay, while browser scheduling can lengthen the actual interval.

## Interpretation

The demo compares responses within one session. The key mapping is fixed, so shape, key, and hand can be confounded. A comparative study could counterbalance mappings, standardize equipment, and prespecify exclusions. Browser, display, and keyboard timing can affect measurements. Use this demonstration for practice or synthetic data.

The task structure was informed by the [jsPsych simple reaction time tutorial](https://www.jspsych.org/v8/tutorials/rt-task/). The implementation uses browser-native timing and events.
