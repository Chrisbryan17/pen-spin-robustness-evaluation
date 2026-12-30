# Pen spinning, with smoother control

**Independent CPU MuJoCo robustness evaluation of a 365-byte, one-look pen-spinning policy.**

Christopher Bryan · December 2026

Jiayi Weng's [original benchmark](https://github.com/Trinkle23897/beating-neural-nets/tree/bbf62bc062c414a93d293769867ca0a9adfae2ae/unitree) catches a dropped pen and repeats eight poses. Here, four-frame smoothstep transitions interpolate between the *same* poses without additional observations, and are compared against the original controller on matched randomized CPU simulation trials.

## Main result

With an **artificial 1.0 N·m per-actuator force cap**, smoothing substantially improves the pass rate on two disjoint matched banks:

| Frozen condition | Original | Four-frame smoothing | Phase feedback |
|---|---:|---:|---:|
| Discovery (64 drops each) | 10/64 | 57/64 | 52/64 |
| Confirmation (64 fresh drops each) | 9/64 | 57/64 | 50/64 |
| **Combined descriptive result** | **19/128 (14.8%)** | **114/128 (89.1%)** | **102/128 (79.7%)** |

The cap was part of the initial held-out disturbance bank. The confirmation was run after discovering the large effect; the candidate was not retuned. A subsequent force-sensitivity sweep found **zero successes for all three controllers at 0.75 N·m**, and high success rates for all three at 1.25 N·m. This is not a universal improvement: the nominal, thicker-pen, altered mass/friction, impulse and delay comparisons do not establish a consistent overall advantage. In total, **2,496 held-out, confirmatory and exploratory-severity simulation executions** are recorded, plus separate development trials.

The one-look smoothing comparison and the phase-feedback variant are distinct: the latter reads the pen axis after the initial observation and is not a one-look controller. The cap is a simulator intervention on all 44 actuator outputs, **not a measured physical actuator rating**. No hardware was used; no physical-transfer, new world-model, optimality or general robustness claim is made.

See [full report](REPORT.md), [frozen method selection](freeze.json), [evaluation protocol](protocol.json), [confirmatory protocol](confirm_force_protocol.json), [severity sweep](force_sweep_protocol.json), [paired audit](audit_result.json) and the five complete bank JSONL files. Exact original hashes are in [SHA256SUMS](SHA256SUMS).

## Reproduce

The reference policy and compiled scene are fetched separately from the original authors. The following commands assume Bash, Git LFS, Python 3.12, and that the current directory is this repository. This release deliberately excludes the original source files and model.

```sh
GIT_LFS_SKIP_SMUDGE=1 git clone https://github.com/Trinkle23897/beating-neural-nets.git ../pen-spin-reference
git -C ../pen-spin-reference checkout bbf62bc062c414a93d293769867ca0a9adfae2ae
git -C ../pen-spin-reference lfs pull -I unitree/scene.npz
python3.12 prepare_reference.py ../pen-spin-reference
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
sha256sum -c SHA256SUMS
python audit.py > reproduced-audit.json
```

`audit.py` verifies the candidate freeze and every paired trial ID, reconstructs the pass rates, Wilson intervals, paired bootstrap intervals and exact McNemar p-values, and writes `audit_result.json`. A separate offline verification command is available without the simulator references:

```sh
python verify_evidence.py
```

To rerun the simulations without overwriting the published raw logs:

```sh
mkdir -p reproduced
python run.py --modes baseline ramp_4 feedback_0.15 --conditions nominal thick --seed 845230 --count 128 --workers 8 --out reproduced/official_cpu_bank.jsonl
python run.py --modes baseline ramp_4 feedback_0.15 --conditions mass25 friction70 tap delay40 limited --seed 902100 --count 64 --workers 8 --out reproduced/disturbance_bank.jsonl
python run.py --modes baseline ramp_4 feedback_0.15 --conditions nominal thick --seed 902100 --count 64 --workers 8 --out reproduced/replication_bank.jsonl
python run.py --modes baseline ramp_4 feedback_0.15 --conditions limited --seed 910000 --count 64 --workers 8 --out reproduced/force_confirm_bank.jsonl
python force_sweep.py --modes baseline ramp_4 feedback_0.15 --conditions limited_0.75 limited_1.25 --seed 920000 --count 32 --workers 8 --out reproduced/force_sweep_bank.jsonl
```

Every successful trial must keep the pen off the floor for 60 simulated seconds, make contact and accumulate at least 10 effective net turns, without solver warnings. CPU and contact differences can affect individual successes; archived raw results describe the actual run, not a guarantee of identical scores on every machine. All candidate selection used only development seeds 0–15. Eight-worker simulation is optional; reduce it according to available cores.

## Optional paired replay rendering

The [visualization script](showcase/render_pair.py) reproduces two illustrative pairs at the 1 N·m simulated cap: the lowest baseline-failure/smoothing-pass seed in each frozen bank (early confirmation seed 910002 and late disturbance seed 902100). These are deliberately selected examples, not randomly sampled evidence of the aggregate success rate. Before rendering, the script checks matching initial conditions and exact scores, verdicts, ticks and failure reasons against the frozen trial records.

After preparing the pinned reference files and activating the environment above, install Pillow, FFmpeg (with libx264), the DejaVu Sans fonts, and an EGL-capable MuJoCo rendering environment (the native script uses standard Linux DejaVu font paths). From the repository root:

```sh
python -m pip install Pillow
MUJOCO_GL=egl python showcase/render_pair.py early
MUJOCO_GL=egl python showcase/render_pair.py late
```

The generated MP4 files are silent, simulation-only and saved under `showcase/`. Speed changes are labeled; the failed baseline freezes at floor contact, and both panels use a synchronized camera. The colors and camera are visual changes only. The [early](showcase/early-replay-receipt.json) and [late](showcase/late-replay-receipt.json) replay receipts record the exact original rendering checks; physical-robot footage is not implied. Machine-dependent contact differences can cause the strict equality assertions to fail, in which case the script deliberately refuses to render a purported exact replay.

## License and provenance

Source-available for noncommercial evaluation only; not OSI-approved open source. See [LICENSE](LICENSE) and [NOTICE.md](NOTICE.md). Third-party materials remain under their own licenses. Independent work, not an upstream endorsement.
