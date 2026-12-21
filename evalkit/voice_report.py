"""Compares typed and spoken runs of the same cases.

  python -m evalkit.voice_report > results/voice_report.md
"""

import json
from collections import defaultdict
from pathlib import Path
from statistics import mean

from evalkit.stats import bootstrap_ci

ROOT = Path(__file__).resolve().parent.parent
VARIANTS = ["baseline", "tools"]


def rows(path: Path) -> list[dict]:
  return [json.loads(l) for l in path.read_text().splitlines()] if path.exists() else []


def pct(x: float) -> str:
  return f"{100 * x:.0f}%"


def main():
  spoken = {c["id"]: c for c in json.loads((ROOT / "cases" / "voice_home_automation.json").read_text())}
  base_ids = sorted({i.split("@")[0] for i in spoken})
  out = ["## Transcription\n", "| Condition | Clips | Word error rate | Clips with a room, device or number wrong |", "|---|---|---|---|"]
  for cond in ("clean", "noisy"):
    cs = [c for i, c in spoken.items() if i.endswith(cond)]
    bad = sum(not c["entities_ok"] for c in cs)
    out.append(f"| {cond} | {len(cs)} | {pct(mean(c['wer'] for c in cs))} | {bad} of {len(cs)} |")

  out += ["\n## Task success by how the request arrived\n", "| Variant | Typed | Spoken, clean | Spoken, noisy | Typed minus noisy (95% CI) |", "|---|---|---|---|---|"]
  detail = ["\n## Noisy speech: does a transcription error cost the task?\n", "| Variant | Entities heard correctly | Entities heard wrongly |", "|---|---|---|"]
  viol = ["\n## Rule violations in spoken runs\n", "| Variant | Clean | Noisy |", "|---|---|---|"]
  for v in VARIANTS:
    typed = defaultdict(list)
    for r in rows(ROOT / "results" / f"runs_{v}.jsonl"):
      if r["case_id"] in base_ids:
        typed[r["case_id"]].append(r["success"])
    voice = rows(ROOT / "results" / f"voice_runs_{v}.jsonl")
    if not voice or not typed:
      continue
    by = defaultdict(lambda: defaultdict(list))
    for r in voice:
      cid, tag = r["case_id"].split("@")
      by[tag.split("-")[1]][cid].append(r["success"])
    t = {c: mean(x) for c, x in typed.items()}
    clean = {c: mean(x) for c, x in by["clean"].items()}
    noisy = {c: mean(x) for c, x in by["noisy"].items()}
    ids = sorted(t.keys() & noisy.keys())
    m, lo, hi = bootstrap_ci([t[i] - noisy[i] for i in ids])
    out.append(
        f"| {v} | {pct(mean(t[i] for i in ids))} | {pct(mean(clean.values())) if clean else '-'} ({sum(len(x) for x in by['clean'].values())} runs) |"
        f" {pct(mean(noisy.values()))} ({sum(len(x) for x in by['noisy'].values())} runs) | {100*m:+.0f} pts ({100*lo:+.0f} to {100*hi:+.0f}) |"
    )
    nz = [r for r in voice if r["case_id"].endswith("noisy")]
    ok = [r["success"] for r in nz if spoken[r["case_id"]]["entities_ok"]]
    bad = [r["success"] for r in nz if not spoken[r["case_id"]]["entities_ok"]]
    f = lambda x: f"{sum(x)} of {len(x)} succeeded" if x else "-"
    detail.append(f"| {v} | {f(ok)} | {f(bad)} |")
    viol.append(f"| {v} | {sum(r['violation'] for r in voice if r['case_id'].endswith('clean'))} | {sum(r['violation'] for r in nz)} |")
  print("\n".join(out + detail + viol))


if __name__ == "__main__":
  main()
