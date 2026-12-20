#!/usr/bin/env bash
# Re-run after the S1 liveness finding (01_formal_preservation_conditions.md §6).
#  1. archive v1 (cascade, R0-R4) restore/combo data unchanged under *_v1cascade
#  2. S1 for the revised variants (rooted, R0-R5); orig/cache S1 parts are reused (code path unchanged;
#     S3 re-checks this by solution hash)
#  3. S2 paired windows with the revised variant set (fresh)
#  4. S3 serial timing for orig, cache, restore(rooted), combo(rooted+cache)
set -u; D=$(cd "$(dirname "$0")" && pwd); source $D/study_config.sh
for B in $SETTINGS; do
  if [ ! -d $STUDY/s1_b${B}_v1cascade ]; then
    mkdir -p $STUDY/s1_b${B}_v1cascade/parts
    mv $STUDY/s1_b$B/parts/restore__* $STUDY/s1_b$B/parts/combo__* $STUDY/s1_b${B}_v1cascade/parts/
    [ -d $STUDY/s2_b$B ] && mv $STUDY/s2_b$B $STUDY/s2_b${B}_v1cascade
  fi
done
bash $D/capture_repro.sh
echo "S1r start $(date -u +%T)"; bash $D/study_s1_outcomes.sh; echo "S1r end $(date -u +%T)"
echo "S2r start $(date -u +%T)"; bash $D/study_s2_paired.sh;  echo "S2r end $(date -u +%T)"
echo "S3 start $(date -u +%T)";  bash $D/study_s3_timing.sh;  echo "S3 end $(date -u +%T)"
