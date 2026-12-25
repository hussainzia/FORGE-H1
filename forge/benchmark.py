"""Out-of-seed evaluation and independent integration of the articulated model."""

import csv
import json

import mujoco as mj
import numpy as np

from . import ROOT
from .cell import CASES, DT, FEATURES
from .robot import XML
from .sequence import load, run


def tracking(clip):
    """Servo tracking with feedforward and a prescribed wrist reaction."""
    m = mj.MjModel.from_xml_path(str(XML))
    d = mj.MjData(m)
    samples = clip["frames"]
    path = np.array([f[9] for f in samples])
    dt = m.opt.timestep
    sub = round(DT / dt)
    d.qpos[:] = path[0]
    doferr = []
    maxerr = 0.0
    mj.mj_forward(m, d)
    for k in range(len(path) - 1):
        diff = path[k + 1] - path[k]
        v = diff / DT
        f = samples[k]
        for j in range(sub):
            d.qfrc_applied[:] = 0
            for sign, side in [(1, "R"), (-1, "L")]:
                force = -sign * np.array([f[5], f[6], 0.0])
                point = d.site(side + "Tcp").xpos + np.array([0.11 * sign, 0.0, 0.0])
                mj.mj_applyFT(
                    m,
                    d,
                    force,
                    np.zeros(3),
                    point,
                    m.body(side + "Palm").id,
                    d.qfrc_applied,
                )
            target = path[k] + diff * j / sub
            kp = m.actuator_gainprm[:, 0]
            d.ctrl[:] = target + (0.05 * v + np.array(f[10]) / kp)
            mj.mj_step(m, d)
            error = np.abs(d.qpos - (target + diff / sub))
            maxerr = max(maxerr, error.max())
            doferr.append(np.mean(error**2))
    return {
        "rms_deg": float(np.rad2deg(np.sqrt(np.mean(doferr)))),
        "max_deg": float(np.rad2deg(maxerr)),
    }


def evaluate(count=50):
    policy = load()
    runs = []
    out = ROOT / "experiments"
    for case in CASES:
        for i in range(count):
            seed = 17000 + i
            variation = 0.8 + 0.45 * (i + 0.5) / count
            record = run(case, seed, policy, variation, capture=False)
            a = record["attempts"][0]
            runs.append(
                dict(
                    case=case,
                    seed=seed,
                    variation=round(variation, 5),
                    diagnosis=a["diagnosis"],
                    **dict(zip(FEATURES, np.round(a["features"], 5))),
                    attempts=len(record["attempts"]),
                    outcome=record["decision"],
                )
            )
    with (out / "trials.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=runs[0].keys(), lineterminator="\n")
        writer.writeheader()
        writer.writerows(runs)
    clips = json.loads((ROOT / "assets/traces.json").read_text())["cases"]
    summary = {}
    for case in CASES:
        rows = [r for r in runs if r["case"] == case]
        summary[case] = dict(
            trials=len(rows),
            correct_diagnosis=sum(r["diagnosis"] == case for r in rows),
            contact_seen=sum(int(r["continuity"]) for r in rows),
            accepted=sum(r["outcome"] == "accept" for r in rows),
            retried=sum(r["attempts"] == 2 for r in rows),
            **tracking(clips[case]),
        )
    print(json.dumps(summary, indent=2))
    (out / "results.json").write_text(json.dumps(summary, indent=2) + "\n")


if __name__ == "__main__":
    evaluate()
