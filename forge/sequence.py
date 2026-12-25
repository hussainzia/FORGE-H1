"""Hybrid policy. The simulated fault key never enters decision logic."""

import json
from dataclasses import dataclass

import numpy as np

from . import ROOT, vision
from .cell import (
    ACTIONS,
    CASES,
    DT,
    LIMIT,
    PULL,
    SIDE_LIMIT,
    Sample,
    Socket,
    features,
    guard,
)


def load():
    return json.loads((ROOT / "assets/policy.json").read_text())


def predict(model, x):
    a = (np.asarray(x) - model["mean"]) / model["scale"]
    for i, (W, b) in enumerate(model["layers"]):
        a = np.asarray(W) @ a + b
        if i == 0:
            a = np.tanh(a)
    prob = np.exp(a[:7] - max(a[:7]))
    return (
        list(CASES)[np.argmax(prob)],
        float(max(prob) / sum(prob)),
        ACTIONS[np.argmax(a[7:])],
    )


def state(s):
    return 2 if s.force > 12 else 1 if s.depth > 10 else 0


SPEEDS = (5.0, 10.0, 18.0)


@dataclass
class Frame:
    phase: str
    sensor: Sample
    gap: float
    offset: float
    attempt: int


def insert(socket, correction, policy, record):
    samples = []
    s = Sample(0, 0, 0, False, 0)
    u = 0.0
    for _ in range(600):
        v = SPEEDS[int(np.argmax(policy[state(s)]))] if policy is not None else 12.0
        # Virtual admittance slows the approach as the measured wrench rises.
        u += v * DT / (1 + 0.022 * max(0, s.force))
        s = socket.advance(u, correction)
        samples.append(s)
        record("Insert", s)
        if s.force >= LIMIT or abs(s.lateral) >= SIDE_LIMIT:
            break
        if s.force >= 18 and s.depth >= 12:
            origin = s.depth
            for j in range(1, 100):
                s = socket.pull(j * 0.024)
                samples.append(s)
                record("Verify", s)
                if -s.force >= PULL or origin - s.depth > 0.85:
                    break
            break
    return features(samples)


def run(case, seed=42, model=None, variation=1.0, capture=True, evidence=None):
    socket = Socket(case, seed, variation)
    rng = np.random.default_rng(seed + 1337)
    frames = []
    attempts = []
    correction = 0.0
    gap = 132.0

    def emit(stage, s):
        if evidence is not None and stage in ("Insert", "Verify"):
            evidence.window(len(frames), socket.window)
        if capture:
            frames.append(
                Frame(stage, s, float(gap), float(socket.offset - correction), attempt)
            )

    def pause(stage, n, s):
        for _ in range(n):
            emit(stage, s)

    def ease(i, n):
        u = i / n
        return u**3 * (10 + u * (-15 + 6 * u))

    zero = Sample(0, 0, 0, False, 0)
    poses = []
    for attempt in range(1, 3):
        # Initial camera measures socket location. The held plug can slip in the grasp.
        mount = [42.0, 0.0 if attempt == 1 else socket.offset, 510.0]
        try:
            images = vision.render(mount, [0.06, -0.08, 0.04], rng)
            if evidence is not None:
                evidence.image(len(frames), images)
            t, r, err = vision.estimate(*images)
        except ValueError as e:
            return {
                "decision": "hold",
                "reason": str(e),
                "attempts": attempts,
                "frames": frames,
                "poses": poses,
            }
        poses.append([*t, *r, err])
        old = correction
        for i in range(1, 71):
            correction = old + (t[1] - old) * ease(i, 70)
            emit("Locate" if attempt == 1 else "Realign", zero)
        start = gap
        for i in range(1, 146):
            gap = start * (1 - ease(i, 145))
            emit("Approach", zero)
        x = insert(socket, correction, model["q"] if model else None, emit)
        action, reason = guard(x)
        if model:
            diagnosis, prob, advice = predict(model, x)
            # The learned policy can veto, never waive a failed check.
            if advice != action and action != "hold":
                action, reason = "hold", "Policy disagreement"
        else:
            diagnosis, prob, advice = "unknown", 0.0, action
        if action == "realign" and attempt == 2:
            action, reason = "hold", "Retry limit"
        attempts.append(
            {
                "features": x.tolist(),
                "action": action,
                "reason": reason,
                "diagnosis": diagnosis,
                "score": prob,
                "advice": advice,
            }
        )
        last = frames[-1].sensor if capture else zero
        pause("Evaluate", 60, last)
        if action != "realign":
            break
        for i in range(1, 81):
            u = ease(i, 80)
            gap = 32 * u
            emit(
                "Withdraw",
                Sample(
                    last.depth * (1 - u),
                    last.force * (1 - u),
                    last.lateral * (1 - u),
                    False,
                    0,
                ),
            )
        socket.reset()
    pause(action.capitalize(), 100, last)
    return {
        "decision": action,
        "reason": reason,
        "attempts": attempts,
        "frames": frames,
        "poses": poses,
    }
