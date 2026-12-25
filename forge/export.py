"""Synchronize tool space, joint paths, measured channels and inverse-dynamics loads."""

import json

import mujoco as mj
import numpy as np

from . import ROOT
from .cell import CASES, DT, FEATURES
from .robot import XML, hierarchy, solve, targets
from .sequence import load, run


def trajectory(model, frames):
    d = mj.MjData(model)
    q = model.key_qpos[0].copy()
    path = []
    errors = []
    for j, f in enumerate(frames):
        pos = targets(f.gap, max(f.sensor.depth, 0), f.offset)
        # Look from the plug to the centreline and lean forward over the fixture.
        t = min(j * DT / 1.8, 1)
        w = t * t * (3 - 2 * t)
        q[:5] = [-0.04 * (1 - w), 0.034 * w, 0, -0.16 * (1 - w), 0.17 + 0.42 * w]
        q, error = solve(model, d, q, pos)
        errors.append(error)
        path.append(q)
    return np.array(path), max(errors)


def torques(m, path, frames):
    d = mj.MjData(m)
    # Finite differences of filtered setpoints reduce encoder jitter in acceleration.
    k = np.hanning(19)
    smooth = np.array(
        [
            np.convolve(np.pad(row, 9, mode="edge"), k / k.sum(), "valid")
            for row in path.T
        ]
    ).T
    vel = np.gradient(smooth, DT, axis=0)
    acc = np.gradient(vel, DT, axis=0)
    loads = []
    for q, v, a, f in zip(path, vel, acc, frames, strict=True):
        d.qpos[:] = q
        d.qvel[:] = v
        d.qacc[:] = a
        mj.mj_inverse(m, d)
        effort = d.qfrc_inverse.copy()
        for sign, side in [(1, "R"), (-1, "L")]:
            force = np.array([f.sensor.force, f.sensor.lateral, 0]) * sign
            application = d.site(side + "Tcp").xpos + np.array([sign * 0.11, 0.0, 0.0])
            mj.mj_applyFT(
                m, d, force, np.zeros(3), application, m.body(side + "Palm").id, effort
            )
        loads.append(effort)
    return np.array(loads)


def scene(case, seed=42, variation=1.0):
    out = run(case, seed, load(), variation)
    frames = out.pop("frames")
    if not frames:
        raise ValueError("No valid acquisition")
    m = mj.MjModel.from_xml_path(str(XML))
    path, err = trajectory(m, frames)
    tau = torques(m, path, frames)
    data = []
    for j, f in enumerate(frames):
        s = f.sensor
        data.append(
            [
                round(j * DT, 2),
                f.phase,
                f.attempt,
                *np.round([f.gap, s.depth, s.force, s.lateral, s.sound], 4),
                int(s.contact),
                path[j].round(6).tolist(),
                tau[j].round(4).tolist(),
            ]
        )
    return dict(
        **out,
        case=case,
        title=CASES[case],
        seed=seed,
        variation=variation,
        maxResidual=err * 1000,
        loadFraction=float(np.max(np.abs(tau) / m.actuator_forcerange[:, 1])),
        frames=data,
    )


def export():
    m = mj.MjModel.from_xml_path(str(XML))
    payload = {
        "rig": hierarchy(m),
        "joints": [m.joint(j).name for j in range(m.njnt)],
        "limits": m.actuator_forcerange[:, 1].tolist(),
        "features": FEATURES,
        "cases": {},
    }
    for key in CASES:
        clip = scene(key)
        print(
            key,
            clip["decision"],
            clip["reason"],
            clip["maxResidual"],
            clip["loadFraction"],
        )
        payload["cases"][key] = clip
    (ROOT / "assets/traces.json").write_text(
        json.dumps(payload, separators=(",", ":"), allow_nan=False) + "\n"
    )


if __name__ == "__main__":
    export()
