# Simulated telemetry

All adapters consume [reference traces](../assets/traces.json). They do not accept motion commands. The examples bind to loopback only. The demonstration transport uses no authentication or encryption and belongs on an isolated local development machine. No live PLC or robot is required.

## File contract

The dashboard exports one JSON record or flat CSV per cycle. In the stored JSON, `joints` and `features` give the order of numeric arrays. `attempts` holds per-attempt decisions and uncalibrated class scores. `poses` holds translation in mm, a Rodrigues rotation vector in radians and maximum point fit error in mm. The browser decodes every frame as follows.

| Array index | Field | Interpretation |
| --- | --- | --- |
| 0 | time | Seconds from start |
| 1, 2 | phase, attempt | State name and one-based attempt |
| 3, 4 | gap, depth | Approach clearance and measured insertion travel in mm |
| 5, 6 | axial, lateral | Newtons, with reverse load negative |
| 7, 8 | click, contact | Normalized acoustic magnitude and continuity flag |
| 9, 10 | q, effort | Ordered arrays of 31 radians and 31 estimated Nm |

## Local setup

```sh
python -m pip install -r integrations/requirements.txt
python -m integrations.bridge partial
python -m integrations.loopback
```

The first command after installation prints downsampled JSON lines. The loopback test starts a temporary MQTT broker and an OPC UA server, subscribes through both protocols, then checks that a conducting false lock produces the same final hold on both paths. Allow ports 1884 and 4845 to be free. The test shuts down both services.

## ROS 2

```sh
python -m integrations.bag offset build/run01
```

Supply a new destination on each run. The exporter uses Humble message definitions and reads the bag back to verify every joint vector. With a ROS 2 environment sourced, inspect or replay into a separate simulation domain.

```sh
ros2 bag info build/run01
ROS_DOMAIN_ID=74 ros2 bag play build/run01
```

The two topics are `/forge/sim/joint_states` (sensor_msgs/JointState) and `/forge/sim/inspection` (std_msgs/String carrying JSON). Positions are radians, efforts are Nm and velocities are omitted. The frame name is `forge_base`. These joint arrays follow the MJCF order. Transform axes explicitly if converting the Y-up scene to a Z-up ROS visualization. There is no live ROS controller in this package.

## MQTT and OPC UA

To run against your own local MQTT broker listening on port 1884 and host the read-only OPC UA example, use the following command.

```sh
python -m integrations.bridge broken --mqtt --opc
```

Each flag works independently. MQTT clients can subscribe to `forge/sim/v1/cycle` at QoS 1. OPC UA clients can browse `opc.tcp://127.0.0.1:4845/forge/` under Objects → ForgeH1 in namespace `urn:forge-h1:sim`. The server remains available for three seconds after the last frame. It updates individual fields sequentially. Use the JSON stream when atomic rows matter.

Messages include simulated, case, seed, t, phase, attempt, depth_mm, axial_N, side_N, contact and verdict. The verdict stays pending until the last sample. The 20 Hz adapter can miss short transients. For analytical use, download the original 100 Hz data.

[Monitor.st](../integrations/Monitor.st) is a vendor-neutral IEC 61131-3 display example. Supply one scan pulse per incoming row and map `verdict == "hold"` to HoldVerdict. The example latches attention for force alarms, stale telemetry or a hold. Early electrical contact is informational while the plug is advancing. The block was not compiled for a vendor target. It does not implement functional safety.

## Synchronized research archive

Run `python -m forge.record offset --seed 42 --scale 1` to save a compressed NumPy archive in `build/`. Open it with `numpy.load(path, allow_pickle=False)`. The recording hook preserves the measurements the policy saw. All channels are synthetic.

- `signals` contains depth, axial load, lateral load, continuity and click score at 100 Hz.
- `stereo` contains two 540 × 960 grayscale views at each acquisition. `image_frame` indexes those acquisitions in the signal table.
- `audio` contains 128-sample observation windows at 16 kHz during insertion and verification. `audio_frame` maps each window to its 100 Hz frame. There are 2 ms between windows.
- `fixture_accel` contains a derived 16 kHz acceleration trace in m/s². An illustrative single-mode fixture with 0.4 kg modal mass, 84 Hz natural frequency and 8% damping responds to the held axial samples. High-frequency content reflects the assumed fixture and idealized force steps. This exploratory channel is excluded from the classifier.
