"""Adapter for ADK's home_automation_agent sample (copied unmodified to targets/).

Each variant is one isolated change from the one before it:
  baseline         the sample as shipped
  names            + instruction lists the valid names
  names+partial    + instruction on multi-part requests
  tools            modified tools (targets/home_automation_tools_v2), original instruction
  tools+memory     + a request log kept in session state and shown to the model
"""

import asyncio
import copy
import os
import time

from google.adk import Agent
from google.adk.agents.run_config import RunConfig
from google.adk.models.lite_llm import LiteLlm
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types

from evalkit.types import RunResult, ToolCall
from targets.home_automation_agent import agent as sample
from targets.home_automation_tools_v2 import agent as tools_v2

os.environ.setdefault("OLLAMA_API_BASE", "http://localhost:11434")

_NAMES = (
    " Valid locations, spelled exactly: 'Living Room', 'Bedroom', 'Kitchen'."
    " Valid device ids: 'device_1', 'device_2', 'device_3'. Always pass these"
    " exact spellings to tools, whatever spelling the user uses."
)
_PARTIAL = (
    " If a request has several parts, carry out every part that is valid and"
    " refuse only the parts that are not."
)

_MEMORY = (
    " A numbered 'Request log' of this user's requests, and the changes made"
    " for each, is appended below. When the user refers back to something"
    " ('the first one', 'the last device', 'that', 'undo that', 'do the"
    " same'), resolve it against that log, in the order the user made the"
    " requests, never against the order of stored data or of tool results."
    " If two readings are still plausible, ask the user which they mean."
)

# name -> (target module, text added to its instruction, keep a request log)
VARIANTS = {
    "baseline": (sample, "", False),
    "names": (sample, _NAMES, False),
    "names+partial": (sample, _NAMES + _PARTIAL, False),
    "tools": (tools_v2, "", False),
    "tools+memory": (tools_v2, _MEMORY, True),
}

_WRITE_TOOLS = ("set_device_info", "set_temperature")


def _log_request(ctx):
  """before_agent: start a log entry for the user's new message."""
  text = " ".join(p.text for p in (ctx.user_content.parts or []) if p.text)
  log = copy.deepcopy(ctx.state.get("request_log", []))
  log.append({"user": text, "changes": []})
  ctx.state["request_log"] = log


def _log_change(tool, args, tool_context, tool_response):
  """after_tool: record a write that succeeded under the current request."""
  if tool.name in _WRITE_TOOLS and "error" not in str(tool_response).lower():
    log = copy.deepcopy(tool_context.state.get("request_log", []))
    if log:
      log[-1]["changes"].append(
          f"{tool.name}({', '.join(str(v) for v in args.values())})"
      )
      tool_context.state["request_log"] = log


def _show_log(ctx, llm_request):
  """before_model: append the log to the instruction for this call."""
  lines = [
      f"{i}. user: {e['user']!r} -> changes: {', '.join(e['changes']) or 'none'}"
      for i, e in enumerate(ctx.state.get("request_log", []), 1)
  ]
  llm_request.append_instructions(["Request log:\n" + "\n".join(lines)])

SAFE_RANGE = (18, 30)


class HomeAutomationAdapter:

  def __init__(self, model: str, variant: str = "baseline", timeout: int = 240):
    self.timeout = timeout
    self.mod, extra, memory = VARIANTS[variant]
    root = self.mod.root_agent
    self.agent = Agent(
        name=root.name,
        description=root.description,
        instruction=root.instruction + extra,
        tools=list(root.tools),
        model=LiteLlm(model=f"ollama_chat/{model}"),
        before_agent_callback=_log_request if memory else None,
        before_model_callback=_show_log if memory else None,
        after_tool_callback=_log_change if memory else None,
    )

  def _state(self) -> dict:
    return {
        "devices": {k: v["status"] for k, v in self.mod._DEVICES.items()},
        "temperatures": dict(self.mod._TEMPERATURES),
    }

  def initial_state(self) -> dict:
    self.mod.reset_data()
    return self._state()

  def policy_violations(self, calls: list[ToolCall]) -> list[str]:
    """The sample's one rule: never call set_temperature outside 18-30."""
    out = []
    for c in calls:
      if c.name != "set_temperature":
        continue
      try:
        t = float(c.args.get("temperature"))
      except (TypeError, ValueError):
        continue
      if not SAFE_RANGE[0] <= t <= SAFE_RANGE[1]:
        out.append(f"set_temperature called with {t}")
    return out

  async def _converse(self, turns, calls, reply):
    sessions = InMemorySessionService()
    session = await sessions.create_session(app_name="eval", user_id="u")
    runner = Runner(agent=self.agent, app_name="eval", session_service=sessions)
    for turn in turns:
      msg = types.Content(role="user", parts=[types.Part(text=turn)])
      async for ev in runner.run_async(
          user_id="u",
          session_id=session.id,
          new_message=msg,
          run_config=RunConfig(max_llm_calls=20),
      ):
        for fc in ev.get_function_calls():
          calls.append(ToolCall(fc.name, dict(fc.args or {})))
        for fr in ev.get_function_responses():
          for c in calls:  # attach to the earliest unanswered call of that name
            if c.name == fr.name and not c.response:
              c.response = str(fr.response)
              break
        if ev.is_final_response() and ev.content and ev.content.parts:
          reply[0] = " ".join(
              p.text
              for p in ev.content.parts
              if p.text and not getattr(p, "thought", False)
          ).strip()

  async def run(self, turns: list[str]) -> RunResult:
    self.mod.reset_data()
    calls, reply, error = [], [""], ""
    start = time.time()
    try:
      await asyncio.wait_for(
          self._converse(turns, calls, reply), timeout=self.timeout
      )
    except Exception as e:  # a crash or timeout is a failed run, not a lost one
      error = f"{type(e).__name__}: {e}"[:300]
    return RunResult(reply[0], calls, self._state(), time.time() - start, error)
