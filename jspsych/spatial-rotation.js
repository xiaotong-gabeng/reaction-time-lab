/* Browser plugin for jsPsych 8. Load after the jsPsych browser bundle. */
"use strict";
var jsPsychSpatialRotation = (() => {
  const type = jsPsychModule.ParameterType;
  const bases = [
    [[0, 0], [0, 1], [0, 2], [1, 2], [2, 2], [1, 3]],
    [[0, 0], [1, 0], [1, 1], [1, 2], [2, 2], [2, 3]],
    [[0, 0], [0, 1], [1, 1], [2, 1], [2, 2], [2, 3]]
  ];
  function transform(points, degrees, mirror = false) {
    const turns = ((degrees / 90) % 4 + 4) % 4;
    const result = points.map(([x, y]) => {
      if (mirror) x = -x;
      for (let i = 0; i < turns; i++) [x, y] = [-y, x];
      return [x, y];
    });
    const minX = Math.min(...result.map(([x]) => x));
    const minY = Math.min(...result.map(([, y]) => y));
    return result.map(([x, y]) => [x - minX, y - minY]);
  }
  function grid(points) {
    const frame = document.createElement("div");
    frame.style.cssText = "width:160px;height:180px;display:grid;place-content:center;border:1px solid #aab6c3;border-radius:8px;";
    const pattern = document.createElement("div");
    pattern.style.display = "grid";
    pattern.style.gridTemplate = `repeat(${Math.max(...points.map(p => p[1])) + 1}, 26px) / repeat(${Math.max(...points.map(p => p[0])) + 1}, 26px)`;
    for (const [x, y] of points) {
      const tile = document.createElement("span");
      tile.style.cssText = `grid-area:${y + 1}/${x + 1};background:#245c86;border:1px solid white;`;
      pattern.append(tile);
    }
    frame.append(pattern);
    return frame;
  }
  class SpatialRotation {
    static info = {
      name: "spatial-rotation", version: "0.1.0",
      parameters: {
        condition: { type: type.STRING, default: "same" },
        rotation_deg: { type: type.INT, default: 90 },
        reference_deg: { type: type.INT, default: 0 },
        shape_id: { type: type.INT, default: 1 },
        key_mapping: { type: type.STRING, default: "same_f" },
        fixation_ms: { type: type.INT, default: 700 },
        response_window_ms: { type: type.INT, default: 3500 },
        prompt: { type: type.STRING, default: "" }
      },
      data: {
        condition: { type: type.STRING }, angle_deg: { type: type.INT },
        rotation_deg: { type: type.INT }, reference_deg: { type: type.INT },
        shape_id: { type: type.INT }, key_mapping: { type: type.STRING },
        fixation_ms: { type: type.INT }, response_window_ms: { type: type.INT },
        expected_key: { type: type.STRING }, response_key: { type: type.STRING },
        reaction_ms: { type: type.FLOAT }, outcome: { type: type.STRING },
        correct: { type: type.INT }, valid_for_rt: { type: type.INT }
      }
    };
    constructor(jsPsych) { this.jsPsych = jsPsych; }
    trial(display, trial) {
      const valid = ["same", "mirror"].includes(trial.condition)
        && [0, 90, -90, 180].includes(trial.rotation_deg)
        && [0, 90, 180, 270].includes(trial.reference_deg)
        && [1, 2, 3].includes(trial.shape_id)
        && ["same_f", "same_j"].includes(trial.key_mapping)
        && Number.isInteger(trial.fixation_ms) && trial.fixation_ms >= 0
        && Number.isInteger(trial.response_window_ms) && trial.response_window_ms > 0;
      if (!valid) throw new Error("Invalid spatial-rotation parameters.");
      const sameKey = trial.key_mapping === "same_f" ? "f" : "j";
      const expected = trial.condition === "same" ? sameKey : (sameKey === "f" ? "j" : "f");
      const timers = [];
      let listener = null;
      let settled = false;
      const later = (fn, delay) => timers.push(this.jsPsych.pluginAPI.setTimeout(fn, delay));
      const finish = (outcome, response = null) => {
        if (settled) return;
        settled = true;
        timers.forEach(clearTimeout);
        if (listener !== null) this.jsPsych.pluginAPI.cancelKeyboardResponse(listener);
        window.removeEventListener("blur", interrupted);
        document.removeEventListener("visibilitychange", visibility);
        const rt = response?.rt ?? null;
        const correct = outcome === "interrupted" ? null : Number(outcome === "correct");
        display.replaceChildren();
        this.jsPsych.finishTrial({
          condition: trial.condition, angle_deg: Math.abs(trial.rotation_deg),
          rotation_deg: trial.rotation_deg, reference_deg: trial.reference_deg,
          shape_id: trial.shape_id, key_mapping: trial.key_mapping,
          fixation_ms: trial.fixation_ms, response_window_ms: trial.response_window_ms,
          expected_key: expected.toUpperCase(), response_key: response?.key.toUpperCase() ?? null,
          reaction_ms: rt === null ? null : Math.round(rt * 10) / 10,
          outcome, correct, valid_for_rt: Number(correct === 1 && rt >= 100)
        });
      };
      const interrupted = () => finish("interrupted");
      const visibility = () => { if (document.hidden) interrupted(); };
      window.addEventListener("blur", interrupted);
      document.addEventListener("visibilitychange", visibility);
      display.textContent = "+";
      if (document.hidden) { interrupted(); return; }
      later(() => {
        if (settled) return;
        const left = transform(bases[trial.shape_id - 1], trial.reference_deg);
        const right = transform(left, trial.rotation_deg, trial.condition === "mirror");
        const pair = document.createElement("div");
        pair.dataset.spatialRotation = "stimulus";
        pair.setAttribute("role", "img");
        pair.setAttribute("aria-label", "Two tile patterns to compare");
        pair.style.cssText = "display:flex;flex-wrap:wrap;gap:24px;justify-content:center;";
        pair.append(grid(left), grid(right));
        const prompt = document.createElement("p");
        prompt.textContent = trial.prompt || `Same: ${sameKey.toUpperCase()} · Mirror: ${sameKey === "f" ? "J" : "F"}`;
        display.replaceChildren(pair, prompt);
        listener = this.jsPsych.pluginAPI.getKeyboardResponse({
          callback_function: response => finish(response.key.toLowerCase() === expected ? "correct" : "incorrect", response),
          valid_responses: ["f", "j"], rt_method: "performance", persist: false, allow_held_key: false
        });
        later(() => finish("timeout"), trial.response_window_ms);
      }, trial.fixation_ms);
    }
  }
  return SpatialRotation;
})();
