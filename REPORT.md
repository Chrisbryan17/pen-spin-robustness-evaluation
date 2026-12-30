# Pen spinning robustness study: CPU MuJoCo

## Finding

Four-frame smoothing produces a large, replicated improvement in the declared 1.0 N·m per-actuator saturation condition, but not a universal improvement. The force severity sweep shows a sharp failure regime at 0.75 N·m and a near-ceiling regime at 1.25 N·m. Phase feedback is a separate additional-observation controller, not a fair winner under the one-look constraint. No physical robot was used.

## Reproducibility

- Upstream repository: https://github.com/Trinkle23897/beating-neural-nets/tree/bbf62bc062c414a93d293769867ca0a9adfae2ae/unitree
- Scene SHA256: `04d32013c179d2f3272e0d4bb07e473465a25f9193ab30be94ae449903fd22cc` (4,351,182 bytes).
- CPU MuJoCo 3.15.0, NumPy 2.2.6; official 60-second score, 50 Hz control, 200 Hz simulation.
- All candidate selection used only development seeds 0–15. Frozen hashes are in freeze.json. Supplementary force-confirmation and severity sweep were chosen after observing the original force-limited result; policies were not retuned.
- Official evaluator cross-check: four independent seeds, matching pass flags and turns to 0.01.
- Force stress applies the same cap to all 44 actuator outputs, not a verified real motor limit.
- No mechanical return-map contraction certificate or full constrained inverse dynamics controller was evaluated. Feedback is phase-only; control is simulation-only.

## Complete paired results

Numbers are successes / trials. Differences are percentage points versus the original. Confidence intervals are paired bootstrap 95% intervals, with exact McNemar tests in audit_result.json. No multiple-comparison adjustment is made; treat exploratory comparisons as such.

| Bank / condition | Original | Smoothing | Phase feedback | Δ smoothing [95% CI] | Δ feedback [95% CI] |
|---|---:|---:|---:|---:|---:|
| official_cpu_bank / nominal | 111/128 | 114/128 | 113/128 | +2.3 [-3.1, +7.8] | +1.6 [-3.9, +7.0] |
| official_cpu_bank / thick | 113/128 | 114/128 | 111/128 | +0.8 [-3.9, +5.5] | -1.6 [-7.0, +3.9] |
| disturbance_bank / mass25 | 59/64 | 59/64 | 56/64 | +0.0 [-4.7, +4.7] | -4.7 [-10.9, +1.6] |
| disturbance_bank / friction70 | 58/64 | 59/64 | 56/64 | +1.6 [-6.2, +9.4] | -3.1 [-10.9, +4.7] |
| disturbance_bank / tap | 59/64 | 56/64 | 60/64 | -4.7 [-10.9, +1.6] | +1.6 [-4.7, +7.9] |
| disturbance_bank / delay40 | 51/64 | 54/64 | 54/64 | +4.7 [-4.7, +14.1] | +4.7 [-1.6, +10.9] |
| disturbance_bank / limited | 10/64 | 57/64 | 52/64 | +73.4 [+60.9, +84.4] | +65.6 [+53.1, +76.6] |
| replication_bank / nominal | 59/64 | 57/64 | 59/64 | -3.1 [-9.4, +3.1] | +0.0 [-7.8, +7.8] |
| replication_bank / thick | 58/64 | 58/64 | 58/64 | +0.0 [-4.7, +4.7] | +0.0 [-6.2, +6.2] |
| force_confirm_bank / limited | 9/64 | 57/64 | 50/64 | +75.0 [+64.1, +85.9] | +64.1 [+51.6, +76.6] |
| force_sweep_bank / limited_0.75 | 0/32 | 0/32 | 0/32 | +0.0 [+0.0, +0.0] | +0.0 [+0.0, +0.0] |
| force_sweep_bank / limited_1.25 | 29/32 | 30/32 | 29/32 | +3.1 [-6.2, +12.5] | +0.0 [-12.5, +12.5] |

## Development selection

{'baseline': [23, 32], 'clip': [0, 32], 'ramp_2': [24, 32], 'ramp_4': [27, 32], 'ramp_6': [27, 32]}
{'feedback_0.03': [38, 48], 'feedback_0.08': [37, 48], 'feedback_0.15': [39, 48]}

The 176 decoded reference targets ranged from −1.778 to +1.372 rad with maximum adjacent-joint step 1.288 rad. The original target sequence exceeded declared joint ranges on 144 of 1056 target coordinates (repeated 48 ticks × 22). Clipping original commands to joint bounds caused all 32 development runs to fail; this is not evidence of hardware failure, but shows model-dependent reliance on target overrun.

## How to reproduce

Clone the public repository and fetch the exact scene. Place the original eval.py, 365b.py, 365b-thick.py, and hash-verified scene.npz under reference/. Use a private Python 3.12 environment with pip install mujoco==3.15.0 numpy==2.2.6. See protocol.json, freeze.json, confirm_force_protocol.json and force_sweep_protocol.json. Run.py is the exact frozen benchmark source. The official source and model are not redistributed in this evidence archive.

## Interpretation

Smoothing is especially useful under a particular force cap: reducing abrupt demand helps maintain phase when actuator effort saturates. At a more severe cap none of the tested controllers succeeds, establishing a failure boundary rather than universal robustness. The existing phase feedback uses noisy measured orientation after capture and adjusts phase progression; it neither implements the full contact-force allocation derivation nor guarantees recovery under arbitrary disturbances. A distinct subsequent experiment would implement a constrained wrench feedback law and test fresh held-out seeds.

