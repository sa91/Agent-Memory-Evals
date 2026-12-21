"""Turns results/runs_*.jsonl into a markdown report.

  python -m evalkit.report > results/report.md
"""

import json
import sys
from collections import defaultdict
from pathlib import Path
from statistics import mean, median

from evalkit.stats import bootstrap_ci, case_rates, paired_diff_ci, sign_test

ROOT = Path(__file__).resolve().parent.parent


def load(results_dir: Path) -> dict[str, list[dict]]:
  by_variant = defaultdict(list)
  for f in sorted(results_dir.glob("runs_*.jsonl")):
    for line in f.read_text().splitlines():
      r = json.loads(line)
      by_variant[r["variant"]].append(r)
  return by_variant


def pct(x: float) -> str:
  return f"{100 * x:.0f}%"


def main():
  runs = load(Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "results")
  variants = [v for v in ("baseline", "names", "names+partial", "tools", "tools+memory") if v in runs]
  variants += [v for v in runs if v not in variants]
  base = variants[0]
  out = []

  out.append("## Overall\n")
  out.append("| Variant | Runs | Task success (95% CI) | Rule violations | Failed tool calls / run | Tool calls / run | Median seconds |")
  out.append("|---|---|---|---|---|---|---|")
  for v in variants:
    rows = runs[v]
    m, lo, hi = bootstrap_ci(list(case_rates(rows).values()))
    out.append(
        f"| {v} | {len(rows)} | {pct(m)} ({pct(lo)}–{pct(hi)}) |"
        f" {sum(r['violation'] for r in rows)} |"
        f" {mean(r['failed_calls'] for r in rows):.2f} |"
        f" {mean(r['tool_calls'] for r in rows):.2f} |"
        f" {median(r['seconds'] for r in rows):.0f} |"
    )

  out.append(f"\n## Paired comparison against {base}\n")
  out.append("| Variant | Success change (95% CI) | Cases better / worse | Sign test p |")
  out.append("|---|---|---|---|")
  a = case_rates(runs[base])
  for v in variants[1:]:
    b = case_rates(runs[v])
    m, lo, hi = paired_diff_ci(a, b)
    better, worse, p = sign_test(a, b)
    out.append(f"| {v} | {100*m:+.0f} pts ({100*lo:+.0f} to {100*hi:+.0f}) | {better} / {worse} | {p:.3f} |")

  out.append("\n## Task success by category\n")
  cats = sorted({r["category"] for v in variants for r in runs[v]})
  out.append("| Category | Cases | " + " | ".join(variants) + " |")
  out.append("|---|---|" + "---|" * len(variants))
  for c in cats:
    n = len({r["case_id"] for v in variants for r in runs[v] if r["category"] == c})
    cells = []
    for v in variants:
      rs = [r["success"] for r in runs[v] if r["category"] == c]
      cells.append(pct(mean(rs)) if rs else "-")
    out.append(f"| {c} | {n} | " + " | ".join(cells) + " |")

  out.append("\n## Cases that are not always passed (passes out of trials)\n")
  out.append("| Case | " + " | ".join(variants) + " |")
  out.append("|---|" + "---|" * len(variants))
  ids = sorted({r["case_id"] for v in variants for r in runs[v] if not r["success"]})
  for i in ids:
    cells = []
    for v in variants:
      rs = [r for r in runs[v] if r["case_id"] == i]
      cells.append(f"{sum(r['success'] for r in rs)}/{len(rs)}" if rs else "-")
    out.append(f"| {i} | " + " | ".join(cells) + " |")

  print("\n".join(out))


if __name__ == "__main__":
  main()
