# Attribution and scope

Copyright (c) 2026 Christopher Bryan, to the extent of his rights in the original contributions. The evaluation-only license in LICENSE covers only the original contributions in this repository: the independently authored test harness and audit scripts, protocol and report documents, helper scripts, and the original experimental results. It does not claim ownership of mathematical expressions, unprotectable facts, third-party code, technical concepts, simulator assets, or any third-party intellectual property.

## Upstream benchmark

The eight-pose, 365-byte one-look pen-spinning policy and reference evaluation are from **Jiayi Weng (Trinkle23897)**, [Beating Neural Nets](https://github.com/Trinkle23897/beating-neural-nets/tree/bbf62bc062c414a93d293769867ca0a9adfae2ae/unitree), pinned commit `bbf62bc062c414a93d293769867ca0a9adfae2ae`.

The reference scene uses the hand and pen from [Unitree Robotics' pen-spinning project](https://github.com/unitreerobotics/unitree_dex5s_pen_spin/tree/c94e1e8496f743f469d14475475166b14923747c). The reference repository supplies [pen-spin license](https://github.com/Trinkle23897/beating-neural-nets/blob/bbf62bc062c414a93d293769867ca0a9adfae2ae/unitree/licenses/pen-spin.txt) and [robot license](https://github.com/Trinkle23897/beating-neural-nets/blob/bbf62bc062c414a93d293769867ca0a9adfae2ae/unitree/licenses/robot.txt) for the corresponding upstream components. The reference programs, pose codebook and compiled scene are **not distributed** in this repository. The test harness consumes those separately obtained files at runtime and preserves the published phase/angle mathematical encoding; no third-party material is relicensed here.

This is an independent experiment, not an official Unitree or Jiayi Weng release or endorsement. MuJoCo, NumPy and all other separately installed dependencies remain subject to their respective licenses.
