"""Small deflection Euler–Bernoulli FEA for a rectangular compliant pad tongue.
Millimetres and newtons. Root-to-tip only, excluding the mounting tab and fillet.
"""

import numpy as np

LENGTH, WIDTH, THICKNESS = 32.0, 14.0, 3.2
MODULUS = 2400.0  # MPa, assumed homogeneous polymer
LOAD = 4.0  # transverse load on one pad, N


def bending(
    n=16, load=LOAD, length=LENGTH, width=WIDTH, thickness=THICKNESS, E=MODULUS
):
    if n < 1 or min(length, width, thickness, E) <= 0:
        raise ValueError("Positive dimensions and stiffness required")
    I = width * thickness**3 / 12
    l = length / n
    k = (
        E
        * I
        / l**3
        * np.array(
            [
                [12, 6 * l, -12, 6 * l],
                [6 * l, 4 * l * l, -6 * l, 2 * l * l],
                [-12, -6 * l, 12, -6 * l],
                [6 * l, 2 * l * l, -6 * l, 4 * l * l],
            ]
        )
    )
    K = np.zeros((2 * n + 2, 2 * n + 2))
    for i in range(n):
        s = slice(2 * i, 2 * i + 4)
        K[s, s] += k
    f = np.zeros(len(K))
    f[-2] = load
    u = np.zeros_like(f)
    u[2:] = np.linalg.solve(K[2:, 2:], f[2:])
    mom = (K @ u)[1]
    return {
        "tip_mm": float(u[-2]),
        "theory_mm": load * length**3 / (3 * E * I),
        "root_MPa": abs(float(mom)) * thickness / (2 * I),
        "slope_rad": float(u[-1]),
        "lateral_N_mm": 3 * E * I / length**3,
        "axial_N_mm": E * width * thickness / length,
    }


if __name__ == "__main__":
    for n in [1, 4, 16, 32]:
        print(n, bending(n))
