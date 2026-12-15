"""Counting statistics for a weak neutron signal on a low background."""

import math
from statistics import NormalDist

# One-sided tail probabilities of 3 and 5 standard deviations.
P_3SIGMA = 1.349898e-3
P_5SIGMA = 2.866516e-7


def binom_sf(k, n, q):
    """P(X >= k) for X ~ Binomial(n, q), summed exactly in log space."""
    if k <= 0:
        return 1.0
    if k > n or q <= 0.0:
        return 0.0
    if q >= 1.0:
        return 1.0

    def logpmf(i):
        return (math.lgamma(n + 1) - math.lgamma(i + 1) - math.lgamma(n - i + 1)
                + i * math.log(q) + (n - i) * math.log1p(-q))

    mode = int((n + 1) * q)
    term = math.exp(logpmf(k))
    total = term
    for i in range(k, n):
        term *= (n - i) / (i + 1) * q / (1.0 - q)
        total += term
        if i > mode and term < total * 1e-17:
            break
    if term == 0.0 and k <= mode:       # first term underflowed below the bulk
        return 1.0
    return min(1.0, total)


def p_excess(n_on, t_on, n_off, t_off):
    """Probability of an on-window excess this large if both windows have the
    same Poisson rate (conditional binomial test, exact, one-sided)."""
    if t_on <= 0 or t_off <= 0:
        return 1.0
    return binom_sf(n_on, n_on + n_off, t_on / (t_on + t_off))


def sigma_of_p(p):
    """The one-sided Gaussian z with tail probability p."""
    if p >= 1.0:
        return 0.0
    if p < 1e-300:
        return 37.0
    return max(0.0, -NormalDist().inv_cdf(p))


def li_ma(n_on, t_on, n_off, t_off):
    """Li & Ma (1983) equation 17 significance, signed."""
    if t_on <= 0 or t_off <= 0 or n_on + n_off == 0:
        return 0.0
    a = t_on / t_off
    total = n_on + n_off
    s = 0.0
    if n_on:
        s += n_on * math.log((1 + a) / a * n_on / total)
    if n_off:
        s += n_off * math.log((1 + a) * n_off / total)
    z = math.sqrt(2.0 * max(0.0, s))
    return z if n_on >= a * n_off else -z


def net_rate(n_on, t_on, n_off, t_off):
    """Background-subtracted rate and its 1-sigma Poisson error, per second."""
    rate = n_on / t_on - n_off / t_off
    err = math.sqrt(n_on / t_on ** 2 + n_off / t_off ** 2)
    return rate, err


def gamma_q(a, x):
    """Regularised upper incomplete gamma Q(a, x)."""
    if x <= 0:
        return 1.0
    head = math.exp(-x + a * math.log(x) - math.lgamma(a))
    if x < a + 1:                       # series for P
        term = 1.0 / a
        total = term
        for n in range(1, 10000):
            term *= x / (a + n)
            total += term
            if term < total * 1e-15:
                break
        return max(0.0, 1.0 - total * head)
    b = x + 1 - a                       # continued fraction for Q
    c = 1e300
    d = 1.0 / b
    h = d
    for i in range(1, 10000):
        an = -i * (i - a)
        b += 2
        d = an * d + b
        d = 1.0 / (d if abs(d) > 1e-300 else 1e-300)
        c = b + an / c
        c = c if abs(c) > 1e-300 else 1e-300
        h *= d * c
        if abs(d * c - 1.0) < 1e-15:
            break
    return min(1.0, h * head)


def dispersion_p(counts, min_mean=5.0):
    """Index-of-dispersion test on equal-length bins. A small value means the
    counts scatter more than Poisson: interference, or a rate that moved.

    Neighbouring bins are merged until they average min_mean counts, because
    the chi-squared approximation raises false alarms on near-empty bins.
    Returns (variance/mean, p); (None, 1.0) when there is too little to test."""
    total = sum(counts)
    if not counts or total <= 0:
        return None, 1.0
    width = max(1, math.ceil(min_mean * len(counts) / total))
    counts = [sum(counts[i:i + width])
              for i in range(0, len(counts) - width + 1, width)]
    n = len(counts)
    if n < 5:
        return None, 1.0
    mean = sum(counts) / n
    if mean == 0:
        return None, 1.0
    chi2 = sum((c - mean) ** 2 for c in counts) / mean
    return chi2 / (n - 1), gamma_q((n - 1) / 2.0, chi2 / 2.0)
