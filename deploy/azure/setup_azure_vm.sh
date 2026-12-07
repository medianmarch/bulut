#!/usr/bin/env bash
set -euo pipefail

echo "================================================================"
echo "  TBL345 Azure Ubuntu VM - Docker & Telemetri Portali Kurulumu"
echo "================================================================"

REPLICAS="${1:-2}"

# 1. Docker Engine ve Docker Compose plugin kurulumu (yoksa)
if ! command -v docker >/dev/null 2>&1; then
  echo "[1/4] Docker Engine kuruluyor..."
  sudo apt-get update -y
  sudo apt-get install -y ca-certificates curl gnupg lsb-release
  sudo install -m 0755 -d /etc/apt/keyrings
  curl -fsSL https://download.docker.com/linux/ubuntu/gpg | sudo gpg --dearmor -o /etc/apt/keyrings/docker.gpg
  sudo chmod a+r /etc/apt/keyrings/docker.gpg
  echo \
    "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.gpg] https://download.docker.com/linux/ubuntu \
    $(. /etc/os-release && echo "$VERSION_CODENAME") stable" | \
    sudo tee /etc/apt/sources.list.d/docker.list >/dev/null
  sudo apt-get update -y
  sudo apt-get install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
  sudo systemctl enable --now docker
  sudo usermod -aG docker "$USER" || true
else
  echo "[1/4] Docker zaten kurulu: $(docker --version)"
fi

# 2. UFW Guvenlik Duvari (Port 22 ve Port 80)
if command -v ufw >/dev/null 2>&1; then
  echo "[2/4] UFW kurallari ayarlaniyor..."
  sudo ufw allow 22/tcp || true
  sudo ufw allow 80/tcp || true
fi

# 3. .env dosyasi olusturma
if [ ! -f ".env" ] && [ -f ".env.example" ]; then
  echo "[3/4] .env dosyasi .env.example uzerinden olusturuluyor..."
  cp .env.example .env
fi

# 4. Konteynerleri derle ve yatay olcekli baslat
echo "[4/4] Uygulama yigini ${REPLICAS} API replikasi ile baslatiliyor..."
sudo docker compose up -d --build --scale api="${REPLICAS}"

echo ""
echo "Kurulum tamamlandi! Saglik kontrolu yapiliyor..."
sleep 5
curl -s http://localhost/api/health || true
echo ""
echo "Aktif konteynerler:"
sudo docker compose ps
echo ""
echo "Yatay olcekleme ornekleri:"
echo "  sudo docker compose up -d --scale api=1"
echo "  sudo docker compose up -d --scale api=4"
