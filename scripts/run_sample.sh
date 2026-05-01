#!/usr/bin/env bash
set -euo pipefail
python -m devflow_agents.cli run \
  --input data/sample_prd.md \
  --input data/sample_issue.md \
  --input data/sample_meeting.md \
  --repo data/sample_repo \
  --provider mock \
  --output runs/sample
