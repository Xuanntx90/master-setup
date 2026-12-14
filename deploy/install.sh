#!/bin/bash
# ==========================================
# X-SHOP 4-STEP SEQUENTIAL MASTER INSTALLER v3.0
# ==========================================
set -euo pipefail
RED='[0;31m'
GREEN='[0;32m'
YELLOW='[1;33m'
BLUE='[0;34m'
NC='[0m'

log_info() { echo -e "${BLUE}[INFO]${NC} $1"; }
log_success() { echo -e "${GREEN}[SUCCESS]${NC} $1"; }
log_warning() { echo -e "${YELLOW}[WARNING]${NC} $1"; }
log_error() { echo -e "${RED}[ERROR]${NC} $1"; }
pause() { echo ""; read -p "👉 Nhan [Enter] de tiep tuc buoc tiep theo..." && echo ""; }

if [ "$EUID" -ne 0 ]; then log_error "Chay voi quyen root: sudo ./install.sh"; exit 1; fi

clear
echo "=================================================="
echo "    X-SHOP 4-STEP SEQUENTIAL MASTER INSTALLER     "
echo "=================================================="
echo "Quy trinh chuan hoa 4 buoc cai dat X-Shop cho khach:"
echo " 1. Kiem tra & cai dat moi truong he thong (Docker, Git...)"
echo " 2. Cau hinh tai nguyen (Bot Token, Domain, Thanh toan)"
echo " 3. Setup & Khoi chay he thong Backend / Bot (Docker)"
echo " 4. Huong dan cac buoc thu cong hoan thien cuoi cung"
echo "=================================================="
pause

# BƯỚC 1
log_info "=== [BUOC 1/4] Kiem tra & cai dat moi truong he thong ==="
command -v apt-get &>/dev/null && { apt-get update -qq && apt-get install -y -qq curl git gettext-base openssl ufw python3-pip >/dev/null 2>&1 || true; }
command -v yum &>/dev/null && { yum install -y -q curl git gettext openssl ufw python3 >/dev/null 2>&1 || true; }
if ! command -v docker &>/dev/null; then
    curl -fsSL https://get.docker.com | sh
    systemctl enable --now docker
fi
if ! docker compose version &>/dev/null; then
    apt-get install -y -qq docker-compose-plugin >/dev/null 2>&1 || true
fi
log_success "Hoan tat Buoc 1: Moi truong he thong san sang!"
pause

# BƯỚC 2
log_info "=== [BUOC 2/4] Cau hinh tai nguyen & thong tin shop ==="
while [ -z "${BOT_TOKEN:-}" ]; do read -p "🤖 Nhập Telegram Bot Token (@BotFather): " BOT_TOKEN; done
while [ -z "${DOWNLOAD_DOMAIN:-}" ]; do read -p "🌐 Nhập Domain/IP Download (VD: dl.shop.com hoặc IP): " DOWNLOAD_DOMAIN; done
read -p "🏦 Nhập Mã Ngân Hàng (VCB/TCB): " BANK_ID; BANK_ID=${BANK_ID:-VCB}
read -p "💳 Nhập Số Tài Khoản: " BANK_ACC
read -p "👤 Nhập Tên Chủ TK (không dấu): " ACC_NAME
read -p "📧 Nhập Email SSL: " CERTBOT_EMAIL; CERTBOT_EMAIL=${CERTBOT_EMAIL:-admin@gmail.com}
SECRET_KEY=$(openssl rand -hex 32)

mkdir -p data logs certbot/conf certbot/www config/nginx/conf.d
cat > .env << EOT
BOT_TOKEN=$BOT_TOKEN
BANK_ID=$BANK_ID
BANK_ACC=$BANK_ACC
ACC_NAME=$ACC_NAME
DOWNLOAD_DOMAIN=$DOWNLOAD_DOMAIN
DOWNLOAD_BASE_URL=https://$DOWNLOAD_DOMAIN
CERTBOT_EMAIL=$CERTBOT_EMAIL
DATABASE_PATH=/app/data/xshop.db
SECRET_KEY=$SECRET_KEY
EOT
log_success "Hoàn tất Bước 2: Đã lưu .env!"
pause

# BƯỚC 3
log_info "=== [BUOC 3/4] Setup & Khoi chay Docker Backend ==="
cat > config/nginx/conf.d/xshop.conf << EOT
server {
    listen 80;
    server_name $DOWNLOAD_DOMAIN;
    location /.well-known/acme-challenge/ { root /var/www/certbot; }
    location / { return 200 'Initializing...'; }
}
EOT
docker compose up -d bot downloader nginx

if [[ "$DOWNLOAD_DOMAIN" =~ ^[0-9]+\.[0-9]+\.[0-9]+\.[0-9]+$ ]]; then
    log_warning "Dùng IP trực tiếp, bỏ qua SSL Let's Encrypt."
else
    if docker compose run --rm certbot; then
        log_success "Cấp SSL thành công!"
        cat > config/nginx/conf.d/xshop.conf << EOT
server {
    listen 80;
    server_name $DOWNLOAD_DOMAIN;
    location /.well-known/acme-challenge/ { root /var/www/certbot; }
    location / { return 301 https://\$host\$request_uri; }
}
server {
    listen 443 ssl http2;
    server_name $DOWNLOAD_DOMAIN;
    ssl_certificate /etc/letsencrypt/live/$DOWNLOAD_DOMAIN/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/$DOWNLOAD_DOMAIN/privkey.pem;
    location / {
        proxy_pass http://downloader_backend;
        proxy_set_header Host \$host;
        proxy_set_header X-Real-IP \$remote_addr;
        proxy_set_header X-Forwarded-For \$proxy_add_x_forwarded_for;
    }
}
EOT
        docker compose restart nginx
    else
        log_warning "Chưa cấp được SSL (kiểm tra DNS). Chạy lại: docker compose run --rm certbot"
    fi
fi
log_success "Hoàn tất Bước 3: Bot và Downloader đang chạy!"
pause

# BƯỚC 4
log_info "=== [BUOC 4/4] Huong dan cac buoc thu cong cuoi cung ==="
echo "=================================================="
echo " ✅ TRIỂN KHAI HOÀN TẤT!"
echo "=================================================="
echo " 🤖 Bot: @$(echo $BOT_TOKEN | cut -d':' -f1)"
echo " 🌐 Download: https://$DOWNLOAD_DOMAIN"
echo "=================================================="
echo "CÁC BƯỚC THỦ CÔNG CẦN LÀM NỐT:"
echo " [ ] 1. Trỏ Domain về IP VPS này."
echo " [ ] 2. Fork repo web lên GitHub của khách, deploy lên Cloudflare Pages."
echo " [ ] 3. Mở Bot Telegram bấm /start để kiểm tra."
log_success "Xong! Chúc A bàn giao mượt mà!"
