S2 per-window plan quality, restoration (rooted) vs original on identical inputs (multi-dependency setting)

- driver=orig: runs=30; sum of goal-distance at window end: orig 13426762, restore 13427065 (diff +303, +0.002%); runs better/worse/equal 6/14/10; sign test p=0.115; Wilcoxon p=0.054; agents making progress diff -62; forced waits diff -19 (orig total 74)
- driver=restore: runs=30; sum of goal-distance at window end: orig 13511918, restore 13511942 (diff +24, +0.000%); runs better/worse/equal 6/13/11; sign test p=0.167; Wilcoxon p=0.456; agents making progress diff -28; forced waits diff -20 (orig total 84)

- forced waits, driver=orig: runs fewer/more/equal 6/2/22; sign test p=0.2891; Wilcoxon p=0.1405
- forced waits, driver=restore: runs fewer/more/equal 8/3/19; sign test p=0.2266; Wilcoxon p=0.1056
