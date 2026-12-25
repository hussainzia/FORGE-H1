"""Parametric fixed torso, Y up. All lengths in metres, angles in radians."""

from xml.etree import ElementTree as ET

import mujoco as mj
import numpy as np

from . import ROOT

XML = ROOT / "assets/h1.xml"
AXIS = {"x": "1 0 0", "y": "0 1 0", "z": "0 0 1"}


def nums(seq):
    return " ".join(f"{v:.7g}" for v in seq)


def build():
    doc = ET.Element("mujoco", model="FORGE-H1")
    add = ET.SubElement
    add(doc, "compiler", angle="radian", autolimits="true")
    add(doc, "option", gravity="0 -9.81 0", timestep="0.002", integrator="implicitfast")
    defaults = add(doc, "default")
    add(defaults, "geom", type="box", rgba=".8 .84 .9 1", contype="0", conaffinity="0")
    w = add(doc, "worldbody")
    add(w, "light", pos="0 3 1.5", dir="0 -1 -.5")
    add(w, "camera", name="operator", pos="0 1.32 2.2", xyaxes="1 0 0 0 1 -.07")
    motors = add(doc, "actuator")
    dark = ".09 .13 .18 1"

    def part(parent, name, at, axes, lim, size, pos, mass, kp, effort):
        body = add(parent, "body", name=name, pos=nums(at))
        for axis, (lo, hi) in zip(axes, lim, strict=True):
            tag = name + "_" + axis
            add(
                body,
                "joint",
                name=tag,
                axis=AXIS[axis],
                range=nums([lo, hi]),
                armature=str(kp * 0.00002),
                damping=str(kp * 0.002),
            )
            add(
                motors,
                "position",
                joint=tag,
                name=tag,
                ctrlrange=nums([lo, hi]),
                kp=str(kp),
                kv=str(kp * 0.05),
                forcerange=nums([-effort, effort]),
            )
        add(body, "geom", size=nums(size), pos=nums(pos), mass=str(mass))
        return body

    add(w, "geom", pos="0 .34 0", size=".14 .34 .115", rgba=dark)
    add(w, "geom", pos="0 .762 .41", size=".59 .018 .235", rgba=dark)
    torso = part(
        w,
        "spine",
        (0, 0.68, 0),
        "yxz",
        [(-0.6, 0.6)] * 3,
        (0.15, 0.19, 0.092),
        (0, 0.405, 0),
        13,
        3000,
        150,
    )
    add(torso, "geom", pos="0 .12 0", size=".092 .12 .074", mass="3", rgba=dark)
    head = part(
        torso,
        "head",
        (0, 0.725, 0.012),
        "yx",
        [(-1.1, 1.1), (-0.55, 0.85)],
        (0.115, 0.085, 0.09),
        (0, 0.09, 0),
        2,
        150,
        12,
    )
    add(head, "geom", pos="0 .089 .072", size=".105 .053 .033", rgba=dark, mass=".1")
    for sign, side in [(-1, "R"), (1, "L")]:
        add(
            head,
            "camera",
            name="eye" + side,
            pos=nums([sign * 0.041, 0.09, 0.11]),
            xyaxes="-1 0 0 0 1 0",
        )
        jlim = [(-3.0, 3.0)] * 3
        upper = part(
            torso,
            side + "Arm",
            (sign * 0.251, 0.57, 0),
            "yxz",
            jlim,
            (0.056, 0.156, 0.055),
            (0, -0.156, 0),
            1.85,
            1350,
            68,
        )
        add(upper, "geom", type="sphere", size=".086", rgba=dark, mass=".38")
        lower = part(
            upper,
            side + "Elbow",
            (0, -0.312, 0),
            "x",
            [(-2.68, -0.06)],
            (0.046, 0.15, 0.044),
            (0, -0.15, 0),
            1.12,
            800,
            45,
        )
        add(lower, "geom", type="sphere", size=".064", rgba=dark, mass=".17")
        wrist = part(
            lower,
            side + "Palm",
            (0, -0.3, 0),
            "yzx",
            jlim,
            (0.032, 0.048, 0.046),
            (-sign * 0.018, 0, 0),
            0.43,
            320,
            16,
        )
        add(wrist, "site", name=side + "Tcp", pos="0 0 0", size=".005")
        for n in range(3):
            r = -sign
            top = 1 if n < 2 else -1
            finger = part(
                wrist,
                side + str(n) + "Base",
                (r * 0.045, top * 0.035, [-0.018, 0.018, 0][n]),
                "z",
                [(-1.1, 1.1)],
                (0.020, 0.007, 0.008),
                (r * 0.020, 0, 0),
                0.031,
                8,
                1.2,
            )
            tip = part(
                finger,
                side + str(n) + "Tip",
                (r * 0.04, 0, 0),
                "z",
                [(-1.2, 1.2)],
                (0.018, 0.007, 0.008),
                (r * 0.018, 0, 0),
                0.022,
                7,
                1.0,
            )
            add(
                tip,
                "site",
                name=side + str(n) + "Pad",
                pos=nums([r * 0.025, -top * 0.007, 0]),
                size=".003",
            )
    ET.indent(doc)
    ET.ElementTree(doc).write(XML, encoding="unicode")
    model = mj.MjModel.from_xml_path(str(XML))
    home = seed(model)
    home = solve(model, mj.MjData(model), home, targets(132, 0, 0))[0]
    add(add(doc, "keyframe"), "key", name="ready", qpos=nums(home), ctrl=nums(home))
    ET.indent(doc)
    ET.ElementTree(doc).write(XML, encoding="unicode")


def seed(m):
    q = np.zeros(m.nq)
    for sign, s in [(-1, "R"), (1, "L")]:
        q[m.joint(s + "Arm_y").id : m.joint(s + "Arm_y").id + 7] = [
            -sign * 0.72,
            -0.1,
            sign * 0.79,
            -1.5,
            sign * 0.77,
            sign * 0.7,
            1.6,
        ]
        for i in range(3):
            a = sign * (1 if i < 2 else -1)
            q[m.joint(s + str(i) + "Base_z").id] = a * 0.16
            q[m.joint(s + str(i) + "Tip_z").id] = -a * 0.16
    return q


def targets(gap, depth, offset):
    return [
        np.array(
            [
                -0.153 + (depth - gap) * 0.001,
                1.02 + offset * 0.001 + gap * 0.00041,
                0.418 - gap * 0.00062,
            ]
        ),
        np.array([0.137, 1.02, 0.418]),
    ]


def solve(model, d, q, goals):
    """Damped resolved-rate IK. Fix palm attitude to the insertion frame."""
    q = q.copy()
    J = np.zeros((6, model.nv))
    errors = []
    for side, target in zip("RL", goals, strict=True):
        idx = model.joint(side + "Arm_y").id
        col = slice(idx, idx + 7)
        site = model.site(side + "Tcp").id
        for _ in range(60):
            d.qpos[:] = q
            mj.mj_fwdPosition(model, d)
            diff = target - d.site_xpos[site]
            rot = np.empty(4)
            mj.mju_mat2Quat(rot, d.site_xmat[site])
            omega = np.empty(3)
            mj.mju_quat2Vel(omega, rot, 1.0)
            err = np.r_[diff, -0.22 * omega]
            if np.linalg.norm(err) < 2e-6:
                break
            mj.mj_jacSite(model, d, J[:3], J[3:], site)
            a = J[:, col].copy()
            a[3:] *= 0.22
            dq = a.T @ np.linalg.solve(a @ a.T + 0.000025 * np.eye(6), err)
            q[col] = np.clip(q[col] + np.clip(dq, -0.2, 0.2), *model.jnt_range[col].T)
        errors.append(float(np.linalg.norm(err)))
    if max(errors) > 0.00015:
        raise RuntimeError(f"IK residual {errors} at {goals}, {q}")
    return q, max(errors)


def hierarchy(m):
    return [
        {
            "name": m.body(i).name,
            "parent": m.body(m.body_parentid[i]).name,
            "p": m.body_pos[i].tolist(),
            "joints": [m.joint(j).name for j in range(m.njnt) if m.jnt_bodyid[j] == i],
        }
        for i in range(1, m.nbody)
    ]


if __name__ == "__main__":
    build()
