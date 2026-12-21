# Agent Memory Evals

Two quality iterations on a reference agent from Google's Agent Development
Kit (ADK): one with typed requests, one with spoken requests. Each follows the
same loop: measure, classify the failures, state a hypothesis, test a change,
report with statistics.

Everything runs locally on a small open model (`qwen3.5:4b` through Ollama).
The numbers show a method working end to end. They are not claims about any
production system; see [Limits](#limits).

## Results in brief

- **Typed requests.** The unmodified sample agent completed 87% of 58 cases.
  Moving its rules and name matching out of docstrings and into the tools
  raised that to 97%, a change of +10 points (95% interval +4 to +16), with
  9 cases better and none worse.
- **Instruction-only fixes helped and also regressed.** Two prompt changes
  each gained about 10 points on the first 48 cases, and each broke a case the
  baseline always passed. One made the agent write a forbidden temperature.
- **Spoken requests.** With clean speech the tool-side variant lost nothing
  (100%); the baseline dropped to 79%, because the transcriber writes
  "device 3" where the tools accept only `device_3`. With noisy speech
  both fell (64% and 79%). When the transcript got a room, device or number
  wrong, the task succeeded in 1 of 14 runs across the two variants.
- **Validating names does not protect against a garbled request.** In 3 of 28
  noisy runs the tool-side variant still changed the wrong thing, using
  perfectly valid names.

## What is measured

ADK's built-in evaluation compares the tool calls an agent made and the text
of its reply against a reference. This kit adds:

1. **The final state.** After each conversation the stored devices and
   temperatures are compared with the expected state. An agent can say "done"
   and have changed nothing, or reach the right state by a forbidden route.
2. **Rule violations, counted separately from success.**
3. **Repeated trials and paired statistics.** Variants run on the same cases
   and are compared case by case, with a bootstrap interval resampled by case
   and an exact sign test.

## The target

`targets/home_automation_agent/` is ADK's `home_automation_agent` sample,
copied **unmodified** from `google/adk-python`. It manages three devices and
three room temperatures through five tools, with one rule: never set a
temperature outside 18–30 °C.

`targets/home_automation_tools_v2/` is a **modified copy**, clearly marked,
used only by the `tools` variants below.

## Loop 1: typed requests

### Failure types found in the unmodified agent

From reading the failed runs of the first experiment (48 cases, 3 trials):

1. **Not retrying after a tool returned an error.** A lowercase room name got
   "Location not found", and the agent often gave up.
2. **Treating an empty result as a valid answer.** `list_devices` returns an
   empty list for an unknown location, so the agent could not tell a wrong
   name from an empty room. This case failed 3 of 3 times.
3. **Relying on the model to enforce the temperature rule.** The rule exists
   only in the instruction and a docstring; the tool accepts any number.
4. **Refusing a whole request when only one part was invalid.**
5. **Extra failed tool calls even on successful runs**, about one every two
   runs.

Types 1 and 2 share a root cause: the tools match names exactly and
case-sensitively.

Two kinds of failed run were not the agent's fault and were set aside, with
the originals kept in `results/excluded.jsonl`: runs that ended in a timeout
or server error (eight across all experiments, each retried), and one case
whose expected answer was ambiguous (reworded and rerun).

### Instruction-only fixes (first 48 cases, 3 trials each)

| Variant | Task success (95% CI) | Rule violations | Failed tool calls per run |
|---|---|---|---|
| baseline | 88% (81%–95%) | 1 | 0.54 |
| names: instruction lists the valid names | 99% (97%–100%) | 0 | 0.07 |
| names+partial: also "carry out the valid parts" | 99% (96%–100%) | 2 | 0.04 |

| Against baseline | Change (95% CI) | Cases better / worse | Sign test p |
|---|---|---|---|
| names | +10 pts (+3 to +19) | 9 / 2 | 0.065 |
| names+partial | +10 pts (+3 to +19) | 9 / 1 | 0.021 |

The interval and the sign test disagree for `names`; both are reported. The
sign test counts only direction, and the gains were large while the losses
were small.

Both fixes regressed:

- `names` made the agent force a name that does not exist onto one that does:
  asked to set "the garage", it once wrote to the Living Room.
- `names+partial` made the agent set the bedroom to 35 °C in 2 of 3 trials, a
  request the baseline always refused.

### Tool-side variant

**Why move the logic into the tools.** Models are non-deterministic, and these
rules are deterministic. A rule that must always hold belongs in code, where
it can be tested, and the experiment showed instructions could not enforce it
reliably. Judgement stays with the model: understanding context, such as
"it's hot, reduce it by 2 degrees" referring to the room adjusted last.

**What changed.** The 18–30 range is enforced by the tool. Names are matched
ignoring case, spacing and punctuation. A lookup that matches nothing returns
an error, never an empty result. A new `list_locations` tool and the location
filter of `list_devices` accept near-miss spellings above a set threshold, and
a near miss is suggested for confirmation, never applied silently. Device ids
are not fuzzy-matched, since they differ by one character. The instruction
text is unchanged.

**Prediction, recorded before the run** ([docs/hypotheses.md](docs/hypotheses.md)):
failure types 2 and 3 above, and the "forcing an invalid name" regression,
disappear.

**Result (58 cases; baseline 3 trials on the first 48 and 1 on the rest,
`tools` 1 trial):**

| Variant | Runs | Task success (95% CI) | Rule violations | Failed tool calls per run |
|---|---|---|---|---|
| baseline | 155 | 87% (79%–94%) | 1 | 0.55 |
| tools | 59 | 97% (91%–100%) | 0 | 0.22 |

Paired: +10 points (+4 to +16), 9 cases better, 0 worse, sign test p = 0.004.

The prediction held on these runs. The empty-result case passed, all six
cases with names that do not exist left the state untouched, and there were no
rule violations. The two cases `tools` failed were both references back to an
earlier request ("the first room", "undo the first thing").

A further variant, `tools+memory`, keeps a numbered log of the user's requests
in session state for resolving such references. It ran on 10 multi-turn cases
once: it passed four of the five back-reference cases against three for
`tools`, and failed one older multi-turn case that `tools` passed. That is too
little to conclude anything, and it roughly doubled response time.

## Loop 2: spoken requests

**Method.** Fourteen of the cases were spoken with two macOS voices (US and
Indian English), clean and with added noise, and transcribed with Whisper
(`base.en`). The transcripts were then given to the same agent. The expected
final state is unchanged, so scoring and statistics are reused as they are.
Each clip was transcribed once and the same transcript given to both variants.

**Prediction, recorded before scoring:** more entity errors; under the
original tools calls fail or hit the wrong room; under `tools`, near misses
are caught and wrong writes stay low; values are misheard as well as names.

### Transcription

| Condition | Clips | Word error rate | Clips with a room, device or number wrong |
|---|---|---|---|
| Clean | 28 | 1% | 0 |
| Noisy | 28 | 14% | 7 |

### Task success by how the request arrived

| Variant | Typed | Spoken, clean (14 runs) | Spoken, noisy (28 runs) | Typed minus noisy (95% CI) |
|---|---|---|---|---|
| baseline | 90% | 79% | 64% | +26 pts (+7 to +48) |
| tools | 100% | 100% | 79% | +21 pts (+11 to +36) |

### Outcome of each spoken run

| Variant | Condition | Correct | Nothing changed | Changed wrongly |
|---|---|---|---|---|
| baseline | clean | 11 | 2 | 1 |
| baseline | noisy | 18 | 7 | 3 |
| tools | clean | 14 | 0 | 0 |
| tools | noisy | 22 | 3 | 3 |

### Noisy speech, split by transcript quality

| Variant | Entities heard correctly | Entities heard wrongly |
|---|---|---|
| baseline | 18 of 21 succeeded | 0 of 7 |
| tools | 21 of 21 succeeded | 1 of 7 |

### What this showed

- **Clean speech hurt the baseline without a single misheard word.** The
  transcriber writes "device 3"; the original tools accept only `device_3`.
  The tool-side variant was unaffected.
- **The prediction about wrong writes was partly wrong.** With a garbled
  transcript the model sometimes invented a reading and carried it out.
  "Set Bedroom to 23.5 degrees" was heard as "Step every into 23.5 degrees",
  and both variants set all three rooms to 23.5.
- **A misheard value passes every check.** "2 degrees cooler" was heard as
  "to be greased cooler", and the agent lowered the kitchen by 4. No name was
  wrong and the result was in range, so nothing could reject it.
- The remaining defence is to read the request back before acting, which is
  untested here.

## Limits

- **Few cases and few runs.** The `tools` variants have one trial per case,
  which cannot separate "always" from "sometimes". The spoken runs cover 14
  cases.
- **Multi-turn behaviour is only partly evaluated.** Nothing plays the user
  when the agent asks a question, so correctly asking for confirmation is
  scored as a failure. The outcome table above separates it by hand.
- **The fixes were scored on the cases that motivated them.** Only the ten
  cases added after the first analysis were unseen at design time.
- **One small model.** A larger model may not show these failures.
- **Synthetic speech and artificial noise**, not people in rooms.
- **One person wrote every case and expected answer.** One of the first 48
  was ambiguous.
- **Read and update only.** The sample has no tool to add or remove a device,
  so create and delete are not covered.

What I would claim from this is the method and the failure types, not the
size of any effect.

## Next

1. **Firm up what is here:** the remaining trials, more spoken cases, real
   recordings, and a held-out case set.
2. **Test read-back before acting** against misheard values.
3. **Measure the output side.** Build a voice agent that speaks, and measure
   whether its speech is understandable (transcribe it back and compare),
   whether a cloned voice matches the speaker, how natural it sounds to
   listeners, and time to first audio. This project measures what the agent
   hears; that would measure what it says.
4. **A model that takes audio in directly.** With no transcript to inspect,
   the tool calls and final state scored here become the main evidence of
   understanding.
5. **Create and delete**, on the modified copy, with stale-read cases.

## How this was built

I built this over one day working with Claude Code as a pair programmer.
Claude wrote most of the code and the first set of cases and proposed the two
instruction-only fixes. The failure categories, the decision to move logic
into the tools and its design, the request-log idea, the predictions in
`docs/hypotheses.md`, and the findings and limits in this file are mine,
worked out in discussion and checked against the data.

## Layout

```
targets/home_automation_agent/      ADK sample, unmodified (Apache 2.0)
targets/home_automation_tools_v2/   modified copy used by the tools variants
cases/build_cases.py                the 58 cases; writes home_automation.json
cases/voice_home_automation.json    spoken versions, as transcripts
docs/hypotheses.md                  predictions, committed before each run
evalkit/adapters/                   the adapter and the five variants
evalkit/runner.py                   resumable runs, one JSON line per run
evalkit/metrics.py                  deterministic scoring
evalkit/stats.py                    case-level bootstrap and exact sign test
evalkit/voice.py                    text to speech to noise to transcript
evalkit/report.py, voice_report.py  markdown reports from the run files
results/                            raw runs, reports, excluded runs
tests/                              unit tests
```

## Run it

```bash
python -m venv .venv && .venv/bin/pip install google-adk litellm pytest faster-whisper
.venv/bin/python -m pytest -q tests
.venv/bin/python -m evalkit.runner --model qwen3.5:4b --variant baseline --trials 3 --out results/runs_baseline.jsonl
.venv/bin/python -m evalkit.report
```

Requires Python 3.11 or later and an Ollama server with a model that supports
tool calling. Building the spoken cases needs macOS (`say`, `afconvert`).
