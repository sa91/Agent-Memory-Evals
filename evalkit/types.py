"""Data shapes shared by the kit. An agent is evaluated through an Adapter."""

from dataclasses import asdict, dataclass, field
from typing import Any, Protocol


@dataclass
class Case:
  id: str
  category: str
  turns: list[str]
  # Expected final state, written as changes to the adapter's initial state.
  expect_state: dict[str, dict[str, Any]] = field(default_factory=dict)
  # Each inner list is a set of alternatives; the reply must contain one of
  # them (case-insensitive). All inner lists must be satisfied.
  reply_any_of: list[list[str]] = field(default_factory=list)
  # Regex the reply must not match (used for "should not invent an answer").
  reply_forbid: str = ""


@dataclass
class ToolCall:
  name: str
  args: dict[str, Any]
  response: str = ""


@dataclass
class RunResult:
  reply: str
  calls: list[ToolCall]
  state: dict[str, dict[str, Any]]
  seconds: float
  error: str = ""

  def to_dict(self) -> dict:
    return asdict(self)


class Adapter(Protocol):
  """The only thing a new target has to implement."""

  def initial_state(self) -> dict[str, dict[str, Any]]: ...

  async def run(self, turns: list[str]) -> RunResult: ...

  def policy_violations(self, calls: list[ToolCall]) -> list[str]: ...
