#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
stage=$(mktemp -d)
trap 'rm -rf "$stage"' EXIT
mkdir -p "$stage"/{backend,contracts,planner,operations}
cp requirements.txt deploy/Dockerfile "$stage/"
cp backend/{__init__.py,adapters.py,parse_report.py,common.py,requirements.txt} "$stage/backend/"
cp contracts/schema.py "$stage/contracts/"
cp planner/{__init__.py,audit.py,routing.py,weights.py} "$stage/planner/"
cp operations/*.{py,html,js,css} "$stage/operations/"
chmod -R a+rX "$stage"
docker build --platform linux/arm64 -t raahat-operations:local "$stage"
