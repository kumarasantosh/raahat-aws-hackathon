#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
export SAM_CLI_TELEMETRY=0 AWS_DEFAULT_REGION=ap-south-1 AWS_EC2_METADATA_DISABLED=true
export DOCKER_HOST="unix://$HOME/.colima/raahat/docker.sock"
if ! docker info >/dev/null 2>&1; then
  colima start raahat --cpu 3 --memory 5 --disk 24 --activate=false
fi
test "$(docker info --format '{{.Architecture}}')" = aarch64
sam validate --lint --region ap-south-1
# Keep the web dependencies, local settings and virtualenv out of the build context.
stage=$(mktemp -d "$PWD/.stage.XXXXXX")
trap 'rm -rf "$stage"' EXIT
cp -R template.yaml samconfig.toml .dockerignore planner backend ingest data simulator contracts Makefile engine.py requirements.txt "$stage/"
# Match the local ARM64 container runtime without changing the cloud template.
sed -i '' '/^      Runtime: python3.12$/i\
      Architectures: [arm64]
/^      PackageType: Image$/i\
      Architectures: [arm64]
' "$stage/template.yaml"
(cd "$stage" && sam build --use-container --build-dir "$OLDPWD/.aws-sam/build")
