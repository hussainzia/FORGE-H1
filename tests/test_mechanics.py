import json

import mujoco as mj
import numpy as np
import pytest

from forge import ROOT
from forge.benchmark import tracking
from forge.export import scene
from forge.robot import XML, seed, solve, targets
from hardware.flexure import bending


def test_assembly():
    m = mj.MjModel.from_xml_path(str(XML))
    assert m.nq == m.nu == 31
    assert m.ncam == 3
    d = mj.MjData(m)
    q = seed(m)
    for gap, depth in [(132, 0), (80, 0), (0, 0), (0, 16)]:
        goal = targets(gap, depth, 1.8)
        q, e = solve(m, d, q, goal)
        d.qpos[:] = q
        mj.mj_forward(m, d)
        assert (q >= m.jnt_range[:, 0]).all() and (q <= m.jnt_range[:, 1]).all()
        for k, g in zip("RL", goal):
            np.testing.assert_allclose(d.site(k + "Tcp").xpos, g, atol=1e-5)
        assert e < 1e-5
    with pytest.raises(RuntimeError):
        solve(m, d, q, [np.ones(3) * 5, goal[1]])


def test_mechanical_agreement():
    for n in [2, 4, 16, 32]:
        result = bending(n)
        assert result["tip_mm"] == pytest.approx(result["theory_mm"], rel=1e-7)
    assert bending(load=8)["tip_mm"] == pytest.approx(2 * bending()["tip_mm"])
    assert bending(thickness=6.4)["tip_mm"] == pytest.approx(bending()["tip_mm"] / 8)
    with pytest.raises(ValueError):
        bending(0)


def test_reference_rebuild():
    reference = json.loads((ROOT / "assets/traces.json").read_text())
    case = scene("offset")
    original = reference["cases"]["offset"]
    assert case["decision"] == original["decision"]
    np.testing.assert_allclose(
        [f[9] for f in case["frames"]], [f[9] for f in original["frames"]], atol=0.0001
    )
    assert case["maxResidual"] < 0.01 and case["loadFraction"] < 1
    assert tracking(case)["max_deg"] < 0.5


def test_benchmark_integrity():
    import csv

    with (ROOT / "experiments/trials.csv").open() as f:
        rows = list(csv.DictReader(f))
    summary = json.loads((ROOT / "experiments/results.json").read_text())
    for k, stats in summary.items():
        subset = [r for r in rows if r["case"] == k]
        assert len(subset) == stats["trials"]
        assert sum(r["outcome"] == "accept" for r in subset) == stats["accepted"]
        assert sum(r["diagnosis"] == k for r in subset) == stats["correct_diagnosis"]
        if k not in ("nominal", "offset"):
            assert stats["accepted"] == 0
