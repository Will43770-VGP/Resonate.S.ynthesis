Final generation (15), mean ± sd over 5 seeds. Checks = transitions the human inspected over the whole run (mean per seed). Calls = generations in which the human was used.

| Condition | TV ↓ | KL ↓ | Tail kept (1 = ideal) | Invalid mass ↓ | Entropy ratio | Calls | Checks | vs replace (TV) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| replace | 0.535 ± 0.024 | 2.267 ± 0.156 | 0.733 ± 0.145 | 0.207 ± 0.023 | 0.819 ± 0.024 | 0.0 | 0 | — |
| accumulate | 0.216 ± 0.007 | 0.323 ± 0.016 | 0.821 ± 0.025 | 0.080 ± 0.002 | 1.079 ± 0.010 | 0.0 | 0 | 5/5 |
| human100 | 0.473 ± 0.018 | 2.454 ± 0.231 | 0.807 ± 0.087 | 0.009 ± 0.001 | 0.559 ± 0.029 | 15.0 | 90,000 | 5/5 |
| human25 | 0.489 ± 0.015 | 2.268 ± 0.162 | 0.780 ± 0.055 | 0.046 ± 0.008 | 0.628 ± 0.023 | 15.0 | 22,630 | 5/5 |
| human100_biased | 0.488 ± 0.020 | 2.900 ± 0.152 | 0.027 ± 0.009 | 0.022 ± 0.005 | 0.378 ± 0.037 | 15.0 | 90,000 | 5/5 |
| human100+fresh5% | 0.364 ± 0.008 | 1.142 ± 0.033 | 0.762 ± 0.114 | 0.019 ± 0.001 | 0.731 ± 0.023 | 15.0 | 85,200 | 5/5 |
| alarm_human | 0.513 ± 0.043 | 2.522 ± 0.130 | 0.852 ± 0.132 | 0.087 ± 0.107 | 0.658 ± 0.138 | 4.6 | 27,600 | 3/5 |
| random_human | 0.514 ± 0.041 | 2.541 ± 0.140 | 0.754 ± 0.120 | 0.089 ± 0.106 | 0.648 ± 0.146 | 4.6 | 27,600 | 3/5 |

Alarm threshold τ (3× largest natural drift): 0.142 on average (natural drift max 0.047). First alarm generation per seed: [9, 10, None, None, 5].
