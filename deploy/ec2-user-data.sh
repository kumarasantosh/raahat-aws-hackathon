#!/bin/bash
# Raahat on one EC2 instance (Ubuntu 24.04, ap-south-1). Paste as EC2 "User data".
# Edit the five values below before launching.
set -euxo pipefail
REPO_URL="https://github.com/<your-github-user>/raahat.git"
NOVA_PROFILE=""                 # e.g. apac.amazon.nova-lite-v1:0 (from aws bedrock list-inference-profiles); empty = manual fields only
NOVA_REGION="ap-south-1"
LOCATION_REGION="ap-south-1"    # a region where Amazon Location Routes is offered
USE_ROUTES="1"                  # 1 = Amazon Location route matrix, 0 = approximate travel

apt-get update -y
apt-get install -y git curl ca-certificates
curl -fsSL https://deb.nodesource.com/setup_22.x | bash -
apt-get install -y nodejs
curl -LsSf https://astral.sh/uv/install.sh | env UV_INSTALL_DIR=/usr/local/bin sh

sudo -u ubuntu git clone "$REPO_URL" /home/ubuntu/raahat
cd /home/ubuntu/raahat
sudo -u ubuntu uv venv --python 3.12
sudo -u ubuntu uv pip install -r requirements-cloud.txt
sudo -u ubuntu npm ci --prefix web
sudo -u ubuntu env NEXT_PUBLIC_API_URL="" npm run build --prefix web

cat > /etc/systemd/system/raahat.service <<UNIT
[Unit]
Description=Raahat
After=network-online.target
[Service]
User=ubuntu
WorkingDirectory=/home/ubuntu/raahat
Environment=RAAHAT_HOST=0.0.0.0
Environment=PORT=80
Environment=LIVE_WEATHER=1
Environment=USE_ROUTES=$USE_ROUTES
Environment=LOCATION_REGION=$LOCATION_REGION
Environment=NOVA_PROFILE=$NOVA_PROFILE
Environment=NOVA_REGION=$NOVA_REGION
Environment=AWS_DEFAULT_REGION=ap-south-1
AmbientCapabilities=CAP_NET_BIND_SERVICE
ExecStart=/home/ubuntu/raahat/.venv/bin/python local.py
Restart=always
[Install]
WantedBy=multi-user.target
UNIT
systemctl daemon-reload
systemctl enable --now raahat
