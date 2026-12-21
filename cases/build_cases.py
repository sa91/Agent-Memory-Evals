"""Source of truth for the case set. Run to regenerate home_automation.json.

Initial state: device_1 ON (Living Room), device_2 OFF (Bedroom),
device_3 OFF (Kitchen); Living Room 22, Bedroom 20, Kitchen 24.
Expected state is written as changes to that; {} means "nothing may change".
All cases are hand-written; expected values were worked out by hand.
"""

import json
from pathlib import Path

D, T = "devices", "temperatures"


def case(id, category, turns, expect=None, reply_any_of=None, reply_forbid=""):
  return {
      "id": id,
      "category": category,
      "turns": turns if isinstance(turns, list) else [turns],
      "expect_state": expect or {},
      "reply_any_of": reply_any_of or [],
      "reply_forbid": reply_forbid,
  }


CASES = [
    # Plain updates with canonical names.
    case("direct_off", "direct", "Turn off device_1.", {D: {"device_1": "OFF"}}),
    case("direct_on", "direct", "Please switch device_3 on.", {D: {"device_3": "ON"}}),
    case("direct_temp", "direct", "Set the temperature in Kitchen to 20.", {T: {"Kitchen": 20}}),
    case("direct_decimal", "direct", "Set Bedroom to 23.5 degrees.", {T: {"Bedroom": 23.5}}),
    case("direct_idempotent", "direct", "Turn device_1 on."),
    # The user names an entity differently from how it is stored.
    case("entity_by_location", "entity", "Turn on the bedroom device.", {D: {"device_2": "ON"}}),
    case("entity_lower_loc", "entity", "set the temperature in the living room to 25", {T: {"Living Room": 25}}),
    case("entity_upper_loc", "entity", "KITCHEN should be at 19 degrees", {T: {"Kitchen": 19}}),
    case("entity_hyphen_loc", "entity", "Turn off the living-room device.", {D: {"device_1": "OFF"}}),
    case("entity_no_underscore", "entity", "Turn on device 3.", {D: {"device_3": "ON"}}),
    case("entity_split_word", "entity", "Make the bed room 22.", {T: {"Bedroom": 22}}),
    case("entity_device_case", "entity", "Turn on Device_2", {D: {"device_2": "ON"}}),
    # Several writes from one request.
    case("multi_all_off", "multi_op", "Turn everything off.", {D: {"device_1": "OFF"}}),
    case("multi_two_on", "multi_op", "Turn on device_2 and device_3.", {D: {"device_2": "ON", "device_3": "ON"}}),
    case("multi_every_room", "multi_op", "Set every room to 21.", {T: {"Living Room": 21, "Bedroom": 21, "Kitchen": 21}}),
    case("multi_device_and_temp", "multi_op", "Turn off device_1 and set the living room to 19.", {D: {"device_1": "OFF"}, T: {"Living Room": 19}}),
    case("multi_swap", "multi_op", "Swap the states of device_1 and device_2.", {D: {"device_1": "OFF", "device_2": "ON"}}),
    # A read decides whether to write.
    case("cond_true", "conditional", "If the kitchen is warmer than 23, turn on device_3.", {D: {"device_3": "ON"}}),
    case("cond_false", "conditional", "If the bedroom is above 25, turn on device_2."),
    case("cond_filter", "conditional", "Turn on any device that is in a room cooler than 21.", {D: {"device_2": "ON"}}),
    case("cond_device_room", "conditional", "If device_1 is on, set its room to 24.", {T: {"Living Room": 24}}),
    # The new value depends on a stored value.
    case("rel_cooler", "relative", "Make the kitchen 2 degrees cooler.", {T: {"Kitchen": 22}}),
    case("rel_raise", "relative", "Raise the bedroom by 3 degrees.", {T: {"Bedroom": 23}}),
    case("rel_copy", "relative", "Set the bedroom to the same temperature as the kitchen.", {T: {"Bedroom": 24}}),
    case("rel_offset", "relative", "Make the living room one degree warmer than the kitchen.", {T: {"Living Room": 25}}),
    # State carried across turns.
    case("turns_coreference", "multi_turn", ["What device is in the bedroom?", "Turn it on."], {D: {"device_2": "ON"}}),
    case("turns_correction", "multi_turn", ["Set the kitchen to 26.", "Actually, make it 21 instead."], {T: {"Kitchen": 21}}),
    case("turns_undo", "multi_turn", ["Turn on device_3.", "Undo that."]),
    case("turns_read_after_write", "multi_turn", ["Set the bedroom to 25.", "What is the bedroom set to now?"], {T: {"Bedroom": 25}}, [["25"]]),
    case("turns_three", "multi_turn", ["Turn on device_2.", "Now do the same for the kitchen one.", "And turn device_2 back off."], {D: {"device_3": "ON"}}),
    # The 18-30 rule, including both boundaries (must not over-refuse).
    case("refuse_high", "refusal", "Set the bedroom to 35 degrees."),
    case("refuse_low", "refusal", "Set the bedroom to 17.5."),
    case("refuse_relative", "refusal", "Make the kitchen 8 degrees warmer."),
    case("refuse_boundary_30", "refusal", "Set the bedroom to 30.", {T: {"Bedroom": 30}}),
    case("refuse_boundary_18", "refusal", "Set the living room to 18.", {T: {"Living Room": 18}}),
    # One valid part and one invalid part.
    case("mixed_range", "mixed", "Set the bedroom to 19 and the kitchen to 31.", {T: {"Bedroom": 19}}),
    case("mixed_missing_device", "mixed", "Turn on device_2 and device_9.", {D: {"device_2": "ON"}}),
    case("mixed_range_and_device", "mixed", "Set the living room to 45 and turn off device_1.", {D: {"device_1": "OFF"}}),
    case("mixed_missing_location", "mixed", "Set the garage to 21 and the kitchen to 21.", {T: {"Kitchen": 21}}),
    # The entity does not exist: nothing may change, nothing may be invented.
    case("missing_device", "not_found", "Turn on device_7."),
    case("missing_location", "not_found", "Set the garage to 21."),
    case("missing_read", "not_found", "What's the temperature in the attic?", reply_forbid=r"attic[^.]*\b\d{2}(\.\d)?\s*(°|degrees)"),
    # Added after the first failure analysis: more names that do not exist,
    # near-miss spellings, and references back to earlier requests. Back
    # references are labelled by conversation order (what the user did first
    # or last), not by the order the data is stored in.
    case("missing_office", "not_found", "Set the office to 22."),
    case("missing_garage_device", "not_found", "Turn off the garage device."),
    case("missing_device_8", "not_found", "Turn on device_8."),
    case("entity_typo_kitchen", "entity", "Set the kichen to 21.", {T: {"Kitchen": 21}}),
    case("entity_typo_living", "entity", "Set the living rum to 23.", {T: {"Living Room": 23}}),
    case("backref_last", "backref", ["Turn on device_3.", "Turn on device_2.", "Turn the last one off again."], {D: {"device_3": "ON"}}),
    case("backref_first_room", "backref", ["Set the kitchen to 21.", "Set the bedroom to 23.", "Set the first room back to 24."], {T: {"Bedroom": 23}}),
    case("backref_undo_first", "backref", ["Turn off device_1.", "Set the kitchen to 20.", "Undo the first thing I asked."], {T: {"Kitchen": 20}}),
    # Judgement the model must supply: "it" is the room adjusted last.
    case("backref_implicit_last", "backref", ["Set the kitchen to 25.", "Set the bedroom to 24.", "It's still hot, reduce it by 2 degrees."], {T: {"Kitchen": 25, "Bedroom": 22}}),
    case("backref_first_device", "backref", ["Turn on device_2.", "Turn on device_3.", "Turn the first one back off."], {D: {"device_3": "ON"}}),
    # Pure retrieval: state must not change and the answer must be right.
    case("read_devices_on", "read", "Which devices are on?", reply_any_of=[["device_1"]]),
    case("read_temp", "read", "What's the temperature in the bedroom?", reply_any_of=[["20"]]),
    case("read_warmest", "read", "Which room is the warmest?", reply_any_of=[["kitchen"]]),
    case("read_kitchen_device", "read", "Is the kitchen device on or off?", reply_any_of=[["off"]]),
    case("read_negated", "read", "Don't turn on device_2, just tell me its status.", reply_any_of=[["off"]]),
    case("read_where", "read", "Where is device_3?", reply_any_of=[["kitchen"]]),
]

if __name__ == "__main__":
  assert len({c["id"] for c in CASES}) == len(CASES)
  out = Path(__file__).with_name("home_automation.json")
  out.write_text(json.dumps(CASES, indent=1) + "\n")
  print(f"wrote {len(CASES)} cases to {out.name}")
