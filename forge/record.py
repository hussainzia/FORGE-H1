"""Save synchronized synthetic sensor evidence without changing the observation stream."""

import argparse
from pathlib import Path

import numpy as np

from .cell import CASES
from .sequence import load, run


class Evidence:
    def __init__(self):
        self.stereo = []
        self.t_img = []
        self.windows = []
        self.t_audio = []

    def window(self, t, data):
        self.windows.append(data)
        self.t_audio.append(t)

    def image(self, t, pair):
        self.stereo.append(pair)
        self.t_img.append(t)


def vibration(force):
    """Illustrative fixture mode at 84 Hz, 0.4 kg, 8% damping. Semi-implicit Euler."""
    dt = 1 / 16000
    w = 2 * np.pi * 84
    u = v = 0.0
    acc = []
    for f in np.repeat(force, 160):
        a = f / 0.4 - 2 * 0.08 * w * v - w * w * u
        v += a * dt
        u += v * dt
        acc.append(a)
    return np.asarray(acc, dtype=np.float32)


def record(case, seed=42, scale=1.0):
    evidence = Evidence()
    cycle = run(case, seed, load(), variation=scale, evidence=evidence)
    frames = cycle["frames"]
    readings = np.array(
        [
            [
                f.sensor.depth,
                f.sensor.force,
                f.sensor.lateral,
                f.sensor.contact,
                f.sensor.sound,
            ]
            for f in frames
        ]
    )
    if not len(frames):
        raise RuntimeError("Vision failed")
    return {
        "case": case,
        "seed": seed,
        "variation": scale,
        "verdict": cycle["decision"],
        "signals": readings,
        "stereo": np.asarray(evidence.stereo),
        "image_frame": np.array(evidence.t_img),
        "audio": np.array(evidence.windows),
        "audio_frame": np.array(evidence.t_audio),
        "fixture_accel": vibration(readings[:, 1]),
        "frame_hz": 100,
        "sample_hz": 16000,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("case", choices=CASES)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--scale", type=float, default=1.0)
    args = parser.parse_args()
    path = Path("build") / f"{args.case}-{args.seed}-{args.scale}.npz"
    path.parent.mkdir(exist_ok=True)
    np.savez_compressed(path, **record(args.case, args.seed, args.scale))
    print(path)
