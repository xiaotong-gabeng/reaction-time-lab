"use strict";

const experiment = (() => {
  const shapes = Object.freeze({ circle: "f", square: "j" });
  const limits = Object.freeze({ practicePerShape: 3, recordedPerShape: 12, waitMin: 550, waitMax: 950, timeout: 1600, minimumRt: 100 });
  const columns = ["trial", "condition", "fixation_ms", "expected_key", "response_key", "reaction_ms", "outcome", "correct", "valid_for_rt"];

  function sequence(perShape, rng = Math.random) {
    const trials = Object.keys(shapes).flatMap(shape => Array(perShape).fill(shape));
    for (let index = trials.length - 1; index > 0; index--) {
      const swap = Math.floor(rng() * (index + 1));
      [trials[index], trials[swap]] = [trials[swap], trials[index]];
    }
    return trials;
  }

  function fixationDelay(rng = Math.random) {
    return limits.waitMin + Math.floor(rng() * (limits.waitMax - limits.waitMin + 1));
  }

  function record(number, condition, fixation, key, latency, interrupted = false) {
    const reaction = latency === null ? null : Math.round(latency * 10) / 10;
    const expected = shapes[condition];
    const correct = key === expected;
    const outcome = interrupted ? "interrupted" : key === null ? "timeout" : correct ? "correct" : "incorrect";
    return {
      trial: number,
      condition,
      fixation_ms: fixation,
      expected_key: expected.toUpperCase(),
      response_key: key?.toUpperCase() ?? null,
      reaction_ms: reaction,
      outcome,
      correct: interrupted ? null : Number(correct),
      valid_for_rt: Number(!interrupted && correct && latency >= limits.minimumRt)
    };
  }

  function median(numbers) {
    if (!numbers.length) return null;
    const sorted = numbers.slice().sort((left, right) => left - right);
    const middle = Math.floor(sorted.length / 2);
    return sorted.length % 2 ? sorted[middle] : (sorted[middle - 1] + sorted[middle]) / 2;
  }

  function summarize(records) {
    return Object.keys(shapes).map(shape => {
      const scored = records.filter(row => row.condition === shape && row.outcome !== "interrupted");
      return {
        shape,
        count: scored.length,
        accuracy: scored.length ? scored.reduce((total, row) => total + row.correct, 0) / scored.length : null,
        median: median(scored.filter(row => row.valid_for_rt).map(row => row.reaction_ms))
      };
    });
  }

  function csv(records) {
    // Every emitted field is numeric, a fixed enum, or an empty value.
    const rows = records.map(row => columns.map(column => row[column] ?? "").join(","));
    return [columns.join(","), ...rows].join("\r\n") + "\r\n";
  }

  return { shapes, limits, sequence, fixationDelay, record, summarize, csv };
})();
