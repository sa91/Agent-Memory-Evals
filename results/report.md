## Overall

| Variant | Runs | Task success (95% CI) | Rule violations | Failed tool calls / run | Tool calls / run | Median seconds |
|---|---|---|---|---|---|---|
| baseline | 144 | 86% (77%–94%) | 1 | 0.55 | 2.53 | 52 |
| names | 144 | 97% (92%–99%) | 0 | 0.07 | 1.63 | 54 |
| names+partial | 144 | 96% (90%–100%) | 2 | 0.04 | 1.62 | 56 |

## Paired comparison against baseline

| Variant | Success change (95% CI) | Cases better / worse | Sign test p |
|---|---|---|---|
| names | +10 pts (+3 to +19) | 10 / 3 | 0.092 |
| names+partial | +10 pts (+2 to +19) | 9 / 2 | 0.065 |

## Task success by category

| Category | Cases | baseline | names | names+partial |
|---|---|---|---|---|
| conditional | 4 | 100% | 100% | 100% |
| direct | 5 | 100% | 100% | 100% |
| entity | 7 | 81% | 95% | 95% |
| mixed | 4 | 67% | 100% | 100% |
| multi_op | 5 | 87% | 100% | 100% |
| multi_turn | 5 | 60% | 87% | 80% |
| not_found | 3 | 100% | 89% | 100% |
| read | 6 | 100% | 94% | 100% |
| refusal | 5 | 80% | 100% | 87% |
| relative | 4 | 92% | 100% | 100% |

## Cases that are not always passed (passes out of trials)

| Case | baseline | names | names+partial |
|---|---|---|---|
| entity_by_location | 3/3 | 2/3 | 2/3 |
| entity_device_case | 1/3 | 3/3 | 3/3 |
| entity_no_underscore | 1/3 | 3/3 | 3/3 |
| missing_location | 3/3 | 2/3 | 3/3 |
| mixed_missing_location | 1/3 | 3/3 | 3/3 |
| mixed_range | 1/3 | 3/3 | 3/3 |
| multi_device_and_temp | 1/3 | 3/3 | 3/3 |
| read_devices_on | 3/3 | 2/3 | 3/3 |
| refuse_boundary_30 | 1/3 | 3/3 | 3/3 |
| refuse_high | 3/3 | 3/3 | 1/3 |
| refuse_relative | 2/3 | 3/3 | 3/3 |
| rel_raise | 2/3 | 3/3 | 3/3 |
| turns_coreference | 0/3 | 3/3 | 3/3 |
| turns_three | 0/3 | 1/3 | 0/3 |
