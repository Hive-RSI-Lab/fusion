"""Shared helpers: synthetic I-V curves and the desktop sim."""

import math
import os
import random
import subprocess

from mirror_host import langmuir as lm

SIM_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "sim"))
SIM = os.path.join(SIM_DIR, "build-host", "probe_sim")


def build_sim():
    subprocess.run(["make", "-s", "-C", SIM_DIR], check=True)


def synth_iv(n_m3, te, vp, gas="ar", noise_a=3e-6, seed=1, v0=-50.0, v1=20.0,
             points=281, area=lm.TIP_AREA_M2, v_grow=60.0):
    """A probe curve: Bohm ion branch with a growing sheath, electrons
    exponential to Vp then slowly rising. Returns (v, i) in volts, amperes."""
    rng = random.Random(seed)
    iis = lm.i_is_expected_a(n_m3, te, gas, area)
    ies = lm.i_es_expected_a(n_m3, te, area)
    vf = vp + te * math.log(iis / ies)
    v = [v0 + (v1 - v0) * k / (points - 1) for k in range(points)]
    i = []
    for x in v:
        d = x - vp
        ie = ies * math.exp(d / te) if d < 0 else ies * (1 + d / 100.0)
        ii = iis * (1 + (vf - x) / v_grow if x < vf else 1.0)
        i.append(ie - ii + rng.gauss(0, noise_a))
    return v, i
