#!/bin/zsh
# Checks Codex's batch 3 folders as they are finished (NOTES.md + stills), for up to 8 hours.
cd "$(dirname $0)/../.."
R=out/reconstruction
for i in {1..160}; do
  .venv/bin/python tools/model_check/muse_check.py 2>&1 | grep -v "^$"
  left=0
  for b in speedwell-works vulcan-works miller-last-works express-boot globe-leather-works crown; do
    [[ -f $R/$b/MUSE-CHECK.md ]] || left=$((left+1))
  done
  [[ $left == 0 ]] && { echo "all batch 3 checked"; exit 0; }
  sleep 180
done
echo "stopped after 8 hours; $left batch 3 buildings not checked"
