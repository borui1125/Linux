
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
read -rp "Server IP: " SERVER_IP

# 2. Validate IP addresses
python3 - "$ADMIN_IP" "$PHONE_IP" "$SERVER_IP" <<'PY'
import ipaddress
import sys

admin, phone, server = [
    ipaddress.IPv4Address(value)
    for value in sys.argv[1:]
]

if admin == server or phone == server:
    sys.exit("Error: Client IP cannot equal server IP.")
PY

# Check server IP
if ! ip -4 -o addr show | awk '{print $4}' \
    | cut -d/ -f1 | grep -Fx "$SERVER_IP" >/dev/null; then
    echo "Error: Server IP does not belong to this device."
    exit 1
fi

# Check SSH source when available
if [[ -n "${SSH_CONNECTION:-}" ]]; then
    SSH_CLIENT_IP="${SSH_CONNECTION%% *}"

    if [[ "$ADMIN_IP" != "$SSH_CLIENT_IP" ]]; then
        echo "Error: Admin IP differs from SSH source."
        echo "Current SSH source: $SSH_CLIENT_IP"
        exit 1
    fi
fi

# 3. Install dependencies
echo "[1/8] Installing dependencies..."

apt-get update
apt-get install -y \
    nginx nftables curl python3 \
    openssh-server openssl

if ! command -v docker >/dev/null 2>&1; then
    apt-get install -y docker.io
fi

if ! docker compose version >/dev/null 2>&1; then
    for PACKAGE in docker-compose-v2 \
        docker-compose-plugin docker-compose; do

        VERSION=$(apt-cache policy "$PACKAGE" \
            | awk '/Candidate:/ {print $2}')

        if [[ -z "$VERSION" || "$VERSION" == "(none)" ]]; then
            continue
        fi

        if [[ "$PACKAGE" == "docker-compose" ]] &&
           ! dpkg --compare-versions "${VERSION#*:}" ge 2; then
            continue
        fi

        if apt-get install -y "$PACKAGE"; then
            if docker compose version >/dev/null 2>&1; then
                break
            fi
        fi
    done
fi

if ! docker compose version >/dev/null 2>&1; then
    echo "Error: Docker Compose plugin is unavailable."
    exit 1
fi

# 4. Generate HTTPS certificate
echo "[2/8] Generating TLS certificate..."

bash ./generate-cert.sh "$SERVER_IP"

# 5. Configure firewall
echo "[3/8] Configuring firewall..."

TEMP_FILE=$(mktemp)
trap 'rm -f "$TEMP_FILE"' EXIT

sed \
    -e "s/__ADMIN_IP__/$ADMIN_IP/g" \
    -e "s/__PHONE_IP__/$PHONE_IP/g" \
    deployment/mamba-firewall.nft > "$TEMP_FILE"

nft -c -f "$TEMP_FILE"

install -m 644 "$TEMP_FILE" \
    /etc/mamba-firewall.nft

install -m 644 \
    deployment/mamba-firewall.service \
    /etc/systemd/system/mamba-firewall.service

# 6. Configure Nginx
echo "[4/8] Configuring Nginx..."

install -m 644 deployment/nginx.conf \
    /etc/nginx/sites-available/mamba-iot

ln -sfn /etc/nginx/sites-available/mamba-iot \
    /etc/nginx/sites-enabled/mamba-iot

rm -f /etc/nginx/sites-enabled/default

nginx -t

# 7. Enable system services
echo "[5/8] Enabling services..."

systemctl daemon-reload

systemctl enable mamba-firewall
systemctl reload-or-restart mamba-firewall

systemctl enable --now docker
systemctl enable --now nginx
systemctl enable --now ssh

# 8. Build and start container
echo "[6/8] Starting Docker container..."

docker compose config --quiet
docker compose up -d --build

# 9. Reload Nginx
echo "[7/8] Reloading Nginx..."

systemctl reload nginx

# 10. Health checks
echo "[8/8] Checking application..."

echo "Testing HTTP..."

curl --fail --show-error \
    --retry 10 \
    --retry-connrefused \
    --retry-delay 2 \
    --max-time 10 \
    http://127.0.0.1/api/status

echo
echo "Testing HTTPS..."

curl --fail --show-error \
    --retry 10 \
    --retry-connrefused \
    --retry-delay 2 \
    --max-time 10 \
    --cacert /etc/nginx/ssl/ca.crt \
    "https://$SERVER_IP/api/status"

echo
echo "================================"
echo "    Installation completed!"
echo "================================"

echo "HTTP:  http://$SERVER_IP"
echo "HTTPS: https://$SERVER_IP"
echo "Root CA: /etc/nginx/ssl/ca.crt"

docker compose ps
