#!/bin/zsh
set -e
export PORT=8085 USE_ROUTES=0 NOVA_PROFILE=""
cd "$(dirname "$0")"
export PATH="$HOME/.local/bin:/opt/homebrew/bin:/usr/local/bin:$PATH"
if [[ -z "$(command -v node)" && -f "$HOME/.nvm/nvm.sh" ]]; then
  source "$HOME/.nvm/nvm.sh"
fi
if [[ "${LOCAL_ROADS:-1}" == 1 ]]; then
  ./scripts/roads.sh || echo "OSRM unavailable. Using estimates."
fi
if curl --max-time 1 -fsS http://127.0.0.1:8085/snapshot 2>/dev/null | grep -q delhishelterboard; then
  open http://127.0.0.1:8085
  exit 0
fi
if [[ ! -x .venv/bin/python ]]; then
  uv venv --python 3.12
  uv pip install -r requirements.txt
fi
if [[ ! -f web/out/index.html ]]; then
  npm ci --prefix web
  npm run build --prefix web
fi
( for i in {1..30}; do
    if curl -fsS http://127.0.0.1:8085/snapshot >/dev/null 2>&1; then
      open http://127.0.0.1:8085
      break
    fi
    sleep 1
  done ) &
exec .venv/bin/python local.py
