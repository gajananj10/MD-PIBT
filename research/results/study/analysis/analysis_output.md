## S1 end-to-end outcomes (independent trajectories; controlled tie-break; 4 runs in parallel)

|                      |   runs |   completed |   liveness_failures |   valid |   invalid |   success |   replan_requests |   invalidated_planned |   stashed |   preserved_plans |   candidate_list_builds |   candidate_evals |
|:---------------------|-------:|------------:|--------------------:|--------:|----------:|----------:|------------------:|----------------------:|----------:|------------------:|------------------------:|------------------:|
| (1, 'cache')         |    100 |         100 |                   0 |     100 |         0 |        57 |             62261 |                     0 |         0 |                 0 |             3.6872e+06  |       1.68954e+07 |
| (1, 'combo')         |    100 |         100 |                   0 |     100 |         0 |        57 |             62261 |                     0 |         0 |                 0 |             3.6872e+06  |       1.68954e+07 |
| (1, 'combo_v1')      |    100 |         100 |                   0 |     100 |         0 |        57 |             62261 |                     0 |         0 |                 0 |             3.6872e+06  |       1.68954e+07 |
| (1, 'orig')          |    100 |         100 |                   0 |     100 |         0 |        57 |             62261 |                     0 |         0 |                 0 |             3.86596e+06 |       1.68954e+07 |
| (1, 'restore')       |    100 |         100 |                   0 |     100 |         0 |        57 |             62261 |                     0 |         0 |                 0 |             3.86596e+06 |       1.68954e+07 |
| (1, 'restore_v1')    |    100 |         100 |                   0 |     100 |         0 |        57 |             62261 |                     0 |         0 |                 0 |             3.86596e+06 |       1.68954e+07 |
| (1000, 'cache')      |    100 |         100 |                   0 |     100 |         0 |        48 |            159853 |                 46953 |         0 |                 0 |             3.74445e+06 |       2.5599e+07  |
| (1000, 'combo')      |    100 |         100 |                   0 |     100 |         0 |        51 |            142088 |                 48359 |     48359 |             24910 |             3.7188e+06  |       2.33514e+07 |
| (1000, 'combo_v1')   |    100 |          79 |                  21 |      79 |         0 |        44 |             88817 |                 26000 |     26000 |             19689 |             2.91284e+06 |       1.57773e+07 |
| (1000, 'orig')       |    100 |         100 |                   0 |     100 |         0 |        48 |            159853 |                 46953 |         0 |                 0 |             4.10974e+06 |       2.5599e+07  |
| (1000, 'restore')    |    100 |         100 |                   0 |     100 |         0 |        51 |            142088 |                 48359 |     48359 |             24910 |             4.04183e+06 |       2.33514e+07 |
| (1000, 'restore_v1') |    100 |          79 |                  21 |      79 |         0 |        44 |             88817 |                 26000 |     26000 |             19689 |             3.1179e+06  |       1.57773e+07 |

Restoration outcomes (sums; v1 runs that crashed report counters only up to the crash):

|                      |   stashed |   preserved_plans |   restored_not_in_queue |   restore_R1_reservation_conflict |   restore_R4_parent_not_planned |   restore_R5_not_queued |   restore_R2_protected_safe_path |   restore_R3_bump_bound |
|:---------------------|----------:|------------------:|------------------------:|----------------------------------:|--------------------------------:|------------------------:|---------------------------------:|------------------------:|
| (1, 'cache')         |         0 |                 0 |                       0 |                                 0 |                               0 |                       0 |                                0 |                       0 |
| (1, 'combo')         |         0 |                 0 |                       0 |                                 0 |                               0 |                       0 |                                0 |                       0 |
| (1, 'combo_v1')      |         0 |                 0 |                       0 |                                 0 |                               0 |                       0 |                                0 |                       0 |
| (1, 'orig')          |         0 |                 0 |                       0 |                                 0 |                               0 |                       0 |                                0 |                       0 |
| (1, 'restore')       |         0 |                 0 |                       0 |                                 0 |                               0 |                       0 |                                0 |                       0 |
| (1, 'restore_v1')    |         0 |                 0 |                       0 |                                 0 |                               0 |                       0 |                                0 |                       0 |
| (1000, 'cache')      |         0 |                 0 |                       0 |                                 0 |                               0 |                       0 |                                0 |                       0 |
| (1000, 'combo')      |     48359 |             24910 |                       0 |                              5391 |                            2263 |                   15794 |                                1 |                       0 |
| (1000, 'combo_v1')   |     26000 |             19689 |                       0 |                              3388 |                            2922 |                       0 |                                0 |                       0 |
| (1000, 'orig')       |         0 |                 0 |                       0 |                                 0 |                               0 |                       0 |                                0 |                       0 |
| (1000, 'restore')    |     48359 |             24910 |                       0 |                              5391 |                            2263 |                   15794 |                                1 |                       0 |
| (1000, 'restore_v1') |     26000 |             19689 |                       0 |                              3388 |                            2922 |                       0 |                                0 |                       0 |

Success count per density (10 runs each = 5 scenarios x 2 seeds):

|                                       |   orig |   cache |   restore |   combo |   restore_v1 |   combo_v1 |
|:--------------------------------------|-------:|--------:|----------:|--------:|-------------:|-----------:|
| (1, 'random-32-32-20', 100)           |     10 |      10 |        10 |      10 |           10 |         10 |
| (1, 'random-32-32-20', 150)           |     10 |      10 |        10 |      10 |           10 |         10 |
| (1, 'random-32-32-20', 200)           |      5 |       5 |         5 |       5 |            5 |          5 |
| (1, 'random-32-32-20', 250)           |      6 |       6 |         6 |       6 |            6 |          6 |
| (1, 'room-64-64-8', 100)              |     10 |      10 |        10 |      10 |           10 |         10 |
| (1, 'room-64-64-8', 200)              |     10 |      10 |        10 |      10 |           10 |         10 |
| (1, 'room-64-64-8', 300)              |      2 |       2 |         2 |       2 |            2 |          2 |
| (1, 'warehouse-10-20-10-2-1', 100)    |      3 |       3 |         3 |       3 |            3 |          3 |
| (1, 'warehouse-10-20-10-2-1', 150)    |      1 |       1 |         1 |       1 |            1 |          1 |
| (1, 'warehouse-10-20-10-2-1', 200)    |      0 |       0 |         0 |       0 |            0 |          0 |
| (1000, 'random-32-32-20', 100)        |     10 |      10 |        10 |      10 |           10 |         10 |
| (1000, 'random-32-32-20', 150)        |      5 |       5 |         5 |       5 |            7 |          7 |
| (1000, 'random-32-32-20', 200)        |      7 |       7 |         8 |       8 |            7 |          7 |
| (1000, 'random-32-32-20', 250)        |      0 |       0 |         2 |       2 |            0 |          0 |
| (1000, 'room-64-64-8', 100)           |     10 |      10 |        10 |      10 |           10 |         10 |
| (1000, 'room-64-64-8', 200)           |     10 |      10 |        10 |      10 |            6 |          6 |
| (1000, 'room-64-64-8', 300)           |      2 |       2 |         2 |       2 |            0 |          0 |
| (1000, 'warehouse-10-20-10-2-1', 100) |      3 |       3 |         3 |       3 |            3 |          3 |
| (1000, 'warehouse-10-20-10-2-1', 150) |      1 |       1 |         1 |       1 |            1 |          1 |
| (1000, 'warehouse-10-20-10-2-1', 200) |      0 |       0 |         0 |       0 |            0 |          0 |

Paired outcome comparison vs original (same map/scenario/N/seed; ratios are geometric means, 95% bootstrap CI over configs):

|   setting | variant    |   paired_configs |   identical_solution_to_orig |   flowtime_gmean_ratio |   flowtime_ci_lo |   flowtime_ci_hi |   flowtime_better |   flowtime_worse |   flowtime_wilcoxon_p |   makespan_gmean_ratio |   makespan_ci_lo |   makespan_ci_hi |   makespan_better |   makespan_worse |   makespan_wilcoxon_p |   success_only_variant |   success_only_orig |   success_mcnemar_exact_p |
|----------:|:-----------|-----------------:|-----------------------------:|-----------------------:|-----------------:|-----------------:|------------------:|-----------------:|----------------------:|-----------------------:|-----------------:|-----------------:|------------------:|-----------------:|----------------------:|-----------------------:|--------------------:|--------------------------:|
|         1 | cache      |              100 |                          100 |                 1      |           1      |           1      |                 0 |                0 |                1      |                 1      |           1      |           1      |                 0 |                0 |                1      |                      0 |                   0 |                    1      |
|         1 | restore    |              100 |                          100 |                 1      |           1      |           1      |                 0 |                0 |                1      |                 1      |           1      |           1      |                 0 |                0 |                1      |                      0 |                   0 |                    1      |
|         1 | combo      |              100 |                          100 |                 1      |           1      |           1      |                 0 |                0 |                1      |                 1      |           1      |           1      |                 0 |                0 |                1      |                      0 |                   0 |                    1      |
|         1 | restore_v1 |              100 |                          100 |                 1      |           1      |           1      |                 0 |                0 |                1      |                 1      |           1      |           1      |                 0 |                0 |                1      |                      0 |                   0 |                    1      |
|         1 | combo_v1   |              100 |                          100 |                 1      |           1      |           1      |                 0 |                0 |                1      |                 1      |           1      |           1      |                 0 |                0 |                1      |                      0 |                   0 |                    1      |
|      1000 | cache      |              100 |                          100 |                 1      |           1      |           1      |                 0 |                0 |                1      |                 1      |           1      |           1      |                 0 |                0 |                1      |                      0 |                   0 |                    1      |
|      1000 | restore    |              100 |                           23 |                 0.9984 |           0.9916 |           1.0049 |                39 |               36 |                0.7877 |                 0.9902 |           0.9768 |           1.0033 |                20 |                7 |                0.0529 |                      5 |                   2 |                    0.4531 |
|      1000 | combo      |              100 |                           23 |                 0.9984 |           0.9917 |           1.0048 |                39 |               36 |                0.7877 |                 0.9902 |           0.9769 |           1.0036 |                20 |                7 |                0.0529 |                      5 |                   2 |                    0.4531 |
|      1000 | restore_v1 |               79 |                           13 |                 0.9998 |           0.9936 |           1.0059 |                31 |               31 |                0.7076 |                 0.9889 |           0.9731 |           1.0044 |                13 |                5 |                0.074  |                      2 |                   0 |                    0.5    |
|      1000 | combo_v1   |               79 |                           13 |                 0.9998 |           0.9934 |           1.006  |                31 |               31 |                0.7076 |                 0.9889 |           0.9729 |           1.0048 |                13 |                5 |                0.074  |                      2 |                   0 |                    0.5    |

## S2 paired-window analysis (all variants plan from the identical window input; driver commits)

Driver runs: B=1 driver=orig: 30 runs, liveness errors 0, invalid 0, B=1000 driver=orig: 30 runs, liveness errors 0, invalid 0, B=1000 driver=restore: 30 runs, liveness errors 0, invalid 0

Harness sanity: windows where cache-only differs from original on identical input: 0 (must be 0; cache is behaviour-identical under controlled tie-break).

Per-run summed effort on identical window inputs, ratio vs original (geometric mean over runs, 95% bootstrap CI). t_window is in-process wall time measured while S2 ran 4 processes in parallel (indicative only):

|   setting | driver   | variant   |   runs |   windows |   windows_plan_differs |   windows_liveness_error |   preserved_plans |   candidate_evals_ratio |   candidate_evals_lo |   candidate_evals_hi |   candidate_list_builds_ratio |   candidate_list_builds_lo |   candidate_list_builds_hi |   fbp_calls_ratio |   t_window_ratio |   t_window_lo |   t_window_hi |   h_end_sum_diff |   h_end_runs_better |   h_end_runs_worse |   n_forced_diff |
|----------:|:---------|:----------|-------:|----------:|-----------------------:|-------------------------:|------------------:|------------------------:|---------------------:|---------------------:|------------------------------:|---------------------------:|---------------------------:|------------------:|-----------------:|--------------:|--------------:|-----------------:|--------------------:|-------------------:|----------------:|
|         1 | orig     | cache     |     30 |      6216 |                      0 |                        0 |                 0 |                  1      |               1      |               1      |                        0.9661 |                     0.953  |                     0.978  |            1      |           1.1978 |        1.1859 |        1.2097 |                0 |                   0 |                  0 |               0 |
|         1 | orig     | restore   |     30 |      6216 |                      0 |                        0 |                 0 |                  1      |               1      |               1      |                        1      |                     1      |                     1      |            1      |           1.0127 |        1.008  |        1.0171 |                0 |                   0 |                  0 |               0 |
|         1 | orig     | combo     |     30 |      6216 |                      0 |                        0 |                 0 |                  1      |               1      |               1      |                        0.9661 |                     0.9536 |                     0.978  |            1      |           1.2002 |        1.1856 |        1.2144 |                0 |                   0 |                  0 |               0 |
|      1000 | orig     | cache     |     30 |      6290 |                      0 |                        0 |                 0 |                  1      |               1      |               1      |                        0.9294 |                     0.8993 |                     0.9564 |            1      |           1.1709 |        1.1496 |        1.191  |                0 |                   0 |                  0 |               0 |
|      1000 | orig     | restore   |     30 |      6290 |                    430 |                        0 |              5871 |                  0.9723 |               0.9567 |               0.9882 |                        0.9944 |                     0.9902 |                     0.9978 |            0.9929 |           1.0023 |        0.9957 |        1.0086 |              303 |                   6 |                 14 |             -19 |
|      1000 | orig     | combo     |     30 |      6290 |                    430 |                        0 |              5871 |                  0.9723 |               0.9559 |               0.988  |                        0.9294 |                     0.9    |                     0.9568 |            0.9929 |           1.1674 |        1.1444 |        1.1889 |              303 |                   6 |                 14 |             -19 |
|      1000 | restore  | cache     |     30 |      6308 |                      0 |                        0 |                 0 |                  1      |               1      |               1      |                        0.9317 |                     0.9047 |                     0.9561 |            1      |           1.1715 |        1.1529 |        1.1891 |                0 |                   0 |                  0 |               0 |
|      1000 | restore  | restore   |     30 |      6308 |                    458 |                        0 |              5485 |                  0.9825 |               0.9593 |               1.0061 |                        0.9958 |                     0.9923 |                     0.9988 |            0.995  |           1.0093 |        1.0033 |        1.0157 |               24 |                   6 |                 13 |             -20 |
|      1000 | restore  | combo     |     30 |      6308 |                    458 |                        0 |              5485 |                  0.9825 |               0.9586 |               1.0063 |                        0.9317 |                     0.9058 |                     0.9566 |            0.995  |           1.1644 |        1.1452 |        1.1823 |               24 |                   6 |                 13 |             -20 |

Effort split by windows where restoration acted (pooled sums):

|                          |   windows |   candidate_evals_ratio(restore/orig) |   candidate_list_builds_ratio(restore/orig) |   t_window_ratio(restore/orig) |
|:-------------------------|----------:|--------------------------------------:|--------------------------------------------:|-------------------------------:|
| (1, 'orig', False)       |      6216 |                                1      |                                      1      |                         1.0135 |
| (1, 'orig', True)        |         0 |                              nan      |                                    nan      |                       nan      |
| (1000, 'orig', False)    |      5613 |                                1      |                                      1      |                         1.0082 |
| (1000, 'orig', True)     |       677 |                                0.9305 |                                      0.9719 |                         0.9738 |
| (1000, 'restore', False) |      5603 |                                1      |                                      1      |                         1.0118 |
| (1000, 'restore', True)  |       705 |                                0.9339 |                                      0.973  |                         0.9778 |

## S2 paired-window analysis -- ARCHIVED v1 cascade policy (R0-R4) (all variants plan from the identical window input; driver commits)

Driver runs: B=1 driver=orig: 30 runs, liveness errors 0, invalid 0, B=1000 driver=orig: 30 runs, liveness errors 0, invalid 0, B=1000 driver=restore: 30 runs, liveness errors 7, invalid 0

Harness sanity: windows where cache-only differs from original on identical input: 0 (must be 0; cache is behaviour-identical under controlled tie-break).

Per-run summed effort on identical window inputs, ratio vs original (geometric mean over runs, 95% bootstrap CI). t_window is in-process wall time measured while S2 ran 4 processes in parallel (indicative only):

|   setting | driver   | variant   |   runs |   windows |   windows_plan_differs |   windows_liveness_error |   preserved_plans |   candidate_evals_ratio |   candidate_evals_lo |   candidate_evals_hi |   candidate_list_builds_ratio |   candidate_list_builds_lo |   candidate_list_builds_hi |   fbp_calls_ratio |   t_window_ratio |   t_window_lo |   t_window_hi |   h_end_sum_diff |   h_end_runs_better |   h_end_runs_worse |   n_forced_diff |
|----------:|:---------|:----------|-------:|----------:|-----------------------:|-------------------------:|------------------:|------------------------:|---------------------:|---------------------:|------------------------------:|---------------------------:|---------------------------:|------------------:|-----------------:|--------------:|--------------:|-----------------:|--------------------:|-------------------:|----------------:|
|         1 | orig     | cache     |     30 |      6216 |                      0 |                        0 |                 0 |                  1      |               1      |               1      |                        0.9661 |                     0.9533 |                     0.9781 |            1      |           1.1679 |        1.16   |        1.1758 |                0 |                   0 |                  0 |               0 |
|         1 | orig     | restore   |     30 |      6216 |                      0 |                        0 |                 0 |                  1      |               1      |               1      |                        1      |                     1      |                     1      |            1      |           1.0119 |        1.0078 |        1.0158 |                0 |                   0 |                  0 |               0 |
|         1 | orig     | combo     |     30 |      6216 |                      0 |                        0 |                 0 |                  1      |               1      |               1      |                        0.9661 |                     0.9534 |                     0.9777 |            1      |           1.1726 |        1.162  |        1.1831 |                0 |                   0 |                  0 |               0 |
|      1000 | orig     | cache     |     30 |      6290 |                      0 |                        0 |                 0 |                  1      |               1      |               1      |                        0.9294 |                     0.8997 |                     0.9566 |            1      |           1.1565 |        1.1309 |        1.1795 |                0 |                   0 |                  0 |               0 |
|      1000 | orig     | restore   |     30 |      6290 |                   1273 |                        9 |              9121 |                  0.9859 |               0.973  |               1.0006 |                        0.9937 |                     0.9889 |                     0.9974 |            0.9939 |           1.0089 |        0.9995 |        1.0186 |           -38199 |                  10 |                 14 |             -15 |
|      1000 | orig     | combo     |     30 |      6290 |                   1273 |                       10 |              9094 |                  0.9861 |               0.9726 |               1.0014 |                        0.9283 |                     0.8978 |                     0.9561 |            0.9938 |           1.1629 |        1.1346 |        1.1885 |           -40597 |                  10 |                 14 |             -15 |
|      1000 | restore  | cache     |     30 |      5132 |                      0 |                        0 |                 0 |                  1.0071 |               1.0009 |               1.0165 |                        0.8928 |                     0.8328 |                     0.9461 |            1.0047 |           1.1384 |        1.1002 |        1.1729 |            25157 |                   0 |                  5 |               2 |
|      1000 | restore  | restore   |     30 |      5125 |                    420 |                        0 |              5687 |                  0.9595 |               0.9286 |               0.9839 |                        0.9857 |                     0.971  |                     0.9955 |            0.9835 |           0.9962 |        0.9799 |        1.0076 |            -8186 |                   8 |                 16 |             -23 |
|      1000 | restore  | combo     |     30 |      5126 |                    420 |                        1 |              5695 |                  0.961  |               0.9313 |               0.9847 |                        0.8875 |                     0.8219 |                     0.946  |            0.9839 |           1.1252 |        1.0726 |        1.1708 |            -8186 |                   8 |                 16 |             -23 |

Effort split by windows where restoration acted (pooled sums):

|                          |   windows |   candidate_evals_ratio(restore/orig) |   candidate_list_builds_ratio(restore/orig) |   t_window_ratio(restore/orig) |
|:-------------------------|----------:|--------------------------------------:|--------------------------------------------:|-------------------------------:|
| (1, 'orig', False)       |      6216 |                                1      |                                      1      |                         1.0092 |
| (1, 'orig', True)        |         0 |                              nan      |                                    nan      |                       nan      |
| (1000, 'orig', False)    |      5497 |                                0.9662 |                                      0.9983 |                         1.0064 |
| (1000, 'orig', True)     |       793 |                                1.0103 |                                      0.9776 |                         1.0179 |
| (1000, 'restore', False) |      4617 |                                0.9746 |                                      0.9981 |                         1.0065 |
| (1000, 'restore', True)  |       515 |                                0.9367 |                                      0.9653 |                         0.9822 |

## S3 serial runtime (uninstrumented, 3 repetitions, rotated variant order)

S3 runs: 240, crashed: 0; max within-config repetition spread (max-min)/median: 23.1% (median 3.6%); configs whose repetitions produced >1 distinct solution: 0

Determinism: S3 (uninstrumented, serial) solution == S1 (instrumented, parallel) solution in 240/240 runs.

Runtime ratio vs original (median of 3 reps per config; geometric mean over configs; 95% bootstrap CI):

|   setting | variant   |   configs |   configs_identical_solution |   wall_ratio |   wall_lo |   wall_hi |   cpu_ratio |   cpu_lo |   cpu_hi |   configs_faster |   wilcoxon_p |
|----------:|:----------|----------:|-----------------------------:|-------------:|----------:|----------:|------------:|---------:|---------:|-----------------:|-------------:|
|         1 | cache     |        10 |                           10 |       1.1686 |    1.1428 |    1.2028 |      1.1679 |   1.1425 |   1.2034 |                0 |       0.002  |
|         1 | restore   |        10 |                           10 |       1.0146 |    1.0022 |    1.0281 |      1.0118 |   1.0014 |   1.025  |                3 |       0.0645 |
|         1 | combo     |        10 |                           10 |       1.1617 |    1.1436 |    1.1809 |      1.1605 |   1.1421 |   1.1806 |                0 |       0.002  |
|      1000 | cache     |        10 |                           10 |       1.1227 |    1.0922 |    1.1487 |      1.1212 |   1.0908 |   1.1477 |                0 |       0.002  |
|      1000 | restore   |        10 |                            2 |       1.022  |    0.9916 |    1.0613 |      1.022  |   0.9914 |   1.0657 |                3 |       0.5566 |
|      1000 | combo     |        10 |                            2 |       1.1469 |    1.0953 |    1.1993 |      1.1458 |   1.0909 |   1.201  |                1 |       0.0039 |
