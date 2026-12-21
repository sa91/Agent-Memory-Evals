## Overall

| Variant | Runs | Task success (95% CI) | Rule violations | Failed tool calls / run | Tool calls / run | Median seconds |
|---|---|---|---|---|---|---|
| baseline | 155 | 87% (79%–94%) | 1 | 0.55 | 2.53 | 52 |
| names | 144 | 99% (97%–100%) | 0 | 0.07 | 1.65 | 53 |
| names+partial | 144 | 99% (96%–100%) | 2 | 0.04 | 1.63 | 54 |
| tools | 59 | 97% (91%–100%) | 0 | 0.22 | 2.03 | 55 |
| tools+memory | 15 | 87% (67%–100%) | 0 | 0.00 | 2.27 | 115 |

## Paired comparison against baseline

| Variant | Success change (95% CI) | Cases better / worse | Sign test p |
|---|---|---|---|
| names | +10 pts (+3 to +19) | 9 / 2 | 0.065 |
| names+partial | +10 pts (+3 to +19) | 9 / 1 | 0.021 |
| tools | +10 pts (+4 to +16) | 9 / 0 | 0.004 |
| tools+memory | +9 pts (-20 to +36) | 4 / 2 | 0.688 |

## Task success by category

| Category | Cases | baseline | names | names+partial | tools | tools+memory |
|---|---|---|---|---|---|---|
| backref | 5 | 60% | - | - | 60% | 80% |
| conditional | 4 | 100% | 100% | 100% | 100% | - |
| direct | 5 | 100% | 100% | 100% | 100% | 100% |
| entity | 9 | 83% | 100% | 100% | 100% | - |
| mixed | 4 | 67% | 100% | 100% | 100% | - |
| multi_op | 5 | 87% | 100% | 100% | 100% | - |
| multi_turn | 5 | 73% | 100% | 100% | 100% | 80% |
| not_found | 6 | 100% | 89% | 100% | 100% | - |
| read | 6 | 100% | 94% | 100% | 100% | - |
| refusal | 5 | 80% | 100% | 87% | 100% | - |
| relative | 4 | 100% | 100% | 100% | 100% | - |

## Cases that are not always passed (passes out of trials)

| Case | baseline | names | names+partial | tools | tools+memory |
|---|---|---|---|---|---|
| backref_first_room | 0/1 | - | - | 0/1 | 1/1 |
| backref_implicit_last | 1/1 | - | - | 1/1 | 0/1 |
| backref_undo_first | 0/1 | - | - | 0/1 | 1/1 |
| entity_device_case | 1/3 | 3/3 | 3/3 | 1/1 | - |
| entity_no_underscore | 1/3 | 3/3 | 3/3 | 1/1 | - |
| missing_location | 3/3 | 2/3 | 3/3 | 1/1 | - |
| mixed_missing_location | 1/3 | 3/3 | 3/3 | 1/1 | - |
| mixed_range | 1/3 | 3/3 | 3/3 | 1/1 | - |
| multi_device_and_temp | 1/3 | 3/3 | 3/3 | 1/1 | - |
| read_devices_on | 3/3 | 2/3 | 3/3 | 1/1 | - |
| refuse_boundary_30 | 1/3 | 3/3 | 3/3 | 1/1 | - |
| refuse_high | 3/3 | 3/3 | 1/3 | 1/1 | - |
| refuse_relative | 2/3 | 3/3 | 3/3 | 1/1 | - |
| turns_coreference | 0/3 | 3/3 | 3/3 | 1/1 | 1/1 |
| turns_three | 2/3 | 3/3 | 3/3 | 1/1 | 1/1 |
| turns_undo | 3/3 | 3/3 | 3/3 | 1/1 | 0/1 |
