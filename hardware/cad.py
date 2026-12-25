"""Export the compliant insert and ready-pose keep-out volumes in STEP format."""

from pathlib import Path

import cadquery as cq
import mujoco as mj
import numpy as np

from forge.robot import XML

from .flexure import LENGTH, THICKNESS, WIDTH

HERE = Path(__file__).resolve().parent


def insert():
    # A 14 mm mounting tab with two M3 clearance holes. Root at x=0.
    tab = cq.Workplane("XY").box(14, WIDTH, 6).translate((-7, 0, 0))
    for y in [-3.6, 3.6]:
        tab = tab.cut(
            cq.Workplane("XY").center(-7, y).circle(1.7).extrude(5, both=True)
        )
    leaf = (
        cq.Workplane("XY").box(LENGTH, WIDTH, THICKNESS).translate((LENGTH / 2, 0, 0))
    )
    return tab.union(leaf).edges("|Z").fillet(0.65)


def envelope():
    m = mj.MjModel.from_xml_path(str(XML))
    d = mj.MjData(m)
    mj.mj_resetDataKeyframe(m, d, 0)
    mj.mj_forward(m, d)
    solids = []
    for i in range(m.ngeom):
        if m.geom_type[i] == mj.mjtGeom.mjGEOM_SPHERE:
            solid = cq.Workplane("XY").sphere(1000 * m.geom_size[i, 0])
        else:
            assert m.geom_type[i] == mj.mjtGeom.mjGEOM_BOX
            solid = cq.Workplane("XY").box(*(2000 * m.geom_size[i]))
        quat = np.zeros(4)
        mj.mju_mat2Quat(quat, d.geom_xmat[i])
        if np.linalg.norm(quat[1:]) > 1e-8:
            solid = solid.rotate(
                (0, 0, 0),
                tuple(quat[1:]),
                np.degrees(2 * np.arccos(np.clip(quat[0], -1, 1))),
            )
        solids.append(solid.translate(tuple(1000 * d.geom_xpos[i])).val())
    return cq.Compound.makeCompound(solids)


if __name__ == "__main__":
    for name, body in [("pad", insert().val()), ("layout", envelope())]:
        path = HERE / (name + ".step")
        cq.exporters.export(body, str(path))
        imported = cq.importers.importStep(str(path))
        assert all(p.isValid() for p in imported.solids().vals())
        print(path, len(imported.solids().vals()), "valid solids")
