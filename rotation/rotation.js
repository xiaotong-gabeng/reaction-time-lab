"use strict";

const rotationTask = (() => {
  const order = document.querySelector("#session-order");
  let mapping = "same_f";
  function keys() {
    return mapping === "same_f" ? { same: "f", mirror: "j" } : { same: "j", mirror: "f" };
  }
  function updateKeys() {
    mapping = order.valueAsNumber % 2 === 0 ? "same_j" : "same_f";
    document.querySelector("#same-key").textContent = keys().same.toUpperCase();
    document.querySelector("#mirror-key").textContent = keys().mirror.toUpperCase();
  }
  order.addEventListener("input", updateKeys);
  function prepare() {
    if (!order.reportValidity()) return false;
    updateKeys();
    order.disabled = true;
    return true;
  }
  function complete() {
    order.disabled = false;
    order.value = String(Math.min(order.valueAsNumber + 1, Number(order.max)));
    updateKeys();
  }
  const angles = [0, 90, 180];
  const bases = [
    [[0, 0], [0, 1], [0, 2], [1, 2], [2, 2], [1, 3]],
    [[0, 0], [1, 0], [1, 1], [1, 2], [2, 2], [2, 3]],
    [[0, 0], [0, 1], [1, 1], [2, 1], [2, 2], [2, 3]]
  ];
  const limits = Object.freeze({ ...experiment.limits, practicePerShape: 1, recordedPerShape: 4, timeout: 3500 });
  const readyText = "6 practice trials · 24 recorded trials";
  const prompt = "Use the response keys assigned for this session.";
  const filename = "spatial-rotation-trials.csv";
  const columns = [
    "trial", "condition", "angle_deg", "rotation_deg", "reference_deg", "shape_id",
    "fixation_ms", "expected_key", "response_key", "reaction_ms", "outcome", "correct", "valid_for_rt", "key_mapping"
  ];

  function sequence(perCell, rng = Math.random) {
    const trials = [];
    for (const condition of Object.keys(keys())) {
      for (const angle of angles) {
        for (let index = 0; index < perCell; index++) {
          // The four recorded repetitions present all four reference orientations.
          const reference = perCell === 4 ? index * 90 : Math.floor(rng() * 4) * 90;
          trials.push({
            condition,
            angle,
            rotation: angle === 90 && index % 2 ? -90 : angle,
            reference,
            shapeId: (index + Math.floor(rng() * bases.length)) % bases.length
          });
        }
      }
    }
    return experiment.shuffle(trials, rng);
  }

  function transform(points, degrees, mirror = false) {
    const turns = ((degrees / 90) % 4 + 4) % 4;
    const transformed = points.map(([x, y]) => {
      if (mirror) x = -x;
      for (let turn = 0; turn < turns; turn++) [x, y] = [-y, x];
      return [x, y];
    });
    const minX = Math.min(...transformed.map(([x]) => x));
    const minY = Math.min(...transformed.map(([, y]) => y));
    return transformed.map(([x, y]) => [x - minX, y - minY]);
  }

  function grid(points) {
    const node = document.createElement("span");
    node.className = "rotation-grid";
    const width = Math.max(...points.map(([x]) => x)) + 1;
    const height = Math.max(...points.map(([, y]) => y)) + 1;
    node.style.gridTemplate = "repeat(" + height + ", var(--tile)) / repeat(" + width + ", var(--tile))";
    for (const [x, y] of points) {
      const tile = document.createElement("span");
      tile.style.gridArea = (y + 1) + " / " + (x + 1);
      node.append(tile);
    }
    return node;
  }

  function pair(trial) {
    const base = bases[trial.shapeId];
    const left = transform(base, trial.reference);
    // Reflect in the left image's coordinates, then apply the signed rotation.
    const right = transform(left, trial.rotation, trial.condition === "mirror");
    return [left, right];
  }

  function render(trial) {
    const wrapper = document.createElement("div");
    wrapper.className = "rotation-pair";
    wrapper.setAttribute("role", "img");
    wrapper.setAttribute("aria-label", "Two tile patterns to compare");
    const patterns = pair(trial);
    for (const points of patterns) {
      const frame = document.createElement("span");
      frame.className = "rotation-frame";
      frame.append(grid(points));
      wrapper.append(frame);
    }
    return wrapper;
  }

  function record(number, trial, fixation, key, latency, interrupted) {
    return {
      ...experiment.recordResponse(number, trial.condition, keys()[trial.condition], fixation, key, latency, interrupted),
      angle_deg: trial.angle,
      rotation_deg: trial.rotation,
      reference_deg: trial.reference,
      shape_id: trial.shapeId + 1,
      key_mapping: mapping
    };
  }

  function summarize(records) {
    return angles.flatMap(angle => Object.keys(keys()).map(condition => ({
      shape: angle + "° · " + (condition === "same" ? "Same" : "Mirror"),
      ...experiment.measure(records.filter(row => row.angle_deg === angle && row.condition === condition))
    })));
  }

  function csv(records) {
    return experiment.serialize(columns, records);
  }

  return {
    limits, readyText, prompt, filename, sequence, fixationDelay: experiment.fixationDelay,
    render, record, summarize, csv, pair, prepare, complete
  };
})();
