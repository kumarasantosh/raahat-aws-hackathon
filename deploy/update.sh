#!/bin/bash
# Run on the instance after pushing new commits: ssh or EC2 Instance Connect, then: sudo bash ~/raahat/deploy/update.sh
set -euxo pipefail
cd /home/ubuntu/raahat
sudo -u ubuntu git pull
sudo -u ubuntu uv pip install -r requirements-cloud.txt
sudo -u ubuntu npm ci --prefix web
sudo -u ubuntu env NEXT_PUBLIC_API_URL="" npm run build --prefix web
systemctl restart raahat
