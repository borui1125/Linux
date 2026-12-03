
#!/bin/bash

set -euo pipefail

cd "$(dirname "$0")"

echo "================================"
echo "      Mamba-IoT Updater"
echo "================================"

# Check local changes
if [[ -n "$(git status --porcelain)" ]]; then
    echo "Error: Uncommitted local changes."
    exit 1
fi

BRANCH=$(git branch --show-current)

if [[ -z "$BRANCH" ]]; then
    echo "Error: Not on a Git branch."
    exit 1
fi

OLD_VERSION=$(git rev-parse HEAD)

echo "Current branch: $BRANCH"

# Pull latest code
echo "[1/5] Pulling latest code..."
git pull --ff-only

NEW_VERSION=$(git rev-parse HEAD)

# Validate configuration
echo "[2/5] Validating Docker Compose..."
sudo docker compose config --quiet

# Rebuild container
echo "[3/5] Updating container..."
sudo docker compose up -d --build

# Health check
echo "[4/5] Checking application..."
curl --fail --show-error \
    --retry 10 \
    --retry-connrefused \
    --retry-delay 2 \
    --max-time 5 \
    http://127.0.0.1/api/status

# Container status
echo
echo "[5/5] Checking container status..."
sudo docker compose ps

# Check deployment changes
if [[ -n "$(git diff --name-only \
    "$OLD_VERSION" "$NEW_VERSION" \
    -- deployment/ install.sh)" ]]; then
    echo "Warning: Deployment files changed."
    echo "Review configuration manually."
fi

echo
echo "================================"
echo "       Update completed!"
echo "================================"
echo "Version: $(git rev-parse --short HEAD)"
echo "Updated at: $(date)"
