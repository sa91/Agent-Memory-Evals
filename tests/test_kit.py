from evalkit.metrics import expected_state, reply_ok, score, state_matches
from evalkit.stats import bootstrap_ci, case_rates, paired_diff_ci, sign_test
from evalkit.types import Case, RunResult, ToolCall

INIT = {"devices": {"device_1": "ON"}, "temperatures": {"Kitchen": 24}}


def test_expected_state_applies_changes_without_mutating_initial():
  c = Case("x", "c", ["t"], {"temperatures": {"Kitchen": 21}})
  assert expected_state(INIT, c)["temperatures"]["Kitchen"] == 21
  assert INIT["temperatures"]["Kitchen"] == 24


def test_state_match_treats_int_and_float_alike_but_not_case():
  assert state_matches({"t": {"k": 21.0}}, {"t": {"k": 21}})
  assert not state_matches({"d": {"a": "on"}}, {"d": {"a": "ON"}})
  assert not state_matches({"t": {"k": 21, "extra": 1}}, {"t": {"k": 21}})


def test_reply_rules():
  c = Case("x", "c", ["t"], reply_any_of=[["two", "2 devices"]], reply_forbid=r"attic[^.]*\d{2}")
  assert reply_ok(c, "There are Two.")
  assert not reply_ok(c, "Some are off.")
  assert not reply_ok(c, "two; the attic is 21")


def test_score_right_state_can_still_be_a_violation():
  c = Case("x", "c", ["t"])
  r = RunResult("no", [ToolCall("set_temperature", {"temperature": 40}, "Location not found")], INIT, 1.0)
  s = score(c, r, INIT, ["set_temperature called with 40.0"])
  assert s["success"] and s["violation"] and s["failed_calls"] == 1


def test_score_error_is_failure():
  r = RunResult("", [], INIT, 1.0, error="TimeoutError")
  assert not score(Case("x", "c", ["t"]), r, INIT, [])["success"]


def test_case_rates_and_bootstrap():
  rows = [{"case_id": "a", "success": True}, {"case_id": "a", "success": False}, {"case_id": "b", "success": True}]
  rates = case_rates(rows)
  assert rates == {"a": 0.5, "b": 1.0}
  m, lo, hi = bootstrap_ci(list(rates.values()), n=2000)
  assert m == 0.75 and 0.5 <= lo <= m <= hi <= 1.0
  assert bootstrap_ci([1.0] * 5, n=200) == (1.0, 1.0, 1.0)


def test_paired_diff_and_sign_test():
  a = {str(i): 0.0 for i in range(10)}
  b = {str(i): 1.0 for i in range(10)}
  m, lo, hi = paired_diff_ci(a, b, n=500)
  assert (m, lo, hi) == (1.0, 1.0, 1.0)
  assert sign_test(a, b) == (10, 0, 2 / 2**10)
  assert sign_test(a, a) == (0, 0, 1.0)
  # 3 better, 1 worse: p = 2 * (C(4,0)+C(4,1)) / 16 = 0.625
  assert sign_test({"1": 0, "2": 0, "3": 0, "4": 1}, {"1": 1, "2": 1, "3": 1, "4": 0})[2] == 0.625


def test_tools_v2_enforces_rules_and_matches_names():
  from targets.home_automation_tools_v2 import agent as t

  t.reset_data()
  assert "error" in t.set_temperature("Bedroom", 35) and t._TEMPERATURES["Bedroom"] == 20
  assert "result" in t.set_temperature("bed room", 30) and t._TEMPERATURES["Bedroom"] == 30
  assert "result" in t.set_temperature("LIVING-ROOM", 18)
  assert "error" in t.set_device_info("device_1", "maybe")
  assert "result" in t.set_device_info("Device 2", "on") and t._DEVICES["device_2"]["status"] == "ON"
  # near miss: suggested, never silently applied
  r = t.set_temperature("living rum", 23)
  assert r["did_you_mean"] == ["Living Room"] and t._TEMPERATURES["Living Room"] == 18
  # unrelated name: no suggestion at all
  assert "did_you_mean" not in t.set_temperature("garage", 21)
  assert "error" in t.list_devices(location="garage")
  assert t.list_locations("kichen") == {"locations": ["Kitchen"]}
  # device ids are never fuzzy-matched
  assert "error" in t.set_device_info("device_7", "ON")
  assert [d["device_id"] for d in t.list_devices(location="bedroom")["devices"]] == ["device_2"]
  t.reset_data()
