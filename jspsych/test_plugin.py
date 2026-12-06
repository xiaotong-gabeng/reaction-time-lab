"""Run real jsPsych 8.4.0 in Chromium. Requires Python 3.10+ and Playwright."""
import os
import csv
from collections import Counter
from pathlib import Path
import unittest
from urllib.request import urlopen

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent


class PluginTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with urlopen("https://unpkg.com/jspsych@8.4.0/dist/index.browser.js", timeout=40) as response:
            cls.runtime = response.read().decode()
        cls.playwright = sync_playwright().start()
        options = {"headless": True}
        if os.environ.get("BROWSER_CHANNEL"):
            options["channel"] = os.environ["BROWSER_CHANNEL"]
        cls.browser = cls.playwright.chromium.launch(**options)

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.playwright.stop()

    def setUp(self):
        self.page = self.browser.new_page()
        self.page.set_content('<div id="experiment"></div>')
        self.page.add_script_tag(content=self.runtime)
        self.page.add_script_tag(path=str(ROOT / "spatial-rotation.js"))

    def tearDown(self):
        self.page.close()

    def start(self, trials):
        self.page.evaluate("""specs => {
          window.finished = false;
          window.experiment = initJsPsych({display_element:'experiment',
            on_finish: () => {window.finished = true;}});
          experiment.run(specs.map(spec => ({type:jsPsychSpatialRotation,
            fixation_ms:0, response_window_ms:800, ...spec})));
        }""", trials)

    def stimulus(self):
        self.page.locator('[data-spatial-rotation="stimulus"]').wait_for()

    def results(self):
        self.page.wait_for_function("window.finished === true")
        return self.page.evaluate("experiment.data.get().values()")

    def test_correct_reversed_mapping_and_geometry(self):
        self.start([{"key_mapping": "same_j", "rotation_deg": -90, "reference_deg": 270}])
        self.stimulus()
        self.assertEqual(self.page.locator('[data-spatial-rotation] span').count(), 12)
        self.page.wait_for_timeout(120)
        self.page.keyboard.press("j")
        row = self.results()[0]
        self.assertEqual((row["outcome"], row["expected_key"], row["response_key"], row["angle_deg"]),
                         ("correct", "J", "J", 90))
        self.assertEqual(row["valid_for_rt"], 1)

    def test_wrong_key(self):
        self.start([{"condition": "mirror"}])
        self.stimulus()
        self.page.keyboard.press("f")
        row = self.results()[0]
        self.assertEqual((row["outcome"], row["correct"], row["valid_for_rt"]), ("incorrect", 0, 0))

    def test_unrelated_key_then_timeout(self):
        self.start([{"response_window_ms": 150}])
        self.stimulus()
        self.page.keyboard.press("a")
        row = self.results()[0]
        self.assertEqual((row["outcome"], row["response_key"], row["reaction_ms"]), ("timeout", None, None))

    def test_blur_during_fixation_cancels_future_stimulus(self):
        self.start([{"fixation_ms": 200}])
        self.page.evaluate("window.dispatchEvent(new Event('blur'))")
        row = self.results()[0]
        self.page.wait_for_timeout(250)
        self.assertEqual((row["outcome"], row["correct"]), ("interrupted", None))
        self.assertEqual(self.page.locator('[data-spatial-rotation]').count(), 0)

    def test_blur_during_stimulus(self):
        self.start([{}])
        self.stimulus()
        self.page.evaluate("window.dispatchEvent(new Event('blur'))")
        row = self.results()[0]
        self.assertEqual((row["outcome"], row["reaction_ms"], row["valid_for_rt"]), ("interrupted", None, 0))

    def test_held_key_does_not_answer_following_trial(self):
        self.start([{}, {"response_window_ms": 180}])
        self.stimulus()
        self.page.keyboard.down("f")
        self.page.wait_for_function("experiment.data.get().count() === 1")
        self.stimulus()
        self.page.keyboard.down("f")
        rows = self.results()
        self.page.keyboard.up("f")
        self.assertEqual([row["outcome"] for row in rows], ["correct", "timeout"])

    def test_mirror_cannot_align_by_rotation(self):
        self.start([{"condition": "mirror", "rotation_deg": 0}])
        self.stimulus()
        shapes = self.page.locator('[data-spatial-rotation] > div > div').evaluate_all(
            "nodes => nodes.map(n => Array.from(n.children, t => t.style.gridArea))")
        self.assertNotEqual(sorted(shapes[0]), sorted(shapes[1]))
        self.page.keyboard.press("j")
        self.assertEqual(self.results()[0]["outcome"], "correct")

    def test_invalid_parameters_fail_before_trial_starts(self):
        for parameters in ({"shape_id": 4}, {"rotation_deg": 45}, {"key_mapping": "bad"},
                           {"fixation_ms": -1}, {"response_window_ms": 0}):
            message = self.page.evaluate("""bad => {
              const defaults = Object.fromEntries(Object.entries(jsPsychSpatialRotation.info.parameters)
                .map(([key, value]) => [key, value.default]));
              try {new jsPsychSpatialRotation({}).trial(document.body, {...defaults, ...bad});}
              catch(error) {return error.message;}
            }""", parameters)
            self.assertEqual(message, "Invalid spatial-rotation parameters.")

    def test_complete_example_exports_only_balanced_recorded_trials(self):
        self.page.route("https://unpkg.com/jspsych@8.4.0/dist/index.browser.js",
                        lambda route: route.fulfill(body=self.runtime, content_type="text/javascript"))
        self.page.route("https://unpkg.com/jspsych@8.4.0/css/jspsych.css",
                        lambda route: route.fulfill(body="", content_type="text/css"))
        self.page.goto((ROOT / "example.html").as_uri())
        self.page.locator("#order").fill("2")
        self.page.locator("#start").click()
        for _ in range(30):
            stimulus = self.page.locator('[data-spatial-rotation="stimulus"]')
            stimulus.wait_for()
            self.page.wait_for_timeout(120)
            self.page.keyboard.press("j")
            self.page.wait_for_function(
                "document.querySelectorAll('[data-spatial-rotation]').length === 0")
        self.page.locator("#results").wait_for(state="visible")
        with self.page.expect_download() as download:
            self.page.locator("#download").click()
        with open(download.value.path(), encoding="utf-8", newline="") as file:
            rows = list(csv.DictReader(file))
        self.assertEqual([int(row["trial"]) for row in rows], list(range(1, 25)))
        self.assertEqual({row["key_mapping"] for row in rows}, {"same_j"})
        self.assertEqual(Counter((row["condition"], row["angle_deg"]) for row in rows),
                         Counter({(condition, str(angle)): 4 for condition in ("same", "mirror")
                                  for angle in (0, 90, 180)}))
        self.assertTrue(all(row["expected_key"] == ("J" if row["condition"] == "same" else "F")
                            for row in rows))


if __name__ == "__main__":
    unittest.main(verbosity=2)
