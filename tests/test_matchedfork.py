"""matchedfork tests: the protocols, the confound demonstration, scenarios."""

import os
import random
import subprocess
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from matchedfork import (  # noqa: E402
    dose_response, knockout_rescue, matched_effect, sham_test, unmatched_effect,
)
from matchedfork import validate  # noqa: E402
from matchedfork.validate import causal_run, confounded_run, TREAT, CONTROL, SHAM

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class MatchedEffect(unittest.TestCase):
    def test_detects_real_effect(self):
        r = matched_effect(causal_run, TREAT, CONTROL, range(80))
        self.assertTrue(r.significant)
        self.assertAlmostEqual(r.mean_effect, 3.0, delta=1.0)

    def test_no_effect_not_significant(self):
        # treatment == control config -> exactly zero paired difference
        r = matched_effect(causal_run, CONTROL, CONTROL, range(80))
        self.assertFalse(r.significant)
        self.assertAlmostEqual(r.mean_effect, 0.0, places=9)

    def test_pairing_cancels_shared_variance(self):
        # per-pair diffs equal 3*het; their spread is small vs the baseline spread
        r = matched_effect(causal_run, TREAT, CONTROL, range(120))
        self.assertEqual(r.n, 120)
        self.assertTrue(all(d > 0 for d in r.per_pair))    # real positive effect each pair


class ConfoundDemonstration(unittest.TestCase):
    def test_matched_correct_unmatched_fooled(self):
        seeds = range(80)
        m = matched_effect(confounded_run, TREAT, CONTROL, seeds)
        self.assertFalse(m.significant)                    # correct: no causal effect
        self.assertAlmostEqual(m.mean_effect, 0.0, places=9)
        u = unmatched_effect(confounded_run, TREAT, CONTROL,
                             range(100, 160), range(0, 60))
        self.assertTrue(u.significant)                     # fooled by the seed confound
        self.assertGreater(u.mean_effect, 2.0)


class Protocols(unittest.TestCase):
    def test_sham_is_mechanism_specific(self):
        s = sham_test(causal_run, TREAT, CONTROL, SHAM, range(80))
        self.assertTrue(s.mechanism_specific)
        self.assertAlmostEqual(s.sham.mean_effect, 0.0, places=9)

    def test_dose_response_monotone(self):
        doses = [0.0, 0.5, 1.0, 1.5]
        dr = dose_response(causal_run, CONTROL,
                           [{"dose": d, "knob": "real"} for d in doses], doses, range(80))
        self.assertTrue(dr.monotone)
        self.assertGreater(dr.spearman, 0.9)

    def test_knockout_rescue_toggles(self):
        kr = knockout_rescue(causal_run, CONTROL, TREAT, range(80))
        self.assertTrue(kr.toggles)
        self.assertAlmostEqual(kr.baseline, kr.knockout, places=6)
        self.assertAlmostEqual(kr.treat, kr.rescue, places=6)

    def test_sham_flags_non_specific_effect(self):
        # a system where BOTH knobs move the metric -> not mechanism specific
        def leaky(seed, cfg):
            r = random.Random(seed)
            base = r.gauss(10, 2)
            return base + 3.0 * cfg.get("dose", 0.0)       # dose acts regardless of knob
        s = sham_test(leaky, TREAT, CONTROL, SHAM, range(60))
        self.assertFalse(s.mechanism_specific)             # sham reproduces the effect


class Scenarios(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r = validate.run_scenarios()

    def test_all_pass(self):
        self.assertTrue(self.r["all_pass"], self.r["controls"])


class Cli(unittest.TestCase):
    def _run(self, args):
        env = dict(os.environ)
        env["PYTHONPATH"] = REPO + os.pathsep + env.get("PYTHONPATH", "")
        return subprocess.run([sys.executable, "-m", "matchedfork"] + args,
                              cwd=REPO, env=env, capture_output=True, text=True)

    def test_demo(self):
        r = self._run(["demo"])
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("ALL CONTROLS PASS", r.stdout)

    def test_help(self):
        r = self._run([])
        self.assertEqual(r.returncode, 0)
        self.assertIn("matchedfork", r.stdout)


if __name__ == "__main__":
    unittest.main(verbosity=2)
