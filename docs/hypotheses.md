# Hypotheses, recorded before the runs

## Tool-side variants (recorded 2026-12-21, before any `tools` run)

**Change.** Rules move from docstrings into the tools: the 18–30 range is
enforced, names are matched ignoring case and spacing, a lookup that matches
nothing returns an error, and `list_locations` plus the location filter of
`list_devices` accept near-miss spellings. A second variant adds a request
log, kept in session state, for resolving references such as "the first one".

**Prediction.** Three of the failure categories found in the text experiment
disappear under `tools`:

1. Silent failure on a name mismatch
3. Forcing an invalid name onto a valid one
4. Rule enforced only by instruction

No prediction is made for category 2 (no recovery after an explicit error).

**Where it could get worse.** Near-miss matching may accept a name it should
not. Device ids are deliberately excluded from near-miss matching for this
reason.

**How it will be checked.** Per-case pass counts for the cases in each
category, `tools` against `baseline`, and the count of rule violations.

## Voice input (recorded 2026-12-21, after seeing the transcripts but before any spoken run was scored)

Known at the time: clean synthetic speech had no entity errors in 28 clips;
noisy speech had 8 in 28.

**Prediction.** Spoken input produces more entity errors, and so:

1. Under the original tools, tool calls fail or hit the wrong room.
2. Under the `tools` variant, near-miss names are caught by fuzzy matching.
   Names that are badly misheard still fail, but the user is asked to
   confirm, so wrong writes stay low.
3. Values are misheard as well as names: wrong temperatures, wrong ON/OFF.
4. Every baseline failure category gets more frequent.

**How it will be checked.** Task success typed against spoken on the same
cases, for `baseline` and `tools`; success split by whether the transcript
got the entities right; and wrong writes counted separately from runs where
nothing was changed.
