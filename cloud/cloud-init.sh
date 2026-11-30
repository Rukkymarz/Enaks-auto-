#!/bin/bash
# Paste into Oracle "Create compute instance" > Advanced options > Management > Cloud-init script.
# Runs once at first boot: installs Docker, opens 80/443, starts n8n + FreeLLMAPI + Postiz with HTTPS.
# Progress log on the server: /var/log/hub-install.log   Finished marker: /opt/enaks/cloud/INSTALL_DONE
exec > /var/log/hub-install.log 2>&1
set -x
export DEBIAN_FRONTEND=noninteractive HOME=/root
apt-get update -y && apt-get install -y git curl openssl
git clone https://github.com/Rukkymarz/Enaks-auto- /opt/enaks
cd /opt/enaks/cloud && bash install.sh && touch INSTALL_DONE
(crontab -l 2>/dev/null; echo "0 4 * * * cd /opt/enaks/cloud && bash backup.sh") | crontab -
