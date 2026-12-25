"""Train a speed schedule by tabular Q-learning and a small diagnosis / imitation network."""

import json

import numpy as np

from . import ROOT
from .cell import ACTIONS, CASES, DT, LIMIT, SIDE_LIMIT, Sample, Socket, guard
from .sequence import SPEEDS, insert, state


def learn_speed(seed=27, episodes=550):
    rng = np.random.default_rng(seed)
    q = np.zeros((3, 3))
    for episode in range(episodes):
        socket = Socket(rng.choice(list(CASES)), seed + episode, rng.uniform(0.8, 1.2))
        u = 0.0
        s = Sample(0, 0, 0, False, 0)
        for _ in range(500):
            i = state(s)
            a = rng.integers(3) if rng.random() < 0.22 else q[i].argmax()
            speed = SPEEDS[a]
            u += speed * DT / (1 + 0.022 * max(0, s.force))
            obs = socket.advance(u, 0.0)
            done = (
                abs(obs.lateral) >= SIDE_LIMIT
                or obs.force >= LIMIT
                or (obs.force >= 18 and obs.depth >= 12)
            )
            reward = (
                obs.depth
                - s.depth
                - 0.04
                - 0.001 * max(0, s.force - 6) * (speed / 8) ** 2
            )
            if done:
                reward -= max(obs.force - LIMIT, 0)
            target = reward + (0 if done else 0.96 * max(q[state(obs)]))
            q[i, a] += 0.045 * (target - q[i, a])
            s = obs
            if done:
                break
    return q


def train():
    import torch
    from torch import nn

    torch.manual_seed(37)
    torch.set_num_threads(1)
    rng = np.random.default_rng(37)
    q = learn_speed()
    X, Y, A = [], [], []
    for i in range(1120):
        case = list(CASES)[i % 7]
        socket = Socket(case, 3000 + i, rng.uniform(0.82, 1.16))
        feat = insert(socket, rng.normal(0, 0.03), q, lambda *_: None)
        X.append(feat)
        Y.append(i % 7)
        A.append(ACTIONS.index(guard(feat)[0]))
    mean, scale = np.mean(X, axis=0), np.std(X, axis=0).clip(0.1)
    data = torch.tensor((np.array(X) - mean) / scale, dtype=torch.float32)
    net = nn.Sequential(nn.Linear(7, 24), nn.Tanh(), nn.Linear(24, 10))
    opt = torch.optim.Adam(net.parameters(), lr=0.025)
    loss = nn.CrossEntropyLoss()
    for _ in range(450):
        out = net(data)
        cost = loss(out[:, :7], torch.tensor(Y)) + loss(out[:, 7:], torch.tensor(A))
        opt.zero_grad()
        cost.backward()
        opt.step()
    weights = [[l.weight.tolist(), l.bias.tolist()] for l in (net[0], net[2])]
    model = {
        "layers": weights,
        "scale": scale.tolist(),
        "mean": mean.tolist(),
        "q": q.tolist(),
    }
    (ROOT / "assets/policy.json").write_text(json.dumps(model, indent=1) + "\n")
    print(q, float(cost.detach()))


if __name__ == "__main__":
    train()
