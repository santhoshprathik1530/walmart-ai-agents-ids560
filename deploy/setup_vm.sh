#!/usr/bin/env bash
# Run on the Oracle Cloud VM, inside the unpacked bundle:
#     tar -xzf walmart_store_app.tar.gz && cd walmart_store_app && bash setup_vm.sh
# Re-run it any time (for example after copying a new bundle): it rebuilds the image and restarts the app.
#
# What it does: installs Docker (Ubuntu or Oracle Linux), adds swap on small VMs, opens port 80 in the VM's own
# firewall, asks for the OpenRouter key once, builds the image and starts the app on http://<public-ip>/ with
# automatic restart. Port 80 must ALSO be opened in the Oracle console (VCN security list): see DEPLOY.md, step 1.
set -euo pipefail

APP_NAME=walmart-store-app
PORT=${PORT:-80}
HERE="$(cd "$(dirname "$0")" && pwd)"
cd "$HERE"
say() { printf '\n\033[1;34m==> %s\033[0m\n' "$*"; }

# ---------------------------------------------------------------- 1. Docker
if ! command -v docker >/dev/null 2>&1; then
  say "Installing Docker"
  if command -v apt-get >/dev/null 2>&1; then                     # Ubuntu (Oracle's Canonical Ubuntu images)
    sudo apt-get update -y
    sudo apt-get install -y docker.io
  elif command -v dnf >/dev/null 2>&1; then                       # Oracle Linux 8 / 9
    sudo dnf install -y dnf-plugins-core
    sudo dnf config-manager --add-repo https://download.docker.com/linux/centos/docker-ce.repo
    sudo dnf install -y docker-ce docker-ce-cli containerd.io
  else
    echo "Unknown Linux: install Docker by hand, then run this script again." >&2; exit 1
  fi
  sudo systemctl enable --now docker
fi
DOCKER="docker"
docker info >/dev/null 2>&1 || DOCKER="sudo docker"

# ---------------------------------------------------------------- 2. Swap on small VMs (AMD micro has 1 GB RAM)
MEM_MB=$(awk '/MemTotal/ {print int($2/1024)}' /proc/meminfo)
if [ "$MEM_MB" -lt 3000 ] && ! swapon --show | grep -q .; then
  say "Adding a 2 GB swap file (this VM has ${MEM_MB} MB RAM)"
  sudo fallocate -l 2G /swapfile || sudo dd if=/dev/zero of=/swapfile bs=1M count=2048
  sudo chmod 600 /swapfile && sudo mkswap /swapfile && sudo swapon /swapfile
  grep -q '^/swapfile' /etc/fstab || echo '/swapfile none swap sw 0 0' | sudo tee -a /etc/fstab >/dev/null
fi

# ---------------------------------------------------------------- 3. VM firewall (the Oracle console rule is separate)
say "Opening port $PORT in the VM firewall"
if command -v firewall-cmd >/dev/null 2>&1 && sudo firewall-cmd --state >/dev/null 2>&1; then
  sudo firewall-cmd --permanent --add-port="$PORT"/tcp && sudo firewall-cmd --reload
elif command -v iptables >/dev/null 2>&1; then
  # Oracle's Ubuntu images end the INPUT chain with a REJECT rule: put ours first so it comes before it.
  if ! sudo iptables -C INPUT -p tcp --dport "$PORT" -m state --state NEW -j ACCEPT 2>/dev/null; then
    sudo iptables -I INPUT 1 -p tcp --dport "$PORT" -m state --state NEW -j ACCEPT
  fi
  if command -v netfilter-persistent >/dev/null 2>&1; then
    sudo netfilter-persistent save
  else
    sudo DEBIAN_FRONTEND=noninteractive apt-get install -y iptables-persistent >/dev/null 2>&1 && sudo netfilter-persistent save || true
  fi
fi

# ---------------------------------------------------------------- 4. API key (used for 'Run the agent' and the chat)
if [ ! -f app/.env ]; then
  say "OpenRouter key"
  echo "Paste your OPENROUTER_API_KEY (typing is hidden), or press Enter to skip:"
  echo "(without a key the saved answers still work; live runs and the chat do not)"
  read -rs KEY || true
  echo
  umask 077
  { [ -n "${KEY:-}" ] && echo "OPENROUTER_API_KEY=$KEY"; echo "LLM_MODEL=anthropic/claude-haiku-5.5,free"; } > app/.env
fi
chmod 600 app/.env

# ---------------------------------------------------------------- 5. Build and run
say "Building the app image (first time: about 5-10 minutes)"
$DOCKER build -t "$APP_NAME" .

say "Starting the app"
$DOCKER rm -f "$APP_NAME" >/dev/null 2>&1 || true
$DOCKER run -d --name "$APP_NAME" --restart unless-stopped \
  -p "$PORT":8501 \
  -v "$HERE/app/data":/app/data \
  -v "$HERE/app/.env":/app/.env:ro \
  "$APP_NAME" >/dev/null

for _ in $(seq 1 30); do
  curl -fs "http://localhost:$PORT/_stcore/health" >/dev/null 2>&1 && break
  sleep 2
done
if curl -fs "http://localhost:$PORT/_stcore/health" >/dev/null 2>&1; then
  say "Running. Open http://<this VM's public IP>$( [ "$PORT" = 80 ] || echo ":$PORT" )/ in a browser."
  echo "If the page does not load from your laptop, add the ingress rule in the Oracle console (DEPLOY.md, step 1)."
else
  echo "The app did not answer yet. Logs: $DOCKER logs $APP_NAME" >&2; exit 1
fi
