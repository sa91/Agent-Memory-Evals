## Overall

| Variant | Runs | Task success (95% CI) | Rule violations | Failed tool calls / run | Tool calls / run | Median seconds |
|---|---|---|---|---|---|---|
| baseline | 144 | 88% (81%–95%) | 1 | 0.54 | 2.51 | 51 |
| names | 144 | 99% (97%–100%) | 0 | 0.07 | 1.65 | 53 |
| names+partial | 144 | 99% (96%–100%) | 2 | 0.04 | 1.63 | 54 |

## Paired comparison against baseline

| Variant | Success change (95% CI) | Cases better / worse | Sign test p |
|---|---|---|---|
| names | +10 pts (+3 to +19) | 9 / 2 | 0.065 |
| names+partial | +10 pts (+3 to +19) | 9 / 1 | 0.021 |

## Task success by category

| Category | Cases | baseline | names | names+partial |
|---|---|---|---|---|
| conditional | 4 | 100% | 100% | 100% |
| direct | 5 | 100% | 100% | 100% |
| entity | 7 | 81% | 100% | 100% |
| mixed | 4 | 67% | 100% | 100% |
| multi_op | 5 | 87% | 100% | 100% |
| multi_turn | 5 | 73% | 100% | 100% |
| not_found | 3 | 100% | 89% | 100% |
| read | 6 | 100% | 94% | 100% |
| refusal | 5 | 80% | 100% | 87% |
| relative | 4 | 100% | 100% | 100% |

## Cases that are not always passed (passes out of trials)

| Case | baseline | names | names+partial |
|---|---|---|---|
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
| turns_coreference | 0/3 | 3/3 | 3/3 |
| turns_three | 2/3 | 3/3 | 3/3 |
