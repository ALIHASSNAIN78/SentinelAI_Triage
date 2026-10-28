#!/usr/bin/env bash
# Install Docker Engine + Compose plugin on Debian/Kali (requires sudo password)
set -euo pipefail
sudo apt-get update
sudo DEBIAN_FRONTEND=noninteractive apt-get install -y docker.io docker-compose-v2
sudo systemctl enable --now docker
sudo usermod -aG docker "$USER"
echo "Docker installed. Log out/in (or run: newgrp docker), then:"
echo "  cd $(dirname "$0")/.. && docker compose up --build"
