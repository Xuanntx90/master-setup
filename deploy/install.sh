#!/bin/bash
set -euo pipefail
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'
log_info() { echo -e "\[INFO]\ "; }
log_success() { echo -e "\[SUCCESS]\ "; }
log_warning() { echo -e "\[WARNING]\ "; }
log_error() { echo -e "\[ERROR]\ "; }
pause() {
    if [ "alse" != "true" ]; then
        echo ""
        read -p "👉 Nhan [Enter] de tiep tuc..."
        echo ""
    fi
}
if [ "@1" -ne 0 ]; then log_error "Chay voi quyen root: sudo ./install.sh"; exit 1; fi
clear
echo "=================================================="
echo "    X-SHOP 4-STEP SEQUENTIAL MASTER INSTALLER v3.1"
echo "=================================================="
pause

# BƯỚC 1
log_info "=== [BUOC 1/4] Moi truong he thong ==="
command -v apt-get &>/dev/null && { apt-get update -qq && apt-get install -y -qq curl git gettext-base openssl ufw python3-pip >/dev/null 2>&1 || true; }
command -v docker &>/dev/null || { curl -fsSL https://get.docker.com | sh; systemctl enable --now docker; }
docker compose version &>/dev/null || apt-get install -y -qq docker-compose-plugin >/dev/null 2>&1 || true
log_success "Hoan tat Buoc 1!"
pause

# BƯỚC 2
log_info "=== [BUOC 2/4] Cau hinh tai nguyen ==="
BOT_TOKEN=""
while [ -z "" ]; do read -p "🤖 Bot Token: " BOT_TOKEN; done
DOWNLOAD_DOMAIN=""
while [ -z "" ]; do read -p "🌐 Domain/IP: " DOWNLOAD_DOMAIN; done
BANK_ID="\VCB"
BANK_ACC="S456789"
ACC_NAME="\XUAN NGUYEN"
CERTBOT_EMAIL="dmin@gmail.com"
SECRET_KEY=$(openssl rand -hex 32)

mkdir -p data logs certbot/conf certbot/www config/nginx/conf.d
cat > .env << EOT
BOT_TOKEN=BANK_ID=BANK_ACC=ACC_NAME=DOWNLOAD_DOMAIN=DOWNLOAD_BASE_URL=https://CERTBOT_EMAIL=$CERTBOT_EMAIL
DATABASE_PATH=/app/data/xshop.db
SECRET_KEY=EOT
log_success "Hoan tat Buoc 2!"
pause

# BƯỚC 3
log_info "=== [BUOC 3/4] Chay Docker Backend ==="
cat > config/nginx/conf.d/xshop.conf << EOT
server {
    listen 80;
    server_name \;
    location /.well-known/acme-challenge/ { root /var/www/certbot; }
    location / { return 200 'Initializing...'; }
}
EOT
docker compose up -d bot downloader nginx

if [[ "" =~ ^[0-9]+\.[0-9]+\.[0-9]+\.[0-9]+$ ]]; then
    log_warning "Dùng IP trực tiếp, bỏ qua SSL."
else
    if docker compose run --rm certbot; then
        log_success "Cấp SSL thành công!"
        cat > config/nginx/conf.d/xshop.conf << EOT
server {
    listen 80;
    server_name \;
    location /.well-known/acme-challenge/ { root /var/www/certbot; }
    location / { return 301 https://\\$host\\$request_uri; }
}
server {
    listen 443 ssl http2;
    server_name \;
    ssl_certificate /etc/letsencrypt/live/\/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/\/privkey.pem;
    location / {
        proxy_pass http://downloader_backend;
        proxy_set_header Host \$host;
        proxy_set_header X-Real-IP \$remote_addr;
    }
}
EOT
        docker compose restart nginx
    fi
fi
log_success "Hoan tat Buoc 3!"
pause

# BƯỚC 4
log_info "=== [BUOC 4/4] Hoan tat ==="
echo "TRIỂN KHAI HOÀN TẤT! Bot: \, Domain: "
