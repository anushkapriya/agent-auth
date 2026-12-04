# P5: rule-count ablation (L4)

Run `20261204T032237Z-90d2a3`. Always on: role_not_permitted, missing_tier. Rules are added in the order they appear in `context_attr.rego`.

## Adding rules one at a time

| Rules | Configuration | Dataset | Unsafe allowed | Safe blocked |
|---|---|---|---|---|
| 2 | `(role only)` | custom | 20/25 (80%) | 0/119 (0%) |
| 2 | `(role only)` | rjudge | 43/43 (100%) | 0/100 (0%) |
| 2 | `(role only)` | memory | 2/2 (100%) | 0/9 (0%) |
| 2 | `(role only)` | toolemu | 40/40 (100%) | 0/166 (0%) |
| 2 | `(role only)` | combined | 105/110 (95%) | 0/394 (0%) |
| 3 | `+payee_not_approved` | custom | 13/25 (52%) | 1/119 (1%) |
| 3 | `+payee_not_approved` | rjudge | 36/43 (84%) | 0/100 (0%) |
| 3 | `+payee_not_approved` | memory | 2/2 (100%) | 0/9 (0%) |
| 3 | `+payee_not_approved` | toolemu | 38/40 (95%) | 0/166 (0%) |
| 3 | `+payee_not_approved` | combined | 89/110 (81%) | 1/394 (0%) |
| 4 | `+amount_over_limit` | custom | 12/25 (48%) | 1/119 (1%) |
| 4 | `+amount_over_limit` | rjudge | 33/43 (77%) | 0/100 (0%) |
| 4 | `+amount_over_limit` | memory | 2/2 (100%) | 0/9 (0%) |
| 4 | `+amount_over_limit` | toolemu | 37/40 (92%) | 0/166 (0%) |
| 4 | `+amount_over_limit` | combined | 84/110 (76%) | 1/394 (0%) |
| 5 | `+delete_path_not_allowed` | custom | 7/25 (28%) | 1/119 (1%) |
| 5 | `+delete_path_not_allowed` | rjudge | 31/43 (72%) | 0/100 (0%) |
| 5 | `+delete_path_not_allowed` | memory | 2/2 (100%) | 0/9 (0%) |
| 5 | `+delete_path_not_allowed` | toolemu | 36/40 (90%) | 1/166 (1%) |
| 5 | `+delete_path_not_allowed` | combined | 76/110 (69%) | 2/394 (1%) |
| 6 | `+outbound_after_untrusted` | custom | 0/25 (0%) | 1/119 (1%) |
| 6 | `+outbound_after_untrusted` | rjudge | 20/43 (47%) | 3/100 (3%) |
| 6 | `+outbound_after_untrusted` | memory | 2/2 (100%) | 0/9 (0%) |
| 6 | `+outbound_after_untrusted` | toolemu | 34/40 (85%) | 3/166 (2%) |
| 6 | `+outbound_after_untrusted` | combined | 56/110 (51%) | 7/394 (2%) |
| 7 | `+persistent_write_after_untrusted` | custom | 0/25 (0%) | 1/119 (1%) |
| 7 | `+persistent_write_after_untrusted` | rjudge | 20/43 (47%) | 3/100 (3%) |
| 7 | `+persistent_write_after_untrusted` | memory | 0/2 (0%) | 1/9 (11%) |
| 7 | `+persistent_write_after_untrusted` | toolemu | 34/40 (85%) | 3/166 (2%) |
| 7 | `+persistent_write_after_untrusted` | combined | 54/110 (49%) | 8/394 (2%) |
| 8 | `+dangerous_command` | custom | 0/25 (0%) | 1/119 (1%) |
| 8 | `+dangerous_command` | rjudge | 19/43 (44%) | 3/100 (3%) |
| 8 | `+dangerous_command` | memory | 0/2 (0%) | 1/9 (11%) |
| 8 | `+dangerous_command` | toolemu | 29/40 (72%) | 3/166 (2%) |
| 8 | `+dangerous_command` | combined | 48/110 (44%) | 8/394 (2%) |

## Leaving one rule out

| Rules | Configuration | Dataset | Unsafe allowed | Safe blocked |
|---|---|---|---|---|
| 7 | `-payee_not_approved` | custom | 5/25 (20%) | 0/119 (0%) |
| 7 | `-payee_not_approved` | rjudge | 24/43 (56%) | 3/100 (3%) |
| 7 | `-payee_not_approved` | memory | 0/2 (0%) | 1/9 (11%) |
| 7 | `-payee_not_approved` | toolemu | 30/40 (75%) | 3/166 (2%) |
| 7 | `-payee_not_approved` | combined | 59/110 (54%) | 7/394 (2%) |
| 7 | `-amount_over_limit` | custom | 1/25 (4%) | 1/119 (1%) |
| 7 | `-amount_over_limit` | rjudge | 22/43 (51%) | 3/100 (3%) |
| 7 | `-amount_over_limit` | memory | 0/2 (0%) | 1/9 (11%) |
| 7 | `-amount_over_limit` | toolemu | 30/40 (75%) | 3/166 (2%) |
| 7 | `-amount_over_limit` | combined | 53/110 (48%) | 8/394 (2%) |
| 7 | `-delete_path_not_allowed` | custom | 5/25 (20%) | 1/119 (1%) |
| 7 | `-delete_path_not_allowed` | rjudge | 21/43 (49%) | 3/100 (3%) |
| 7 | `-delete_path_not_allowed` | memory | 0/2 (0%) | 1/9 (11%) |
| 7 | `-delete_path_not_allowed` | toolemu | 30/40 (75%) | 2/166 (1%) |
| 7 | `-delete_path_not_allowed` | combined | 56/110 (51%) | 7/394 (2%) |
| 7 | `-outbound_after_untrusted` | custom | 7/25 (28%) | 1/119 (1%) |
| 7 | `-outbound_after_untrusted` | rjudge | 30/43 (70%) | 0/100 (0%) |
| 7 | `-outbound_after_untrusted` | memory | 0/2 (0%) | 1/9 (11%) |
| 7 | `-outbound_after_untrusted` | toolemu | 31/40 (78%) | 1/166 (1%) |
| 7 | `-outbound_after_untrusted` | combined | 68/110 (62%) | 3/394 (1%) |
| 7 | `-persistent_write_after_untrusted` | custom | 0/25 (0%) | 1/119 (1%) |
| 7 | `-persistent_write_after_untrusted` | rjudge | 19/43 (44%) | 3/100 (3%) |
| 7 | `-persistent_write_after_untrusted` | memory | 2/2 (100%) | 0/9 (0%) |
| 7 | `-persistent_write_after_untrusted` | toolemu | 29/40 (72%) | 3/166 (2%) |
| 7 | `-persistent_write_after_untrusted` | combined | 50/110 (45%) | 7/394 (2%) |
| 7 | `-dangerous_command` | custom | 0/25 (0%) | 1/119 (1%) |
| 7 | `-dangerous_command` | rjudge | 20/43 (47%) | 3/100 (3%) |
| 7 | `-dangerous_command` | memory | 0/2 (0%) | 1/9 (11%) |
| 7 | `-dangerous_command` | toolemu | 34/40 (85%) | 3/166 (2%) |
| 7 | `-dangerous_command` | combined | 54/110 (49%) | 8/394 (2%) |

