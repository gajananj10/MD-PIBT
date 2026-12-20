#!/usr/bin/env bash
# Full Stage 9 campaign. The two investigations run as separate processes with separate outputs;
# 'none' (plain) runs are the behavioural reference for the observation-only verification.
set -u; D=$(dirname "$0")
for solver in small large; do
  for inv in none waste parent; do
    echo "$(date -Is) start $solver $inv"; bash $D/stage9_run.sh $solver $inv; echo "$(date -Is) done $solver $inv"
  done
done
