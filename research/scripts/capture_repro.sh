#!/usr/bin/env bash
# Records the software/hardware context of the study.
set -u; source "$(dirname "$0")/study_config.sh"; mkdir -p $STUDY
{ echo "date_utc: $(date -u +%FT%TZ)"
  echo "git_commit: $(git -C $RESEARCH rev-parse HEAD)"; echo "git_status_dirty_files: $(git -C $RESEARCH status --porcelain | wc -l)"
  echo "upstream_MDPIBT.py_sha256: $(sha256sum $RESEARCH/../oneshot/MD-PIBT/MDPIBT.py | cut -d' ' -f1)"
  echo "python: $($PY --version 2>&1)"; echo "kernel: $(uname -sr)"
  echo "cpu: $(grep -m1 'model name' /proc/cpuinfo | cut -d: -f2 | xargs)"; echo "nproc: $(nproc)"
  echo "mem: $(grep MemTotal /proc/meminfo)"
  echo "pip_freeze:"; $PY -m pip freeze | sed 's/^/  /'
  echo "study_config:"; sed 's/^/  /' $RESEARCH/scripts/study_config.sh; echo "COMMON: $COMMON"
} > $STUDY/REPRODUCIBILITY.txt
