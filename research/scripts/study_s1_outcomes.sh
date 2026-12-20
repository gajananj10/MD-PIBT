#!/usr/bin/env bash
# S1: end-to-end outcomes, independent trajectories, 4 variants, both settings. Counters are
# deterministic so runs execute in parallel; wall-clock from S1 is NOT used for runtime claims.
set -u; source "$(dirname "$0")/study_config.sh"
for B in $SETTINGS; do
  KEEP_PATHS=0 bash $RESEARCH/scripts/run_variants.sh $STUDY/s1_b$B "$S1_CONFIGS" $B "$S1_SEEDS" $VARIANTS
done
