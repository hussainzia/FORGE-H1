# FORGE-H1

**Can a robot tell when a connector conducts electricity but hasn't locked?**

FORGE-H1 is a simulation lab for a fixed-base, two-handed humanoid. One hand holds the socket. The other seats the plug, checks the latch and tests retention. A misaligned plug gets one chance to recover. A questionable connection goes on hold.

![An offset plug triggers withdrawal, a fresh alignment and a successful second insertion in the FORGE-H1 workcell](docs/recovery.gif)

**[Watch the recovery video](docs/recovery.mp4)** · **[Explore the workcell](docs/workcell.png)** · **[Inspect a false lock](docs/false-lock.png)** · **[Look between the fingertips](docs/verification.png)** · **[Read the model](docs/model.md)** · **[Explore 350 trials](experiments/trials.csv)**

## Try the failure first

Download [index.html](index.html) with GitHub's **Download raw file** button, then open it locally in a modern WebGL 2 browser. Everything needed for the seven reference cycles is inside that file. No package installation or network connection is required for playback.

1. Choose **False lock** and press **Run cycle**. Electrical contact closes. The plug reaches only 14.28 mm and the supervisor holds the assembly.
2. Choose **Damaged latch**, switch to **Gripper view** and slow playback to **0.25×**. Even with a click and full travel, the plug slips during verification.
3. Try **Lateral offset**. Open **Events** to follow the withdrawal, second measurement and recovery. Inspect joint angles and estimated torques under **Joints**.
4. Drag the timeline to inspect individual samples. **Export** saves the complete cycle in JSON or CSV. The orange curve shows elapsed data and gray shows the rest of the reference trace.

## What the experiments show

These are synthetic cases from one model family. Training and evaluation use separate seeds. The evaluation varies fit and sensor noise together across 50 runs per condition. A retry counts as one cycle. Diagnosis is scored on the first attempt.

| Injected condition | Correct diagnosis | Retried | Accepted after verification | Held |
| --- | ---: | ---: | ---: | ---: |
| Nominal fit | 48 | 0 | 48 | 2 |
| False lock | 50 | 0 | 0 | 50 |
| Lateral offset | 50 | 50 | 47 | 3 |
| Blocked socket | 50 | 0 | 0 | 50 |
| Damaged latch | 50 | 0 | 0 | 50 |
| Excess friction | 50 | 0 | 0 | 50 |
| Masked click | 48 | 0 | 0 | 50 |

An electrical-only rule would have passed **all 100** false locks and damaged latches. The combined checks passed **none**. The cost of a conservative decision is visible too. Two nominal connections were held, and the lab deliberately routes all masked clicks for review.

[Sample measurement archive](experiments/offset-sensors.npz) · [Synchronized camera, sound and vibration archives](docs/interfaces.md#synchronized-research-archive) can be regenerated for a chosen seed.

[Failure analysis](experiments/analysis.md) explains why higher resistance caused early verification on two nominal runs.

[Machine-readable summaries](experiments/results.json) include a separate servo tracking check on the seven reference trajectories. The 350 trials evaluate the perception and decision pipeline. They do not constitute a physical reliability test.

## Run a new experiment

Use Python 3.12. Run the commands below from the repository root. On Windows, activate with `.venv\Scripts\activate`.

```sh
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pytest -q
python -m forge.server
```

Open [the local lab](http://127.0.0.1:8787) and choose **Setup**. Change the seed or vary fit and noise from 0.80 to 1.25. **Simulate new cycle** runs the Python solver and returns a fresh trajectory. The server listens on loopback. It has no machine control endpoints.

## How it works

| Component | Implementation |
| --- | --- |
| Robot | [MuJoCo model](assets/h1.xml) with 31 hinge actuators, a torso, two eyes, two seven-axis arms and two three-finger hands |
| Motion | [Damped Jacobian IK](forge/robot.py), smooth approach, simulated wrench loads, [inverse dynamics](forge/export.py) and [servo replay](forge/benchmark.py) |
| Perception | [OpenCV stereo](forge/vision.py) on synthetic fiducials, force and displacement signals, contact state and a simulated acoustic transient |
| Contact | [Series-elastic model](forge/cell.py) with drag, latch ramp, hard stops and reverse-load compliance |
| Learning | [Q-learning and PyTorch](forge/learn.py) for feed speed, fault classification and imitation of a supervisory policy |
| Verification | [Independent checks](forge/sequence.py) for force, continuity, travel, slip, click and retry count |
| Mechanics | [Parametric CAD and beam FEA](docs/mechanics.md) with STEP parts and assumptions |
| Integration | [ROS 2 bag, MQTT, OPC UA and PLC examples](docs/interfaces.md) for simulated telemetry |

## Reproduce or modify

- **Rebuild the browser client** with Node.js 22 or newer using `npm ci` and `npm run build`. It bundles Three.js, compressed traces and benchmark totals.
- **Regenerate the reference runs** with `python -m forge.robot`, `python -m forge.export`, then `python -m forge.benchmark`. Rebuild the browser client after changing the data.
- **Retrain** with the optional PyTorch 2.8 CPU build and `python -m forge.learn`. Re-export, benchmark and rebuild afterward. The included [weights](assets/policy.json) allow inference with NumPy alone.
- **Exercise the browser** with the server running, Chromium installed and Python Playwright available. Run `python tools/check_ui.py`. Run `make video` with FFmpeg installed to regenerate the demo from the dashboard.
- **Test the hardware concepts and adapters** using the separate dependency lists in [mechanics](docs/mechanics.md) and [interfaces](docs/interfaces.md).

## Scope

The simulation starts with the components grasped. The connector law is a reduced model external to MuJoCo. The hands follow the resulting motion and the servo check replays the corresponding forces. The render uses detailed visual covers over the simplified link geometry. The display, force limits and PLC example are for simulation only. No collision certification, physical connector testing or production deployment is claimed.

The industrial motivation comes from [Ford's false-lock bench study](https://doi.org/10.4271/2005-01-1735) and [experimental work on half engagement](https://doi.org/10.1299/jamdsm.2017jamdsm0064). The [research notes](docs/model.md) explain how the assumptions differ from measured parts.
