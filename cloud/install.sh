#!/usr/bin/env bash
# One-command install for the n8n hub on a fresh Ubuntu VM (Oracle Always Free, ARM or AMD).
# Usage (on the VM):  bash install.sh
set -euo pipefail
cd "$(dirname "$0")"

say(){ printf '\n\033[1;32m==> %s\033[0m\n' "$*"; }

say "1/6 Installing Docker"
if ! command -v docker >/dev/null; then
  curl -fsSL https://get.docker.com | sudo sh
  sudo usermod -aG docker "${SUDO_USER:-ubuntu}" || true
fi
DOCKER="sudo docker"

say "2/6 Opening ports 80/443 (Oracle Ubuntu images block them in iptables by default)"
for p in 80 443; do
  sudo iptables -C INPUT -p tcp --dport $p -j ACCEPT 2>/dev/null || \
    sudo iptables -I INPUT 6 -m state --state NEW -p tcp --dport $p -j ACCEPT
done
sudo apt-get install -y -qq iptables-persistent >/dev/null 2>&1 || true
sudo netfilter-persistent save >/dev/null 2>&1 || true

say "3/6 Creating .env (secrets generated here, never leave this server)"
if [ ! -f .env ]; then
  IP=$(curl -fsS https://api.ipify.org)
  D="$(echo "$IP" | tr . -).sslip.io"
  cat > .env <<EOF
N8N_HOST=n8n.$D
CHAT_HOST=chat.$D
SOCIAL_HOST=social.$D
N8N_VERSION=2.48.6
LOCAL_MODEL=qwen2.5:7b
N8N_ENCRYPTION_KEY=$(openssl rand -hex 32)
FREELLMAPI_ENCRYPTION_KEY=$(openssl rand -hex 32)
WEBUI_SECRET_KEY=$(openssl rand -hex 32)
POSTIZ_JWT_SECRET=$(openssl rand -hex 32)
EOF
  chmod 600 .env
  echo "Created .env — BACK IT UP NOW (it decrypts every saved credential)."
fi
set -a; . ./.env; set +a

say "4/6 Pulling images"
if ! $DOCKER compose pull n8n 2>/dev/null; then
  echo "n8n $N8N_VERSION not found, falling back to stable"
  sed -i 's/^N8N_VERSION=.*/N8N_VERSION=stable/' .env
fi
for svc in n8n freellmapi caddy; do $DOCKER compose pull "$svc" || echo "WARNING: could not pull $svc"; done

say "5/6 Starting n8n + FreeLLMAPI + HTTPS, then the social scheduler (Postiz)"
$DOCKER compose up -d n8n caddy
$DOCKER compose up -d freellmapi || echo "WARNING: FreeLLMAPI did not start (see: sudo docker compose logs freellmapi)"
(cd postiz && $DOCKER compose --env-file ../.env up -d) || echo "WARNING: Postiz did not start (see: cd postiz && sudo docker compose logs)"
# Optional private AI chat (Ollama + Open WebUI, ~5 GB model): sudo docker compose --profile chat up -d
sleep 20

say "6/6 Importing the audited workflows from this repo (all arrive switched OFF)"
if ls ../workflows/*.json >/dev/null 2>&1; then
  $DOCKER compose exec -T n8n n8n import:workflow --separate --input=/import || \
    echo "Import failed — create the owner account first, then run: sudo docker compose exec n8n n8n import:workflow --separate --input=/import"
fi

cat <<EOF

DONE.
  n8n:        https://$N8N_HOST    (automations; create the owner account now)
  AI chat:    https://$CHAT_HOST   (first signup = admin; approve Christine after she signs up)
  Social:     https://$SOCIAL_HOST (post scheduler; after you and Christine sign up, set POSTIZ_DISABLE_REGISTRATION=true in .env)
  FreeLLMAPI: private. From your PC run
              ssh -L 3001:127.0.0.1:3001 ubuntu@<this-server-ip>
              then open http://localhost:3001
  FreeLLMAPI first-run setup code:
EOF
$DOCKER compose logs freellmapi 2>/dev/null | grep -i -m1 "setup" || echo "  (run: sudo docker compose logs freellmapi | grep -i setup)"
