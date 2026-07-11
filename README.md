# matchedfork

> **Reproducible causal testing for interventions.** You changed X and Y moved —
> but did X *cause* it, or was it noise or a confound? matchedfork answers with
> **matched siblings**: run treatment and control from an *identical* state and
> the *same* seed, so X is the only difference. Pairing cancels the noise *and*
> the confounds that ride along with the seed — the ones a naive comparison
> mistakes for an effect. Plus sham, dose-response, and knockout→rescue. Pure
> stdlib, deterministic.

```python
from matchedfork import matched_effect, sham_test, dose_response, knockout_rescue

# you supply run(seed, config) -> metric; matchedfork drives the protocols
effect = matched_effect(run, treatment_cfg, control_cfg, seeds=range(100))
effect.significant        # CI on the paired difference excludes zero?
```

## Why matched forking

The trap in causal claims is the **confound**: something that changed alongside X
and is the real driver. If you compare *different* runs — treated over here,
control over there — a variable that correlates with which runs got treated shows
up as a fake "effect." Forking from an identical state with the same seed removes
it by construction: the pair differs only in X, so their difference is X's doing.

The demo makes this concrete on a system where **X does nothing** and the metric
is secretly driven by the seed:

| | reported effect | significant? |
|---|---|---|
| **matched fork** | **0.00** | no — correct, X has no effect |
| naive unmatched comparison | **10.04** | **yes — fooled by the confound** |

Same system, opposite conclusions. That's the whole reason to fork from matched
state.

## The four protocols

On a system where X *does* cause the effect (`matchedfork demo`):

- **Matched effect** — the paired difference is **3.14**, CI `[2.94, 3.33]`,
  significant. Pairing shrinks the noise so the effect stands out.
- **Sham** — an intervention of equal magnitude but no mechanism produces
  **0.00**, so the real effect is *mechanism-specific*, not an artifact of
  "poking the system."
- **Dose-response** — effects `[0.00, 1.57, 3.14, 4.71]` at increasing dose:
  **monotone** (Spearman 1.0). A real cause scales with the dose; a coincidence
  doesn't.
- **Knockout → rescue** — `baseline 13.9 → on 17.1 → knockout 13.9 → rescue 17.1`:
  the effect vanishes when X is removed and returns when restored (necessity +
  sufficiency), the gold-standard causal test.

## Install

```bash
pip install -e .        # pure standard library, no dependencies
matchedfork demo
```

## API

You provide `run(seed, config) -> metric`. matchedfork calls it with the *same*
seed for paired arms.

| Symbol | Purpose |
|---|---|
| `matched_effect(run, treatment, control, seeds, ...)` | Paired effect → `EffectResult(mean_effect, ci_low, ci_high, significant, per_pair)`. |
| `unmatched_effect(run, treatment, control, treat_seeds, control_seeds, ...)` | The naive two-sample comparison — provided so you can watch it get fooled. |
| `sham_test(run, treatment, control, sham, seeds)` | Real vs sham → `ShamResult(.mechanism_specific)`. |
| `dose_response(run, control, dose_configs, doses, seeds)` | `DoseResult(effects, monotone, spearman)`. |
| `knockout_rescue(run, off_config, on_config, seeds)` | `KnockoutResult(baseline, treat, knockout, rescue, toggles)`. |

## Guarantees (each mapped to a test)

- **Detects a real cause; reports ~0 and non-significant when there is none**
  (`MatchedEffect`).
- **Matched forking is correct on a confounded system while the unmatched
  comparison is fooled** (`ConfoundDemonstration`).
- **Sham flags mechanism-specificity** (and flags a non-specific effect when a
  sham reproduces it); **dose-response is monotone**; **knockout→rescue toggles**
  (`Protocols`).

## Limitations

- **You must be able to fork from a matched state with a shared seed.** If your
  system has hidden nondeterminism the seed doesn't control (wall-clock, external
  services, GPU nondeterminism), the pair isn't truly matched and the guarantee
  weakens.
- **Causal *within the worlds you test*.** matchedfork isolates X against the
  seeds and configs you actually run; it can't rule out a confound you never
  varied. Vary the things you're worried about.
- **Significance is a bootstrap CI on the paired mean** — it needs enough matched
  pairs, and like any resampling CI it assumes the pairs are exchangeable.
- **Sham quality is on you.** A sham only certifies mechanism-specificity if it
  genuinely matches the intervention's surface (magnitude, locality, cost).

## License

MIT — see [LICENSE](LICENSE).
