# MD-PIBT

## Install

1. The code requires the external library [BOOST](https://www.boost.org/), [spdlog](https://github.com/gabime/spdlog), and [fmt](https://github.com/fmtlib/fmt):
    ```shell
    sudo apt install libboost-all-dev libspdlog-dev libfmt-dev
    ```

2. Compile:
    ```shell
    bash compile.sh
    ```

## Run

Run EPIBT in `maps/random-32-32-20.json` with simulation window 1, planning window 3, 200 agents, max revisit 10, and MAPF-rotation model:
```shell
./build/mdpibt --scenario KIVA --map maps/random-32-32-20.json --solver EPIBT --simulation_time 1000 --simulation_window 1 --planning_window 3 --force_new_logdir True --pibt_window_size 3 --pibt_sim_window 3 --agentNum 200 --seed 42 --screen 1 --save_result true --pibt_max_replan 10 --rotation true --cutoffTime 1
```

Run MD-PIBT with simulation/planning window 3, 200 agents, max replan 1000, avoid planned agents while finding paths (the PIBT logic), and MAFP-rotation model:

```shell
 ./build/mdpibt --scenario KIVA --map maps/random-32-32-20.json --solver MDPIBT --simulation_time 1000 --simulation_window 3 --planning_window 3 --force_new_logdir True --pibt_window_size 3 --pibt_sim_window 3 --agentNum 200 --seed 3 --screen 1 --save_result true --pibt_max_replan 1000 --rotation true --cutoffTime 3 --mdpibt_get_path_mode avoid_visited --mdpibt_max_bump_agents 100 --mdpibt_allow_replan_l2h true --mdpibt_add_soft_edges true
```

Run MD-PIBT with simulation/planning window 3, 200 agents, max replan 1000, avoid higher priority agents and agents planned in current call stack while finding paths (the EPIBT logic), and MAFP-rotation model:

```shell
./build/mdpibt --scenario KIVA --map maps/random-32-32-20.json --solver MDPIBT --simulation_time 1000 --simulation_window 3 --planning_window 3 --force_new_logdir True --pibt_window_size 3 --pibt_sim_window 3 --agentNum 200 --seed 3 --screen 1 --save_result true --pibt_max_replan 1000 --rotation false --cutoffTime 3 --mdpibt_get_path_mode avoid_high_p_and_curr --mdpibt_max_bump_agents 100 --mdpibt_allow_replan_l2h true --mdpibt_add_soft_edges true
```