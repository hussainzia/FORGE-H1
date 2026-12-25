"""Rectified bench cameras and a printed four-dot target. Units in mm."""

import cv2
import numpy as np

K = np.array([[1100.0, 0, 480], [0, 1100.0, 270], [0, 0, 1]])
TARGET = np.array([[-26.0, -17, 0], [26, -17, 0], [26, 17, 0], [-26, 17, 0]])
BASELINE = 82.0


def render(translation, rotation, rng):
    pair = []
    for dx in [0.0, BASELINE]:
        points = cv2.projectPoints(
            TARGET,
            np.asarray(rotation, float),
            np.array(translation, float) - [dx, 0, 0],
            K,
            None,
        )[0]
        frame = np.full((540, 960), 18, np.uint8)
        for x, y in points[:, 0]:
            cv2.circle(
                frame,
                tuple(np.rint([x * 16, y * 16]).astype(int)),
                80,
                248,
                -1,
                cv2.LINE_AA,
                shift=4,
            )
        frame = cv2.GaussianBlur(frame, (5, 5), 1.1)
        frame = cv2.add(frame, rng.integers(0, 14, size=frame.shape, dtype=np.uint8))
        pair.append(frame)
    return pair


def detect(image):
    _, _, stats, c = cv2.connectedComponentsWithStats((image > 130).astype("uint8"))
    c = c[1:][(stats[1:, 4] > 40) & (stats[1:, 4] < 130)]
    if len(c) != 4:
        raise ValueError("Target missing or ambiguous")
    upper, lower = np.split(c[c[:, 1].argsort()], 2)
    return np.vstack((upper[upper[:, 0].argsort()], lower[(-lower[:, 0]).argsort()]))


def estimate(left, right):
    a, b = detect(left), detect(right)
    if np.max(abs(a[:, 1] - b[:, 1])) > 1 or np.any(a[:, 0] <= b[:, 0]):
        raise ValueError("Rectification or disparity invalid")

    def camera(dx):
        return K @ np.column_stack((np.eye(3), [-dx, 0.0, 0.0]))

    h = cv2.triangulatePoints(camera(0), camera(BASELINE), a.T, b.T)
    xyz = (h[:3] / h[3]).T
    center = xyz.mean(axis=0)
    U, _, Vt = np.linalg.svd(TARGET.T @ (xyz - center))
    R = Vt.T @ np.diag([1.0, 1.0, np.sign(np.linalg.det(Vt.T @ U.T))]) @ U.T
    err = np.linalg.norm(TARGET @ R.T + center - xyz, axis=1).max()
    if not (err < 1.5 and 300 < center[2] < 900):
        raise ValueError("Inconsistent target geometry")
    return center, cv2.Rodrigues(R)[0].ravel(), float(err)
