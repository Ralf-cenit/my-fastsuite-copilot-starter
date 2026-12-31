# DUCO Core 3.7 Lua postprocessor specification

**Status:** implementation reference; sample robot positions are synthetic and not commissioned. Target: **DUCO Core 3.7**, not an unspecified `latest` version.

## Official references
- [DUCO Core 3.7 script functions](https://docs.ducorobots.cn/en/core/3.7/Script_Manual/System_Function_Specification/index.html)
- [DUCO Core 3.7 user manual](https://docs.ducorobots.cn/de/core/3.7/User_Manual/index.html)

## Lua output API (DUCO Core 3.7)

```lua
movej2(joints, v, a, rad, block)
movej_pose2(pose, v, a, rad, qnear, tool, wobj, block)
movel(pose, v, a, rad, qnear, tool, wobj, block)
movec(via_pose, end_pose, v, a, rad, mode, qnear, tool, wobj, block)
```

These are abbreviated signatures. The official API also documents optional motion-trigger `Op` and `def_acc` parameters. Check the exact controller version and signatures before use. For `movec`, confirm the mode's meaning and required arc geometry before enabling circular output.

- Joint vectors: `{j1,j2,j3,j4,j5,j6}` radians.
- Cartesian poses: `{x,y,z,rx,ry,rz}`, translation meters and orientation radians. Confirm source-to-DUCO rotation conversion, not merely component units.
- `v` / `a` for joint motion: rad/s and rad/s²; for linear motion: m/s and m/s².
- `rad`: blend radius in meters, zero for a stop.
- `qnear`: valid six-joint inverse-kinematics seed for Cartesian commands, not an arbitrary constant.
- `tool`, `wobj`: configured controller names; `block`: blocking behavior.

## Recommended operation mapping

| Input | DUCO | Conditions |
|---|---|---|
| PTP joints | `movej2` | Valid joint target |
| PTP pose | `movej_pose2` | Valid pose and IK seed |
| LIN | `movel` | Valid pose, frame, IK seed |
| CIRC | `movec` | Verified arc mode, via/end pose and IK seed |
| Digital IO / dwell | TBD | Verify exact DUCO Core 3.7 function first; do not invent syntax |

## Required generator design

1. Inspect existing OLPTranslators plugins to determine expected interfaces, file layout, registration and build/test tooling.
2. Parse source operations into typed IR: `JointMove`, `PoseJointMove`, `LinearMove`, `CircularMove`, `DigitalOutput`, `Wait`, `Comment`.
3. Convert units exactly once at the IR boundary. Retain traceability to source line/operation.
4. Validate pose/joint sizes, finite numbers, positive speeds/accelerations, blend constraints, controller frames and IK configurations.
5. Emit Lua deterministically with locale-independent decimals and properly escaped strings.
6. Unsupported commands must fail with an actionable diagnostic; no silently omitted instructions.
7. Keep script export separate from native project packaging/import.
8. Add golden-file tests for PTP, LIN, CIRC, and unsupported commands; add invalid-input tests.
9. Use the controller-version-specific manual for IO, dwell, frame changes and circular-mode interpretation before implementing them.
10. Perform Lua syntax validation and offline robot simulation before any controller execution.

## Examples

Located in `OLPTranslators/DUCO/tests/examples/`.

- `examples/01_joint_ptp.script`: PTP program using documented `movej2`.
- `examples/02_ptp_lin.script`: joint approach plus linear moves, using `qnear` and named frames.
- `examples/03_contour.script`: illustrative multi-segment linear contour.
- `examples/04_circular.script`: CIRC syntax example; **mode and geometry must be validated**.

All examples use placeholder positions. They demonstrate expected output structure, **not** safe or guaranteed reachable motions. Do not run on a robot without commissioning.

## Unresolved production dependencies

- Exact robot model, installed DUCO Core build, controller import/export format.
- Source software's pose orientation and configuration semantics.
- Tool/workobject mapping, IK data, blend behavior, process-specific IO and waits.
- Existing translator plugin interface, build pipeline and regression test conventions.

This package is sufficient to **start** Copilot-assisted implementation, not sufficient to certify a deployable postprocessor without the above inputs.
