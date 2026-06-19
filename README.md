# Multi Dependency PIBT (MD-PIBT)

[![arXiv](https://img.shields.io/badge/arXiv-2603.23405-b31b1b.svg)](https://arxiv.org/abs/2603.23405)
[![IROS 2026](https://img.shields.io/badge/IROS-2026-684A8E.svg)](https://2026.ieee-iros.org/)
[![License](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE.txt)

This repository is the official implementation of MD-PIBT, introduced in the paper [Planning over MAPF Agent Dependencies via Multi-Dependency PIBT](https://arxiv.org/abs/2603.23405), and published in IROS 2026. MD-PIBT generlizes PIBT [1] and EPIBT [2] by allowing each agent to bump into multiple agents while planning for a multi-step windowed path for each agent, using the concept of **Agent Dependency Graph**. A running example is shown below.

<figure>
  <img src="assets/adg.png" alt="Agent Dependency Graph">
  <figcaption>Multi-Dependence PIBT (MD-PIBT) builds and searches over an <em>Agent Dependency Graph</em>. Left shows a scenario for planning with a window size of 3, with initial path preferences drawn. Assume all agents' safe paths are waiting at their current location. (1) Let MD-PIBT start planning with A. A's path conflicts with B, D, and E's safe path, causing A to have <em>hard dependencies</em> on them. Thus, B, D, E need to be planned next. Given multiple agents, we plan in alphabetical order. (2) When B plans, B's path collides with C and A's safe path. Since A is already planned, we record a <em>soft dependency</em> between B and A. (3-6) This logic continues until planning F. (7) F fails to find a collision-free path. When this occurs, F requires a parent (in this case C) to <em>replan</em>. The replan request unplans C which includes removing downstream dependencies and converting soft dependencies to C to hard dependencies. (8) Suppose that C replans by moving down, which does not intersect with F's safe path. Then F is not included in the AgDG. (9) After planning all agents in the AgDG, we can move on to plan other agents not in the AgDG (not depicted).</figcaption>
</figure>


## Code

Each directory contains an implementation of MD-PIBT for one-shot/lifelong MAPF of different agent dyanmic models:

1. `lifelong`: Lifelong MAPF with Pebble Motion and Rotational Motion agents.
2. `oneshot-pm`: oneshot MAPF with Pebble Motion agents.
3. `oneshot-pmla`: oneshot MAPF with Pebble Motion with large agent.

Detailed instructions on building and using the code are inside each corresponding directory.

## Demo

Our experiments show that MD-PIBT significantly outperform EPIBT [2] in terms of coordinating agents of heterogeneous sizes. A visualization is shown below.

<table>
  <tr>
    <td align="center"><img src="assets/simple_bigagents_EPIBT.gif" alt="EPIBT-PMLA" width="100%"/><br/><b>EPIBT</b></td>
    <td align="center"><img src="assets/simple_bigagents_MDPIBT.gif" alt="MDPIBT-PMLA" width="100%"/><br/><b>MD-PIBT</b></td>
  </tr>
</table>

## License

This software is released under the MIT License, see [LICENSE.txt](LICENSE.txt).


## Cite

```bibtex
@inproceedings{Jiang2026md-pibt,
  author    = {Zixiang Jiang and Yulun Zhang and Rishi Veerapaneni and Jiaoyang Li},
  title     = {Planning over MAPF Agent Dependencies via Multi-Dependency PIBT},
  booktitle = {Proceedings of the IEEE/RSJ International Conference on Intelligent Robots and Systems (IROS)},
  pages     = {},
  year      = {2026}
}
```

## References
[1] Keisuke Okumura, Manao Machida, Yasumasa Tamura, Xavier Défago, "Priority Inheritance with Backtracking for Iterative Multi-agent Path Finding," in Artificial Intelligence, 2022.

[2] Egor Yukhnevich, Anton Andreychuk, “Enhancing pibt via multi-action operations,” in AAAI, 2025.