## S1 end-to-end outcomes (independent trajectories; controlled tie-break; 4 runs in parallel)

|             |   runs |   completed |   liveness_failures |   valid |   invalid |   success |   replan_requests |   invalidated_planned |   stashed |   preserved_plans |   candidate_list_builds |   candidate_evals |
|:------------|-------:|------------:|--------------------:|--------:|----------:|----------:|------------------:|----------------------:|----------:|------------------:|------------------------:|------------------:|
| (1, 'orig') |     86 |          85 |                   1 |      85 |         0 |        50 |             25723 |                     0 |         0 |                 0 |                 2736403 |           7535621 |

Success count per density (10 runs each = 5 scenarios x 2 seeds):

|                                    |   orig |   cache |   restore |   combo |
|:-----------------------------------|-------:|--------:|----------:|--------:|
| (1, 'random-32-32-20', 100)        |     10 |     nan |       nan |     nan |
| (1, 'random-32-32-20', 150)        |     10 |     nan |       nan |     nan |
| (1, 'random-32-32-20', 200)        |      5 |     nan |       nan |     nan |
| (1, 'random-32-32-20', 250)        |      6 |     nan |       nan |     nan |
| (1, 'room-64-64-8', 100)           |     10 |     nan |       nan |     nan |
| (1, 'room-64-64-8', 200)           |      5 |     nan |       nan |     nan |
| (1, 'warehouse-10-20-10-2-1', 100) |      3 |     nan |       nan |     nan |
| (1, 'warehouse-10-20-10-2-1', 150) |      1 |     nan |       nan |     nan |
| (1, 'warehouse-10-20-10-2-1', 200) |      0 |     nan |       nan |     nan |

Paired outcome comparison vs original (same map/scenario/N/seed; ratios are geometric means, 95% bootstrap CI over configs):



## S3 serial runtime (uninstrumented, 3 repetitions, rotated variant order)

(no S3 data)
