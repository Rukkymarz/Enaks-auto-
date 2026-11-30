#!/usr/bin/env bash
# Nightly backup: exports every workflow (no credentials) to ./backups/<date>/
# Install once:  (crontab -l 2>/dev/null; echo "0 4 * * * cd $PWD && bash backup.sh") | crontab -
set -euo pipefail
cd "$(dirname "$0")"
D=backups/$(date +%F); mkdir -p "$D"
sudo docker compose exec -T n8n n8n export:workflow --all --separate --output=/tmp/wf >/dev/null
sudo docker compose cp n8n:/tmp/wf/. "$D/"
ls -1d backups/*/ | head -n -14 | xargs -r rm -rf   # keep 14 days
echo "Backed up $(ls "$D" | wc -l) workflows to $D"
