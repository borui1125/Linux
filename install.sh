
#!/bin/bash

set -euo pipefail

cd "$(dirname "$0")"

if [[ $EUID -ne 0 ]]; then
    echo "Please run: sudo bash install.sh"
    exit 1
fi

echo "================================"
echo "     Mamba-IoT Installer"
echo "================================"

# 1. Network configuration
read -rp "Admin computer IP: " ADMIN_IP
read -rp "Phone IP: " PHONE_IP

# 2. Install dependencies
echo "[1/7] Installing dependencies..."

apt-get update
apt-get install -y nginx nftables curl python3 openssh-server

if ! command -v docker >/dev/null 2>&1; then
    apt-get install -y docker.io
fi

if ! docker compose version >/dev/null 2>&1; then
    if apt-cache show docker-compose-v2 >/dev/null 2>&1; then
        apt-get install -y docker-compose-v2
    else
        echo "Please install Docker Compose v2 first."
        exit 1
    fi
fi

# 3. Validate IP addresses
python3 - "$ADMIN_IP" "$PHONE_IP" <<'PY'
import ipaddress
import sys

for value in sys.argv[1:]:
    ipaddress.IPv4Address(value)
PY

# 4. Configure firewall
echo "[2/7] Configuring firewall..."

TEMP_FILE=$(mktemp)
trap 'rm -f "$TEMP_FILE"' EXIT

sed \
    -e "s/__ADMIN_IP__/$ADMIN_IP/g" \
    -e "s/__PHONE_IP__/$PHONE_IP/g" \
    deployment/mamba-firewall.nft > "$TEMP_FILE"

nft -c -f "$TEMP_FILE"

install -m 644 "$TEMP_FILE" /etc/mamba-firewall.nft

install -m 644 deployment/mamba-firewall.service \
    /etc/systemd/system/mamba-firewall.service

# 5. Configure Nginx
echo "[3/7] Configuring Nginx..."

install -m 644 deployment/nginx.conf \
    /etc/nginx/sites-available/mamba-iot

ln -sfn /etc/nginx/sites-available/mamba-iot \
    /etc/nginx/sites-enabled/mamba-iot

rm -f /etc/nginx/sites-enabled/default

nginx -t

# 6. Enable system services
echo "[4/7] Enabling services..."

systemctl daemon-reload

systemctl enable mamba-firewall
systemctl reload-or-restart mamba-firewall

systemctl enable --now docker
systemctl enable --now nginx
systemctl enable --now ssh

# 7. Build and start container
echo "[5/7] Starting Docker container..."

docker compose up -d --build

# 8. Reload Nginx
echo "[6/7] Reloading Nginx..."

systemctl reload nginx

# 9. Health check
echo "[7/7] Checking application..."

curl --fail --show-error \
    --retry 10 \
    --retry-connrefused \
    --retry-delay 2 \
    http://127.0.0.1/api/status

echo
echo "================================"
echo "    Installation completed!"
echo "================================"

echo "Available IP addresses:"
hostname -I

docker compose ps

