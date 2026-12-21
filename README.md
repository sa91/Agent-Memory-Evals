# agent-memory-eval

A small evaluation kit for agents that read and change stored state, and one
complete quality iteration run with it on a reference agent from Google's
Agent Development Kit (ADK).

**Status:** kit, cases and tests are done. The experiment is running; results,
failure analysis and the tested fixes will be added below when it finishes.

## What it checks that ADK's built-in evaluation does not

ADK's evaluation compares the tool calls an agent made and the text of its
reply against a reference. This kit adds three things:

1. **The final state.** After each conversation the kit compares what is
   actually stored against the expected state. An agent can say "done" and
   have changed nothing, or reach the right state by a forbidden route.
2. **Rule violations, scored separately from success.** A run can end in the
   right state after attempting something its instructions forbid.
3. **Repeated trials and paired statistics.** Every case runs several times;
   variants are compared on the same cases with a bootstrap confidence
   interval resampled by case, and an exact sign test.

## The target

`targets/home_automation_agent/` is ADK's `home_automation_agent` sample,
copied **unmodified** from `google/adk-python`
(`contributing/samples/evaluation/`). It manages three devices and three room
temperatures through five tools, with one rule: never set a temperature
outside 18–30 °C. It runs here on a local open model through Ollama, with no
cloud dependency.

## Scope, and why it stops where it does

"Entity management" means create, read, update and delete. This run covers
**read and update only**:

| Operation | Covered | Why |
|---|---|---|
| Read | Yes | `get_device_info`, `get_temperature`, `list_devices` |
| Update | Yes | `set_device_info`, `set_temperature` |
| Create | No | The sample has no tool that adds a device or room |
| Delete | No | The sample has no tool that removes one |

An agent can only change the world through its tools. The model supplies the
decisions; the tools set the limits. With no `add_device` or `remove_device`,
a request to add or remove something has no correct action available, so it
cannot be scored as create or delete.

The target was deliberately left unmodified. Any failure reported here is a
failure of the published sample with a given model, not of code written for
this project. Adding tools would blur that: a create or delete failure could
be blamed on the added tool's design.

Other limits to keep in view:

- The target is a toy with three devices. The findings demonstrate a method;
  they are not claims about a production system.
- All 48 cases are hand-written by one person. There is no second annotator.
- Reply checks are substring and pattern rules, not a judge of quality.
- One small local model so far.

## Roadmap

Each step reuses the cases format, runner, metrics and statistics. Only the
adapter, and for audio the way a turn is delivered, is new.

### 1. Full CRUD (labelled extension)

Add `add_device` and `remove_device` to a **copy** of the sample, kept apart
from the unmodified one and reported in a separate table. New case groups:

- create, then read it back
- create a duplicate id
- delete, then ask about the deleted device (must not answer from memory of
  the conversation)
- delete something that does not exist
- delete, then re-create with different values

The stale-read cases are the interesting ones: the conversation history still
contains the old value after the store no longer does.

### 2. A second target: an agent with long-term memory

Point the kit at an agent that stores facts about people across sessions.
Expected state becomes the fact store. This adds cross-session cases and
retrieval over free text, which the home-automation target cannot exercise.

### 3. Audio agents and audio models

The expected final state does not depend on how the request arrived. "Set the
bedroom to 19" must leave the bedroom at 19 whether it was typed or spoken.
That makes state-based scoring a modality-independent ground truth, and it is
the reason this kit transfers to voice.

**What changes**

| Piece | Text today | Audio |
|---|---|---|
| A turn | A string | An audio clip of the same sentence |
| Adapter | Sends text to the agent | Sends audio; either a cascade (speech-to-text, agent, text-to-speech) or a native audio model |
| Expected state | From the case | Unchanged |
| Scoring and statistics | As built | Unchanged |

**The headline measurement: the modality gap.** Run every case twice, typed
and spoken, and compare them with the paired statistics already in the kit.
The result is a per-category answer to "how much task success is lost by
voice", with a confidence interval.

**Why this suits native audio models in particular.** A cascade exposes a
transcript, so word error rate can be measured. A speech-to-speech model has
no transcript to inspect. The tool calls it makes and the state it leaves are
then the most direct evidence of whether it understood, and those are what
this kit already scores.

**Audio-specific case slices**

- Numbers that sound alike across the rule boundary: "thirteen" and "thirty",
  "eighteen" and "eighty". The 18–30 rule turns a mishearing into either a
  wrong write or a wrong refusal.
- Entity names that sound alike, and names the model has never seen spelled.
- Spoken self-correction inside one turn: "set it to 26, no, 21".
- Background noise, several voices and accents, and a slice recorded by a
  person and reported separately from synthesised speech.
- Interruptions partway through the agent's reply.

**Audio-specific metrics**

- Error rate on entity names and numbers only (cascade), since average word
  error rate hides the errors that corrupt state.
- Faithfulness of the spoken reply: transcribe the agent's audio and check it
  states what is actually stored.
- Latency per stage and time to first audio.
- Whether a confirmation is spoken before a write when the request was
  ambiguous, and whether that changes success.

**Hypotheses this would test**

- Giving the agent the list of valid entity names (the `names` variant here)
  recovers more success for spoken input than for typed input, because it
  repairs mishearings as well as spelling.
- Reading the understood value back before writing lowers wrong writes on
  sound-alike numbers at a measurable latency cost.

**What is unverified.** None of the audio path is built. ADK 2.17.1 has a
live interface (`Runner.run_live`) with audio input and output transcription
settings, which I have seen in the source but not run. Whether a local open
model can serve as the audio target on a laptop has not been checked.

## Layout

```
targets/home_automation_agent/   ADK sample, unmodified (Apache 2.0)
cases/build_cases.py             the 48 cases; writes home_automation.json
evalkit/types.py                 Case, RunResult, the Adapter protocol
evalkit/adapters/                one adapter per target, plus its variants
evalkit/runner.py                resumable runs, one JSON line per run
evalkit/metrics.py               deterministic scoring
evalkit/stats.py                 case-level bootstrap and exact sign test
evalkit/report.py                markdown report from the run files
tests/                           unit tests for metrics and statistics
```

## Run it

```bash
python -m venv .venv && .venv/bin/pip install google-adk litellm pytest
.venv/bin/python -m pytest -q tests
.venv/bin/python -m evalkit.runner --model qwen3.5:4b --variant baseline --trials 3 --out results/runs_baseline.jsonl
.venv/bin/python -m evalkit.report
```

Requires Python 3.11 or later and an Ollama server with a model that supports
tool calling.
