#!/usr/bin/env bash
# Full controlled study: S1 (parallel) -> S2 (parallel) -> S3 (serial timing, run last and alone).
set -u; D=$(dirname "$0"); source $D/study_config.sh
bash $D/capture_repro.sh
echo "S1 start $(date -u +%T)"; bash $D/study_s1_outcomes.sh; echo "S1 end $(date -u +%T)"
echo "S2 start $(date -u +%T)"; bash $D/study_s2_paired.sh;  echo "S2 end $(date -u +%T)"
echo "S3 start $(date -u +%T)"; bash $D/study_s3_timing.sh;  echo "S3 end $(date -u +%T)"
