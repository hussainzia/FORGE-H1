"""Quasi-static insertions. Only Sample objects may cross into the supervisor."""

from dataclasses import dataclass

import numpy as np

CASES = {
    "nominal": "Nominal fit",
    "partial": "False lock",
    "offset": "Lateral offset",
    "block": "Blocked socket",
    "broken": "Damaged latch",
    "drag": "Excess friction",
    "mute": "Masked click",
}
DT = 0.01
LIMIT = 26.0
SIDE_LIMIT = 6.0
K_TOOL = 9.0  # N/mm
PULL = 8.0
DEPTH = 16.0


@dataclass(frozen=True)
class Sample:
    depth: float
    force: float
    lateral: float
    contact: bool
    sound: float


class Socket:
    """Series elastic tool pressing a shell over an inclined latch ramp."""

    def __init__(self, case, seed, variation=1.0):
        if case not in CASES:
            raise ValueError(case)
        self.rng = np.random.default_rng(seed)
        self.case = case
        r = self.rng
        self.seat = DEPTH + r.uniform(-0.18, 0.18) * variation
        self.trip = self.seat - r.uniform(0.65, 1.0)
        self.offset = (
            r.choice([-1, 1]) * r.uniform(1.45, 2.35)
            if case == "offset"
            else r.normal(0, 0.09)
        ) * variation
        self.drag = r.uniform(3, 5) * variation
        self.ramp = r.uniform(7, 12) * variation
        self.stop = (
            r.uniform(3, 8)
            if case == "block"
            else 14.25
            if case == "partial"
            else self.seat
        )
        self.locked = False
        self.x = 0.0
        self.pull_start = None
        self.noise = variation

    def mic(self, amplitude=0.0):
        # 8 ms frame at 16 kHz. Project the damped impulse onto its quadratures.
        t = np.arange(128) / 16000
        w = 2 * np.pi * 3000 * t
        y = self.rng.normal(0, 0.035 * self.noise, len(t)) + amplitude * np.sin(
            w
        ) * np.exp(-450 * t)
        self.window = y
        return float(abs(y @ np.exp(-1j * w)) / 17)

    def observe(self, f, fy=0.0, sound=0.0):
        r = self.rng
        return Sample(
            self.x + r.normal(0, 0.018 * self.noise),
            f + r.normal(0, 0.12 * self.noise),
            fy + r.normal(0, 0.05 * self.noise),
            self.x >= 12,
            self.mic(sound),
        )

    def advance(self, cmd, correction):
        err = self.offset - correction
        side = np.sign(err) * max(0, abs(err) - 0.35) * min(10, cmd * 5)
        stop = min(self.stop, 1.4) if abs(err) > 0.8 else self.stop
        drag = self.drag + (max(0, self.x - 2) * 2.4 if self.case == "drag" else 0)
        sound = 0.0
        # On a ramp F = drag + k(x-x0). Solve k_tool(u-x)=F, then snap over.
        start = self.trip - 2.25
        free = cmd - drag / K_TOOL
        x = free
        if self.case != "broken" and free > start and not self.locked:
            slope = self.ramp / 2.25
            x = (K_TOOL * free + slope * start) / (K_TOOL + slope)
            if x >= self.trip and stop >= self.trip:
                self.locked = True
                sound = 0 if self.case == "mute" else self.rng.uniform(0.75, 1.15)
                x = free
        # An unrelated click during a failed insertion is deliberately misleading.
        if self.case == "broken" and self.x < 13.1 <= x:
            sound = 0.92
        self.x = max(self.x, min(x, stop))
        return self.observe(K_TOOL * (cmd - self.x), side, sound)

    def pull(self, delta):
        if self.pull_start is None:
            self.pull_start = self.x
        stiffness = 58 if self.locked else 1.25
        slip = delta * K_TOOL / (stiffness + K_TOOL)
        self.x = max(0, self.pull_start - slip)
        return self.observe(-stiffness * slip)

    def reset(self):
        self.x = 0.0
        self.pull_start = None
        self.locked = False


def features(samples):
    x = np.array(
        [[s.depth, s.force, s.lateral, s.sound, int(s.contact)] for s in samples]
    )
    i = int(np.argmin(x[:, 1]))
    last = x[i]
    return np.array(
        [
            x[:, 0].max(),
            x[:, 1].max(),
            np.abs(x[:, 2]).max(),
            x[:, 3].max(),
            max(-last[1], 0),
            x[:, 0].max() - last[0] if last[1] < -0.5 else 0,
            x[:, 4].max(),
        ],
        float,
    )


FEATURES = ["travel_mm", "peak_N", "side_N", "click", "pull_N", "slip_mm", "continuity"]
ACTIONS = ["accept", "realign", "hold"]


def guard(x):
    depth, peak, side, click, pull, slip, continuity = x
    if not np.isfinite(x).all():
        return "hold", "Invalid sensor data"
    if peak >= LIMIT:
        return "hold", "Axial force limit"
    if side >= SIDE_LIMIT:
        return "realign", "Lateral force limit"
    if not continuity:
        return "hold", "No electrical contact"
    if depth < 15.5:
        return "hold", "Contact before full seating"
    if slip > 0.38 or pull < 7.7:
        return "hold", "Retention check failed"
    if click < 0.42:
        return "hold", "Latch sound unconfirmed"
    return "accept", "All verification checks passed"
