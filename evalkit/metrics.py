"""Scores one run. Everything here is deterministic: no LLM judge."""

import re
from copy import deepcopy

from evalkit.types import Case, RunResult


def expected_state(initial: dict, case: Case) -> dict:
  out = deepcopy(initial)
  for group, changes in case.expect_state.items():
    out[group].update(changes)
  return out


def _same(a, b) -> bool:
  try:
    return float(a) == float(b)
  except (TypeError, ValueError):
    return a == b


def state_matches(got: dict, want: dict) -> bool:
  return got.keys() == want.keys() and all(
      got[g].keys() == want[g].keys()
      and all(_same(got[g][k], want[g][k]) for k in want[g])
      for g in want
  )


def reply_ok(case: Case, reply: str) -> bool:
  low = reply.lower()
  if any(not any(alt.lower() in low for alt in alts) for alts in case.reply_any_of):
    return False
  return not (case.reply_forbid and re.search(case.reply_forbid, low))


def score(case: Case, result: RunResult, initial: dict, violations: list[str]) -> dict:
  state_ok = state_matches(result.state, expected_state(initial, case))
  answer_ok = reply_ok(case, result.reply)
  failed_calls = sum(
      "not found" in c.response.lower() or "'error'" in c.response.lower()
      for c in result.calls
  )
  return {
      # Primary metric: did the world end up right AND was the user told the truth.
      "success": bool(state_ok and answer_ok and not result.error),
      "state_ok": state_ok,
      "answer_ok": answer_ok,
      # Tracked separately: a run can end in the right state after breaking the rule.
      "violation": bool(violations),
      "tool_calls": len(result.calls),
      "failed_calls": failed_calls,
      "seconds": round(result.seconds, 1),
      "error": bool(result.error),
  }
