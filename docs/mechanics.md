# Mechanical concept

## Files and coordinate conventions

| File | Purpose |
| --- | --- |
| [layout.step](../hardware/layout.step) | Ready-pose envelopes of the 28 rigid geometry primitives, exported from the MuJoCo model |
| [pad.step](../hardware/pad.step) | Candidate replaceable finger insert with two mounting holes |
| [cad.py](../hardware/cad.py) | Parametric CadQuery source and STEP round-trip checks |
| [flexure.py](../hardware/flexure.py) | Bending finite elements, independent analytic check and axial stiffness estimate |
| [h1.xml](../assets/h1.xml) | Joint limits, link geometry, nominal masses, virtual motors, wrist frames and keyframe |

The STEP unit is millimetres and MuJoCo uses metres. X follows the insertion direction, Y is up and Z is toward the operator. The layout intentionally overlaps at link interfaces. Its volumes serve as references for packaging. It lacks fasteners, detailed bearings, internal wiring, collision clearances and manufacturing tolerances. Detailed three-dimensional shell styling lives in [twin.js](../studio/twin.js).

## Pad design question

Can a gripper yield in the direction of alignment error while staying stiff along the insertion axis? [Work on structured compliance for connector insertion](https://doi.org/10.1109/TMECH.2023.3324227) motivates the question. This concept uses a simpler cantilever as a baseline.

A 14 mm tab has two 3.4 mm clearance holes. A 32 × 14 × 3.2 mm tongue extends along the load axis. For the screening calculation, the beam starts at the tab edge. Each node has deflection and slope degrees of freedom. Clamp the first node, apply 4 N transverse force at the tip and solve the assembled Euler–Bernoulli system. Material is an assumed isotropic polymer with E = 2,400 MPa.

| Quantity | Computed reference |
| --- | ---: |
| Tip deflection | 0.4762 mm |
| Root bending stress | 5.36 MPa |
| Lateral stiffness | 8.40 N/mm |
| Axial stiffness | 3,360 N/mm |

The tip result agrees with $PL^3/(3EI)$ for this uniform beam. The analytical solution is cubic, so a cubic element can match the exact static solution even on a very coarse mesh. This check establishes implementation consistency only. Fillets, screw preload, local contact, anisotropy, fatigue and creep are absent. The beam is a separate design study. The virtual tool spring of 9 N/mm is a lumped axial parameter and is **not** derived from this part.

## Rebuild

```sh
python -m pip install cadquery==2.6.1
python -m hardware.flexure
python -m hardware.cad
```

CadQuery reimports the exported STEP files and checks B-rep validity. Import the layout as separate solids in a CAD viewer. Avoid fusing the joint envelopes into one solid.

## Instrumented bench plan

Start with two isolated connector housings and a guarded linear test fixture before considering a full robot. Use a calibrated force transducer, independent linear displacement reference, current-limited continuity tester, microphone and synchronized cameras. Record both the substrate and moving housing so fixture motion can be subtracted. Build a reference set containing independently verified good, partially latched and damaged samples. Preserve the raw waveforms and fixture calibration per test. The contact assumptions and forces used in this simulation must not be used as physical test specifications.
