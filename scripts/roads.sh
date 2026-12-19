#!/usr/bin/env bash
# Prepare an OSM car graph once, then run a loopback-only OSRM server.
set -euo pipefail
export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"
if [[ "$(uname -s)" == Darwin ]]; then
  export DOCKER_HOST="unix://$HOME/.colima/raahat/docker.sock"
  if ! docker info >/dev/null 2>&1; then
    colima start raahat --cpu 3 --memory 5 --disk 24 --activate=false
  fi
fi
image=ghcr.io/project-osrm/osrm-backend:v6.0.0
volume=raahat-delhi-v6
name=raahat-delhi-osrm
url=https://download.openstreetmap.fr/extracts/asia/india/national_capital_territory_of_delhi-latest.osm.pbf
if docker container inspect "$name" >/dev/null 2>&1; then
  if [[ "$(docker inspect -f '{{.State.Running}}' "$name")" != true ]]; then
    docker start "$name"
  fi
else
  docker volume create "$volume" >/dev/null
  docker image inspect "$image" >/dev/null 2>&1 || docker pull "$image"
  worker=(docker run --rm --network none -v "$volume:/data")
  if ! "${worker[@]}" "$image" test -f /data/ready; then
    curl -fsSL --retry 2 "$url" | "${worker[@]}" -i "$image" sh -c 'cat >/data/delhi.osm.pbf'
    "${worker[@]}" "$image" osrm-extract -t 3 -p /opt/car.lua /data/delhi.osm.pbf
    "${worker[@]}" "$image" osrm-partition -t 3 /data/delhi.osrm
    "${worker[@]}" "$image" osrm-customize -t 3 /data/delhi.osrm
    "${worker[@]}" "$image" touch /data/ready
  fi
  docker run -d --name "$name" --read-only --cap-drop ALL --security-opt no-new-privileges \
    --restart unless-stopped -v "$volume:/data:ro" -p 127.0.0.1:5001:5000 "$image" \
    osrm-routed --algorithm mld -t 3 --max-table-size 600 --verbosity WARNING /data/delhi.osrm
fi
for attempt in {1..30}; do
  if curl -fs --max-time 3 'http://127.0.0.1:5001/table/v1/driving/77.2286,28.6675;77.2195,28.6427' | grep -q '"code":"Ok"'; then
    echo "Delhi OSRM is ready at http://127.0.0.1:5001"
    exit 0
  fi
  sleep 1
done
echo "Delhi routing check failed. Inspect docker logs $name." >&2
exit 1
