"use strict";

const stage = document.querySelector("#stage");
const content = document.querySelector("#stage-content");
const statusLabel = document.querySelector("#status");
const stageDescription = document.querySelector("#stage-description");
const progress = document.querySelector("#progress");
const primary = document.querySelector("#primary");
const results = document.querySelector("#results");
const summary = document.querySelector("#summary");
const resultDetail = document.querySelector("#result-detail");
const download = document.querySelector("#download");
const task = document.body.dataset.task === "rotation" ? rotationTask : experiment;
const { limits } = task;
const { shapes } = experiment;

let phase = "ready";
let block = [];
let index = 0;
let records = [];
let currentFixation = 0;
let onset = 0;
let state = "idle";
let timer = null;
let frame = null;
const heldKeys = new Set();

function showStage(kind, label = "") {
  const isPair = typeof kind === "object";
  stage.classList.toggle("is-stimulus", isPair || kind in shapes);
  if (isPair) {
    content.replaceChildren(task.render(kind));
    return;
  }
  const node = document.createElement(kind === "message" ? "p" : "span");
  if (kind in shapes) {
    node.className = "shape " + kind;
    node.setAttribute("role", "img");
    node.setAttribute("aria-label", kind);
  } else if (kind === "fixation") {
    node.className = "cross";
    node.textContent = "+";
    node.setAttribute("aria-hidden", "true");
  } else if (kind === "message") {
    node.textContent = label;
  }
  content.replaceChildren(node);
}

function clearScheduledWork() {
  window.clearTimeout(timer);
  window.cancelAnimationFrame(frame);
  timer = null;
  frame = null;
}

function setButton(label, action) {
  primary.textContent = label;
  primary.hidden = false;
  primary.onclick = action;
  primary.focus();
}

function startBlock(kind) {
  if (kind === "practice" && task.prepare && !task.prepare()) return;
  phase = kind;
  index = 0;
  block = task.sequence(kind === "practice" ? limits.practicePerShape : limits.recordedPerShape);
  statusLabel.textContent = kind === "practice" ? "Practice" : "Recording";
  stageDescription.textContent = kind === "practice" ? "Practice responses stay out of the results." : task.prompt;
  primary.hidden = true;
  stage.focus();
  nextTrial();
}

function nextTrial() {
  if (index === block.length) {
    if (phase === "practice") {
      phase = "between";
      state = "idle";
      statusLabel.textContent = "Practice complete";
      stageDescription.textContent = "The next block records your responses.";
      progress.textContent = block.length + " practice trials completed";
      showStage("message", "Ready for the recorded block");
      setButton("Start recorded trials", () => startBlock("recorded"));
    } else {
      finish();
    }
    return;
  }

  progress.textContent = (phase === "practice" ? "Practice" : "Recorded") + " trial " + (index + 1) + " of " + block.length;
  state = "fixation";
  currentFixation = task.fixationDelay();
  showStage("fixation");
  timer = window.setTimeout(() => {
    frame = window.requestAnimationFrame(() => {
      if (state !== "fixation") return;
      showStage(block[index]);
      onset = performance.now();
      state = "stimulus";
      timer = window.setTimeout(() => finishTrial(null, null), limits.timeout);
    });
  }, currentFixation);
}

function saveTrial(key, reaction, interrupted) {
  if (phase === "recorded") {
    records.push(task.record(index + 1, block[index], currentFixation, key, reaction, interrupted));
  }
  index += 1;
}

function finishTrial(key, reaction) {
  if (state !== "stimulus") return;
  clearScheduledWork();
  saveTrial(key, reaction, false);
  state = "gap";
  showStage("blank");
  timer = window.setTimeout(nextTrial, 220);
}

function pause() {
  heldKeys.clear();
  if (!["fixation", "stimulus", "gap"].includes(state)) return;
  clearScheduledWork();
  if (state === "fixation" || state === "stimulus") {
    saveTrial(null, null, true);
  }
  state = "paused";
  stageDescription.textContent = "The window lost focus. Resume when you are ready.";
  showStage("message", "Session paused");
  setButton("Resume trials", () => {
    if (document.hidden || !document.hasFocus()) return;
    stageDescription.textContent = phase === "practice" ? "Practice responses stay out of the results." : task.prompt;
    primary.hidden = true;
    stage.focus();
    nextTrial();
  });
}

function finish() {
  state = "idle";
  phase = "done";
  statusLabel.textContent = "Finished";
  stageDescription.textContent = "Your recorded trials are complete.";
  progress.textContent = records.length + " recorded trials";
  showStage("message", "Experiment complete");

  const interrupted = records.filter(row => row.outcome === "interrupted").length;
  resultDetail.textContent = records.length + " recorded · " + interrupted + " interrupted";
  summary.replaceChildren();
  for (const values of task.summarize(records)) {
    const row = document.createElement("tr");
    const heading = document.createElement("th");
    heading.scope = "row";
    heading.textContent = values.shape[0].toUpperCase() + values.shape.slice(1);
    row.append(heading);
    const cells = [
      values.count,
      values.accuracy === null ? "—" : (values.accuracy * 100).toFixed(1) + "%",
      values.median === null ? "—" : values.median.toFixed(1) + " ms"
    ];
    for (const value of cells) {
      const cell = document.createElement("td");
      cell.textContent = value;
      row.append(cell);
    }
    summary.append(row);
  }
  results.hidden = false;
  setButton("Start a new session", reset);
  document.querySelector("#results-title").focus();
}

function reset() {
  task.complete?.();
  records = [];
  results.hidden = true;
  phase = "ready";
  statusLabel.textContent = "Ready";
  stageDescription.textContent = "Read the key guide before starting.";
  progress.textContent = task.readyText;
  showStage("message", "Ready when you are");
  setButton("Start practice", () => startBlock("practice"));
}

const example = document.querySelector("#rotation-example");
if (example) {
  example.append(task.render({ condition: "same", rotation: 90, reference: 0, shapeId: 0 }));
}
primary.onclick = () => startBlock("practice");
window.addEventListener("keydown", event => {
  const key = event.key.toLowerCase();
  if (!["f", "j"].includes(key) || event.altKey || event.ctrlKey || event.metaKey || event.isComposing) return;
  if (event.repeat || heldKeys.has(key)) return;
  heldKeys.add(key);
  if (state !== "stimulus") return;
  event.preventDefault();
  const elapsed = performance.now() - onset;
  if (elapsed >= limits.timeout) {
    finishTrial(null, null);
  } else {
    finishTrial(key, elapsed);
  }
});
window.addEventListener("keyup", event => heldKeys.delete(event.key.toLowerCase()));
window.addEventListener("blur", pause);
document.addEventListener("visibilitychange", () => {
  if (document.hidden) pause();
});

download.addEventListener("click", () => {
  const url = URL.createObjectURL(new Blob([task.csv(records)], { type: "text/csv;charset=utf-8" }));
  const link = document.createElement("a");
  link.href = url;
  link.download = task.filename;
  link.click();
  window.setTimeout(() => URL.revokeObjectURL(url), 1000);
});
