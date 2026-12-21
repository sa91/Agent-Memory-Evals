"""Statistics for comparing variants on the same cases.

Trials of one case are not independent, so the unit of resampling is the
case, never the single run.
"""

import random
from math import comb
from statistics import mean


def case_rates(rows: list[dict], metric: str = "success") -> dict[str, float]:
  """Per-case mean of a metric across trials."""
  by_case: dict[str, list[float]] = {}
  for r in rows:
    by_case.setdefault(r["case_id"], []).append(float(r[metric]))
  return {k: mean(v) for k, v in by_case.items()}


def bootstrap_ci(values: list[float], n: int = 10000, seed: int = 0, alpha: float = 0.05):
  """Percentile bootstrap CI for the mean of per-case values."""
  rng = random.Random(seed)
  k = len(values)
  means = sorted(mean(rng.choices(values, k=k)) for _ in range(n))
  return mean(values), means[int(n * alpha / 2)], means[int(n * (1 - alpha / 2)) - 1]


def paired_diff_ci(a: dict[str, float], b: dict[str, float], **kw):
  """CI for mean(b - a) over the cases both variants ran."""
  ids = sorted(a.keys() & b.keys())
  return bootstrap_ci([b[i] - a[i] for i in ids], **kw)


def sign_test(a: dict[str, float], b: dict[str, float]):
  """Exact two-sided sign test on cases where the variants differ.

  With one trial per case this is McNemar's exact test.
  Returns (cases where b is better, cases where a is better, p-value).
  """
  ids = a.keys() & b.keys()
  better = sum(b[i] > a[i] for i in ids)
  worse = sum(b[i] < a[i] for i in ids)
  n = better + worse
  if n == 0:
    return 0, 0, 1.0
  tail = sum(comb(n, i) for i in range(min(better, worse) + 1)) / 2**n
  return better, worse, min(1.0, 2 * tail)
