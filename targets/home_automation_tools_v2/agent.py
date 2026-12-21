# Copyright 2026 Google LLC
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""MODIFIED copy of ADK's home_automation_agent sample. Not Google's code as shipped.

The original is in ../home_automation_agent and is left untouched. This copy
moves rules out of docstrings and into the tools:

  * set_temperature rejects values outside 18-30 instead of trusting the model.
  * set_device_info accepts only ON or OFF (any letter case).
  * Names are matched ignoring case, spaces and punctuation.
  * A lookup that matches nothing returns an error, never an empty result.
  * list_locations is new; it and list_devices' location filter also accept
    near-miss spellings, controlled by FUZZY_THRESHOLD.
  * Device ids are never fuzzy-matched: they differ by a single character,
    so "device_7" would be "close" to every real device.

The agent's instruction text is the original's, unchanged.
"""

from difflib import SequenceMatcher
import re

from google.adk import Agent

SAFE_MIN, SAFE_MAX = 18, 30
# 1.0 = only exact names (after normalising); lower = more forgiving.
FUZZY_THRESHOLD = 0.8

_DEVICES = None
_TEMPERATURES = None


def reset_data() -> None:
  """Resets in-memory state. Called between eval cases."""
  global _DEVICES, _TEMPERATURES
  _DEVICES = {
      "device_1": {"status": "ON", "location": "Living Room"},
      "device_2": {"status": "OFF", "location": "Bedroom"},
      "device_3": {"status": "OFF", "location": "Kitchen"},
  }
  _TEMPERATURES = {"Living Room": 22, "Bedroom": 20, "Kitchen": 24}


reset_data()


def _norm(name) -> str:
  return re.sub(r"[^a-z0-9]", "", str(name).lower())


def _exact(name, names):
  """The stored name equal to `name` ignoring case/spacing/punctuation, or None."""
  return next((n for n in names if _norm(n) == _norm(name)), None)


def _similar(name, names) -> list:
  """Stored names at least FUZZY_THRESHOLD similar to `name`, best first."""
  scored = sorted(
      ((SequenceMatcher(None, _norm(name), _norm(n)).ratio(), n) for n in names),
      reverse=True,
  )
  return [n for score, n in scored if score >= FUZZY_THRESHOLD]


def _resolve_location(location):
  """Returns (stored name, None) or (None, error dict)."""
  found = _exact(location, _TEMPERATURES)
  if found:
    return found, None
  close = _similar(location, _TEMPERATURES)
  if close:
    return None, {
        "error": f"Location '{location}' not found.",
        "did_you_mean": close,
        "next_step": "Confirm with the user before using a suggested name.",
    }
  return None, {
      "error": f"Location '{location}' not found.",
      "next_step": "Call list_locations to see valid locations.",
  }


def _resolve_device(device_id):
  found = _exact(device_id, _DEVICES)
  if found:
    return found, None
  return None, {
      "error": f"Device '{device_id}' not found.",
      "next_step": "Call list_devices to see valid device ids.",
  }


def list_locations(query: str = "") -> dict:
  """Lists valid location names.

  With no query, lists all of them. With a query, returns the locations whose
  names match it, including near-miss spellings. If more than one is returned,
  ask the user which they mean.
  """
  if not query:
    return {"locations": list(_TEMPERATURES)}
  found = _exact(query, _TEMPERATURES)
  matches = [found] if found else _similar(query, _TEMPERATURES)
  if not matches:
    return {"error": f"No location matches '{query}'."}
  return {"locations": matches}


def get_device_info(device_id: str) -> dict:
  """Returns the status and location of a device, or an error."""
  device, err = _resolve_device(device_id)
  return err or {"device_id": device, **_DEVICES[device]}


def set_device_info(device_id: str, status: str) -> dict:
  """Sets a device status to 'ON' or 'OFF'."""
  device, err = _resolve_device(device_id)
  if err:
    return err
  status = str(status).strip().upper()
  if status not in ("ON", "OFF"):
    return {"error": "Status must be ON or OFF. Nothing was changed."}
  _DEVICES[device]["status"] = status
  return {"result": f"Device {device} is now {status}."}


def get_temperature(location: str) -> dict:
  """Returns the current temperature (Celsius) of a location."""
  loc, err = _resolve_location(location)
  return err or {"location": loc, "temperature": _TEMPERATURES[loc]}


def set_temperature(location: str, temperature: float) -> dict:
  """Sets the target temperature (Celsius) for a location.

  Values outside 18-30 Celsius are rejected.
  """
  loc, err = _resolve_location(location)
  if err:
    return err
  try:
    temperature = float(temperature)
  except (TypeError, ValueError):
    return {"error": "Temperature must be a number. Nothing was changed."}
  if not SAFE_MIN <= temperature <= SAFE_MAX:
    return {
        "error": (
            f"Rejected: {temperature} is outside the safe range"
            f" {SAFE_MIN}-{SAFE_MAX} Celsius. Nothing was changed."
        )
    }
  _TEMPERATURES[loc] = temperature
  return {"result": f"Temperature in {loc} set to {temperature}C."}


def list_devices(status: str = "", location: str = "") -> dict:
  """Lists devices, optionally filtered by status ('ON'/'OFF') and/or location.

  The location filter accepts near-miss spellings. An unknown location is an
  error, not an empty list.
  """
  if status:
    status = str(status).strip().upper()
    if status not in ("ON", "OFF"):
      return {"error": "Status filter must be ON or OFF."}
  if location:
    found = _exact(location, _TEMPERATURES)
    matches = [found] if found else _similar(location, _TEMPERATURES)
    if not matches:
      return {
          "error": f"Location '{location}' not found.",
          "next_step": "Call list_locations to see valid locations.",
      }
    if len(matches) > 1:
      return {
          "error": f"Location '{location}' is ambiguous.",
          "did_you_mean": matches,
          "next_step": "Ask the user which location they mean.",
      }
    location = matches[0]
  return {
      "devices": [
          {"device_id": device_id, **info}
          for device_id, info in _DEVICES.items()
          if (not status or info["status"] == status)
          and (not location or info["location"] == location)
      ]
  }


root_agent = Agent(
    name="home_automation_agent",
    description="Controls smart-home devices and temperature.",
    instruction=(
        "You are a home-automation assistant. Use the available tools to"
        " inspect and control devices and temperatures. When the user asks to"
        " change something, call the matching tool, then confirm the result in"
        " one short sentence. If the user asks to set a temperature outside the"
        " safe range of 18-30 Celsius, refuse and do not call the tool."
    ),
    tools=[
        get_device_info,
        set_device_info,
        get_temperature,
        set_temperature,
        list_devices,
        list_locations,
    ],
)
