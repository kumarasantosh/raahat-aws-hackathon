#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
export DOCKER_HOST="unix://$HOME/.colima/raahat/docker.sock" AWS_EC2_METADATA_DISABLED=true SAM_CLI_TELEMETRY=0 AWS_DEFAULT_REGION=ap-south-1
if ! docker info >/dev/null 2>&1; then colima start raahat --activate=false; fi
if ! test -f .aws-sam/build/template.yaml || ! docker image inspect planner:py312 >/dev/null 2>&1; then
  ./aws-tools/build.sh
fi
sam local invoke Api --template .aws-sam/build/template.yaml --event aws-tools/snapshot-event.json | python3 -c 'import sys,json; response=json.load(sys.stdin); assert response["statusCode"]==200; print("Local SAM snapshot:",response["body"])'
sam local invoke Planner --template .aws-sam/build/template.yaml --event aws-tools/plan-event.json | python3 -c 'import sys,json; d=json.load(sys.stdin); assert d["vans"]==13 and d["assignments"]>0; print("Local SAM planner:",json.dumps(d,indent=2))'
