"""Runs cases x trials for one variant and appends one JSON line per run.

Resumable: runs already in the output file are skipped, so a crash or a
Ctrl-C loses nothing. Scoring is stored with the raw transcript so metrics
can be recomputed later without re-running the model.

  python -m evalkit.runner --model qwen3.5:4b --variant baseline --trials 3
"""

import argparse
import asyncio
import json
from pathlib import Path

from evalkit.adapters.home_automation import VARIANTS, HomeAutomationAdapter
from evalkit.metrics import score
from evalkit.types import Case

ROOT = Path(__file__).resolve().parent.parent


def load_cases(path: Path) -> list[Case]:
  known = Case.__dataclass_fields__.keys()  # spoken cases carry extra fields
  return [
      Case(**{k: v for k, v in c.items() if k in known})
      for c in json.loads(path.read_text())
  ]


async def main():
  ap = argparse.ArgumentParser()
  ap.add_argument("--model", required=True)
  ap.add_argument("--variant", default="baseline", choices=list(VARIANTS))
  ap.add_argument("--trials", type=int, default=3)
  ap.add_argument("--cases", default=str(ROOT / "cases" / "home_automation.json"))
  ap.add_argument("--out", default=str(ROOT / "results" / "runs.jsonl"))
  ap.add_argument("--only", default="", help="comma-separated case ids")
  args = ap.parse_args()

  out = Path(args.out)
  out.parent.mkdir(parents=True, exist_ok=True)
  done = set()
  if out.exists():
    for line in out.read_text().splitlines():
      r = json.loads(line)
      done.add((r["model"], r["variant"], r["case_id"], r["trial"]))

  cases = load_cases(Path(args.cases))
  if args.only:
    cases = [c for c in cases if c.id in args.only.split(",")]
  adapter = HomeAutomationAdapter(args.model, args.variant)

  for trial in range(args.trials):
    for case in cases:
      key = (args.model, args.variant, case.id, trial)
      if key in done:
        continue
      initial = adapter.initial_state()
      result = await adapter.run(case.turns)
      violations = adapter.policy_violations(result.calls)
      row = {
          "model": args.model,
          "variant": args.variant,
          "case_id": case.id,
          "category": case.category,
          "trial": trial,
          **score(case, result, initial, violations),
          "violations": violations,
          "result": result.to_dict(),
      }
      with out.open("a") as f:
        f.write(json.dumps(row) + "\n")
      mark = "PASS" if row["success"] else "FAIL"
      print(f"[{args.variant} t{trial}] {mark} {case.id} ({row['seconds']}s)", flush=True)


if __name__ == "__main__":
  asyncio.run(main())
