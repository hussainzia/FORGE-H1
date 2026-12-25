# From a contact signal to an inspection decision

## The failure mechanism

A connector can make electrical contact before the latch has passed its locking feature. [Liu, Brackett and Nicastri](https://doi.org/10.4271/2005-01-1735) observed falsely locked automotive connectors that initially had low resistance and later went open circuit under vibration and pull. [Ha, Jun and Ok](https://doi.org/10.1299/jamdsm.2017jamdsm0064) studied the difficulty of detecting half engagement while electrical functions still work.

The question here is whether a virtual assembly station can separate those observations using a small set of additional sensors. Every force, dimension, acoustic frequency and threshold below is a modeling assumption. The published papers motivate the problem. They do not supply calibration for this model.

## Signal chain

1. Generate two noisy, rectified images of an asymmetric-in-aspect four-dot target. The cameras have an 82 mm baseline and 1,100 pixel focal length. OpenCV extracts centroids. Reject extra dots, invalid disparities or a poor rigid fit.
2. Triangulate the points and recover a six-dimensional pose with a proper rigid rotation fitted by SVD. Dot ordering assumes a roughly upright target. A jig constrains orientation. The controller uses the transverse translation for correction. The initial image measures a fixture datum. During recovery the pair measures the plug offset.
3. Move the held plug toward the socket using a quintic blend. The 100 Hz contact loop selects feed from the learned table and reduces velocity with measured axial resistance.
4. The plant returns insertion depth, axial load, side load, electrical continuity and a synthetic acoustic score. A lateral limit triggers withdrawal, a second stereo measurement and at most one retry. Excess axial load ends the effort immediately at the sampled time.
5. After seating resistance, reverse the load to test retention. Evaluate independent gates. A disagreement between the imitation head and an otherwise allowed action sends the part to review.

The scenario identifier selects the simulated plant. It is never a feature for the policy. The controller intentionally receives planted variation through rendered pixels and simulated sensors. Only the renderer and plant know the true offset. The controller does not read a latch flag.

## Contact model

For monotonic advance, let $u$ denote commanded travel and $x$ measured travel in mm. The tool spring has $K=9$ N/mm. With drag $D$, latch slope $k$ and ramp origin $x_0$, solve

$$K(u-x) = D + k(x-x_0), \qquad x = \frac{Ku-D+kx_0}{K+k}.$$

Before the ramp, $k=0$. Travel is bounded by the last attained position and the current hard stop. The nominal seat is near 16 mm and contact begins at 12 mm. Crossing the trip point drops the ramp load. A broken latch omits the ramp and adds a misleading transient. A masked latch suppresses the impulse. The microphone model projects 128 noisy samples at 16 kHz onto sine and cosine components at 3 kHz. Its score is dimensionless.

On reverse motion, a retention spring $K_r$ in series with the tool gives slip $\Delta x = \Delta u K/(K+K_r)$. The assumed locked and loose stiffnesses are 58 and 1.25 N/mm. A new reverse-load reference models unloading the tool before the pull. Samples held during evaluation are a frozen last measurement. A physical tool would require an independent safe unload sequence.

| Decision gate | Reference setting |
| --- | --- |
| Axial stop | 26 N, with possible one-sample overshoot |
| Lateral intervention | 6 N absolute, one correction at most |
| Start reverse check | At least 18 N forward and 12 mm travel |
| Reverse target | 8 N, terminate early for observed slip over 0.85 mm |
| Accept | Contact observed, travel ≥ 15.5 mm, pull ≥ 7.7 N, slip ≤ 0.38 mm and click score ≥ 0.42 |

Slip for classification is peak travel minus travel at the most negative force sample. Finite checks reject invalid summaries. The setup is quasi-static. It omits housing plasticity, pin bending, temperature, cable tension, friction hysteresis and contact bounce.

## Motion and loads

The fixed pedestal uses a Y-up frame. X is the insertion axis and Z points toward the observer. The model has three torso axes, two neck axes, two seven-axis arms and six axes per hand. The fingers maintain a preset grip. The right hand advances while the left stabilizes the housing. Shoulder-to-elbow and elbow-to-wrist spans are 312 and 300 mm.

The six-row Jacobian combines translation and rotation with a 0.22 m orientation weight. At each sample the solver applies the damped step

$$\Delta q=J^T(JJ^T+0.005^2 I)^{-1} e.$$

The solver clips each update and enforces joint ranges. The reported residual includes the weighted rotation error. The inverse dynamics calculation differentiates smoothed reference angles, then includes the two opposite virtual wrist loads through the point Jacobians. Dashboard joint values are commanded poses and estimated moments. The mechanical envelopes in the XML have collisions disabled. Connector forces come from the separate model.

An independent test integrates the seven trajectories at 500 Hz with a position servo, velocity compensation and feedforward moments. The recorded joint errors reflect a matched model with ideal force replay. They cannot predict tracking with uncertain masses, delays or an unmodeled environment.

## Learning and evaluation

- **Feed control** uses 550 episodes of tabular Q-learning over early travel, deep insertion and high resistance. Choices are 5, 10 or 18 mm/s. The reward credits progress and penalizes elapsed steps, excessive force and aggressive feed under load.
- **Diagnosis and imitation** use one 24-unit tanh layer, a seven-class fault head and a three-action head. The teacher is the explicit guard function. Adam optimizes two cross-entropy losses on 1,120 synthetic attempts with seeds 3000–4119. Softmax scores are uncalibrated.
- **Evaluation** uses seeds 17000–17049 for each case and a stratified fit/noise factor in [0.8, 1.25]. The first attempt supplies the diagnostic label. The last decision supplies acceptance. The same plant generates training and evaluation examples. Perfect separation on some rows can be a consequence of these modeling assumptions.
- **Ablation** uses first-attempt continuity as the only signal. Compare the `continuity` column to `outcome` in [trials.csv](../experiments/trials.csv). The actuator benchmark in [results.json](../experiments/results.json) runs separately on the seven seed-42 paths.

## What would invalidate the result?

A real connector can exhibit high retention from seal friction even with an unlatched housing. Neighboring stations can generate impulsive sounds. A gripper may slip relative to the housing, invalidating actuator-based displacement. A bench study should measure relative housing motion externally, test multiple part lots and independently label each latch. Split data by part lot, report false accepts and false holds separately, and require connector-specific limits from the supplier. Use an isolated de-energized fixture and qualified safety review before any physical trial.
