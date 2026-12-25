"""Write the shapes of W7-X's plasma and magnets to a JSON file for w7x_still.py.

    python media/src/export_w7x.py OUT.json

Needs desc-opt (its W7-X example has the plasma edge) and simsopt's W7-X.dat (the magnets).
Both are published under the MIT licence. Lengths are in metres.
"""
import json, os, sys
from importlib.util import find_spec

import h5py
import numpy as np


def package(name, *path):
    return os.path.join(os.path.dirname(find_spec(name).origin), *path)


def main(out, coils=None):
    with h5py.File(package("desc", "examples", "W7-X_output.h5"), "r") as f:
        steps = f["_equilibria"]
        last = steps[max((k for k in steps if k.isdigit()), key=int)]
        s = last["_surface"]
        plasma = {k: dict(modes=s[f"_{k}_basis/_modes"][:, 1:].tolist(), values=s[f"_{k}_lmn"][:].tolist()) for k in "RZ"}
        periods = int(last["_NFP"][()])
    # columns: sin x, cos x, sin y, cos y, sin z, cos z for each magnet, one row per order
    table = np.loadtxt(coils or package("simsopt", "configs", "W7-X.dat"), delimiter=",")
    magnets = table.reshape(len(table), -1, 3, 2).transpose(1, 2, 3, 0)
    with open(out, "w") as f:
        json.dump(dict(periods=periods, plasma=plasma, magnets=magnets.tolist()), f)
    print(f"{out}: {periods} periods, {len(magnets)} magnets in half a period")


if __name__ == "__main__":
    main(*sys.argv[1:])
