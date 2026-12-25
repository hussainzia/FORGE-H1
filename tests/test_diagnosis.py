import json

import numpy as np
import pytest

from forge import ROOT, sequence, vision
from forge.cell import CASES, FEATURES, guard
from forge.sequence import load, run
from integrations.bridge import records


@pytest.mark.parametrize("case", list(CASES))
def test_cycle(case):
    result = run(case, model=load())
    assert result["decision"] == ("accept" if case in ("nominal", "offset") else "hold")
    assert len(result["attempts"]) == 1 + (case == "offset")
    a = result["attempts"][0]
    assert a["diagnosis"] == case
    if case == "partial":
        assert a["features"][-1] == 1 and a["features"][0] < 15.5
    if case == "broken":
        assert a["features"][3] > 0.42 and a["features"][5] > 0.38
    if case == "offset":
        assert a["action"] == "realign"
        assert result["attempts"][1]["diagnosis"] == "nominal"
        assert any(f.phase == "Withdraw" for f in result["frames"])
    assert result["frames"][-1].phase == result["decision"].capitalize()


@pytest.mark.parametrize(
    "index,value", list(enumerate([15.49, 26.0, 6.0, 0.41, 7.69, 0.39, 0.0]))
)
def test_guards(index, value):
    x = [16, 19, 0.23, 0.9, 8, 0.15, 1]
    assert len(FEATURES) == len(x)
    assert guard(x)[0] == "accept"
    x[index] = value
    assert guard(x)[0] != "accept"
    x[index] = float("nan")
    assert guard(x)[0] == "hold"


def test_bad_advice_cannot_authorize(monkeypatch):
    monkeypatch.setattr(sequence, "predict", lambda *_: ("nominal", 1, "accept"))
    for case in ["partial", "offset", "broken", "block", "mute"]:
        assert run(case, model=load())["decision"] == "hold"


def test_missing_target(monkeypatch):
    im = np.zeros((540, 960), np.uint8)
    monkeypatch.setattr(vision, "render", lambda *_: (im, im))
    result = run("nominal", model=load())
    assert result["decision"] == "hold"
    assert not result["frames"]


def test_stereo_pose():
    xyz = [48.0, -3.0, 490.0]
    r = [-0.08, 0.07, -0.12]
    images = vision.render(xyz, r, np.random.default_rng(123))
    point, rot, res = vision.estimate(*images)
    np.testing.assert_allclose(xyz, point, atol=0.5)
    np.testing.assert_allclose(r, rot, atol=0.025)
    assert res < 0.3
    with pytest.raises(ValueError):
        vision.estimate(*images[::-1])


def test_telemetry_finality():
    clip = json.loads((ROOT / "assets/traces.json").read_text())["cases"]["partial"]
    rows = list(records(clip))
    assert all(r["verdict"] == "pending" and r["simulated"] for r in rows[:-1])
    assert rows[-1]["verdict"] == "hold" and rows[-1]["contact"]


def test_sensor_archive():
    from forge.record import record

    data = record("offset")
    assert data["verdict"] == "accept" and data["stereo"].shape == (2, 2, 540, 960)
    assert len(data["fixture_accel"]) == 160 * len(data["signals"])
    phase = np.exp(-2j * np.pi * 3000 * np.arange(128) / 16000)
    scores = np.abs(data["audio"] @ phase) / 17
    np.testing.assert_allclose(
        scores, data["signals"][data["audio_frame"], 4], atol=1e-10
    )
