# Spatial rotation plugin for jsPsych 8

This browser plugin adapts the tile-pattern task in Reaction Time Lab into a reusable jsPsych trial. It uses the same three asymmetric patterns. A trial reflects the reference pattern for the mirror condition, then applies the signed rotation. The plugin records the first eligible F or J response and ends after the configured response window.

## Run the example

[Open the online experiment](https://xiaotong-gabeng.github.io/reaction-time-lab/jspsych/example.html). Use a desktop browser and a physical keyboard.

For a local copy, from the repository root, run `python -m http.server 8000`, then open `http://localhost:8000/jspsych/example.html` in a desktop browser. The example loads the bundled jsPsych **8.4.0** runtime and stylesheet from `vendor/`. Once the repository is downloaded, a local server can run the example offline. It uses a physical keyboard, six practice trials and 24 recorded trials. Odd session numbers assign F to same and J to mirror. Even numbers reverse the keys. The assignment stays fixed through both blocks.

Each recorded combination of relation and absolute angle has four trials, covering all four reference orientations. Each relation has two +90° and two −90° trials. The example randomizes trial order and chooses the pattern independently for each trial. Practice uses one trial per combination. The downloaded CSV excludes practice and uses the existing fourteen-column browser schema, so it can be read by `analyze_trials.py`, `analyze_rotation_sessions.py`, and Trial Data Check. Trial records remain in page memory until exported.

## Use a trial in another experiment

Load the jsPsych 8 browser bundle, followed by `spatial-rotation.js`.

```javascript
const experiment = initJsPsych();
experiment.run([{
  type: jsPsychSpatialRotation,
  condition: "same",
  rotation_deg: -90,
  reference_deg: 270,
  shape_id: 1,
  key_mapping: "same_j",
  fixation_ms: 700,
  response_window_ms: 3500
}]);
```

| Parameter | Default | Accepted values |
| --- | --- | --- |
| `condition` | `same` | `same`, `mirror` |
| `rotation_deg` | `90` | `0`, `90`, `-90`, `180` |
| `reference_deg` | `0` | `0`, `90`, `180`, `270` |
| `shape_id` | `1` | `1`, `2`, `3` |
| `key_mapping` | `same_f` | `same_f`, `same_j` |
| `fixation_ms` | `700` | Integer ≥ 0 |
| `response_window_ms` | `3500` | Integer > 0 |
| `prompt` | Empty | Text, with empty text selecting the automatic key instructions |

The plugin validates these parameters before installing its event listeners. Text prompts use `textContent`. A key held across trials is ignored until released. Losing focus or hiding the page during fixation or stimulus presentation ends that trial with an interrupted outcome. jsPsych continues to the next timeline entry, so a supervising experiment should add its own pause or resume procedure when needed.

## Data

Each trial records the condition and stimulus parameters above, `angle_deg` as the absolute turn, the assigned fixation and response window, `expected_key`, `response_key`, `reaction_ms`, `outcome`, `correct`, and `valid_for_rt`. Keys are exported in uppercase. Reaction time starts when the stimulus is installed and the jsPsych keyboard listener begins, and is rounded to 0.1 ms. The 100 ms eligibility decision uses the value before export rounding. The assigned fixation duration can differ from actual elapsed time due to browser scheduling.

| Outcome | Response and time | Correct | Valid for RT |
| --- | --- | --- | --- |
| `correct` | First eligible F or J press and latency | 1 | 1 if latency ≥ 100 ms, otherwise 0 |
| `incorrect` | First eligible F or J press and latency | 0 | 0 |
| `timeout` | Null | 0 | 0 |
| `interrupted` | Null | Null | 0 |

The example adds a one-based `trial` number to recorded trials. General jsPsych exports also include framework fields such as `trial_index`, `time_elapsed`, and `trial_type`. Use the example's CSV exporter when passing results to the existing project tools. Their schema expects fixation values of 550–950 ms and a 3500 ms response window, which the example uses. Custom plugin settings may require adapting those validation rules.

## Verify in a browser

```sh
python -m pip install playwright==1.65.3
python -m playwright install chromium
python jspsych/test_plugin.py
```

Tests execute the real jsPsych 8.4.0 runtime in Chromium and cover reversed mappings, wrong keys, irrelevant keys, timeouts, focus loss, held keys, stimulus rendering, and invalid parameters. GitHub Actions runs these checks on Linux. To use an installed Edge browser locally, set the environment variable `BROWSER_CHANNEL=msedge` before running the tests.

This initial plugin is intended for coursework and pilot workflow development. It uses a small pattern set and browser timing, which should be evaluated for the intended study. The existing [pilot protocol](../rotation/PROTOCOL.md) describes the research question and descriptive analysis rules.

The implementation follows the [jsPsych plugin API](https://www.jspsych.org/v8/developers/plugin-development/). It is maintained in this repository as a portfolio extension.

## Bundled dependency

The `vendor/` directory contains jsPsych 8.4.0 browser JavaScript and CSS from the official npm package. The package archive was checked against its published integrity hash. The upstream MIT license is included as `vendor/LICENSE.txt`.
