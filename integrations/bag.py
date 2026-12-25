"""Native ROS 2 Humble SQLite bag and a deserialize check, without a ROS installation."""

import argparse
import json
from pathlib import Path

import numpy as np
from rosbags.rosbag2 import Reader, Writer
from rosbags.typesys import Stores, get_typestore

from forge import ROOT


def export(case, folder):
    data = json.loads((ROOT / "assets/traces.json").read_text())
    clip = data["cases"][case]
    types = get_typestore(Stores.ROS2_HUMBLE)
    jt = "sensor_msgs/msg/JointState"
    st = "std_msgs/msg/String"
    time = types.types["builtin_interfaces/msg/Time"]
    header = types.types["std_msgs/msg/Header"]
    frames = clip["frames"]
    with Writer(folder, version=8) as w:
        joints = w.add_connection("/forge/sim/joint_states", jt, typestore=types)
        status = w.add_connection("/forge/sim/inspection", st, typestore=types)
        for f in frames:
            ns = 1_000_000_000 + round(f[0] * 1e9)
            msg = types.types[jt](
                header(time(*divmod(ns, 10**9)), "forge_base"),
                data["joints"],
                np.array(f[9]),
                np.array([], float),
                np.array(f[10]),
            )
            w.write(joints, ns, types.serialize_cdr(msg, jt))
            flags = {
                "phase": f[1],
                "axial_N": f[5],
                "contact": bool(f[8]),
                "depth_mm": f[4],
                "simulated": True,
            }
            w.write(
                status, ns, types.serialize_cdr(types.types[st](json.dumps(flags)), st)
            )
    with Reader(folder) as r:
        count = 0
        for c, stamp, raw in r.messages():
            msg = types.deserialize_cdr(raw, c.msgtype)
            if c.msgtype == jt:
                assert msg.name == data["joints"]
                np.testing.assert_allclose(msg.position, frames[count][9])
                count += 1
        assert count == len(frames)
    print(f"Checked {count} joint states in {folder}")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("case")
    p.add_argument("folder", type=Path)
    args = p.parse_args()
    args.folder.parent.mkdir(exist_ok=True, parents=True)
    export(args.case, args.folder)
