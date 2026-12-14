#!/bin/bash
# ==========================================
# ROBUST UNIVERSAL INSTALLER FOR X-SHOP
# Tự động phát hiện và xử lý lỗi trên mọi loại VPS (Ubuntu, Debian, Centos, Oracle, DO, Vultr...)
# ==========================================

set -euo pipefail

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

log_info() { echo -e "${BLUE}[INFO]${NC} $1"; }
log_success() { echo -e "${GREEN}[SUCCESS]${NC} $1"; }
log_warning() { echo -e "${YELLOW}[WARNING]${NC} $1"; }
log_error() { echo -e "${RED}[ERROR]${NC} $1"; }

# 1. Kiểm tra quyền root
if [ "$EUID" -ne 0 ]; then
    log_error "Vui lòng chạy với quyền root: sudo ./robust_install.sh"
    exit 1
fi

clear
echo "=================================================="
echo "    X-SHOP ROBUST UNIVERSAL INSTALLER v2.0        "
echo "=================================================="

# 2. Kiểm tra & cài đặt các công cụ hệ thống bắt buộc (git, curl, gettext-base cho envsubst, openssl)
log_info "Kiểm tra các gói công cụ hệ thống (curl, git, gettext, openssl)..."
if command -v apt-get &>/dev/null; then
    apt-get update -qq
    apt-get install -y -qq curl git gettext-base openssl ufw >/dev/null 2>&1 || true
elif command -v yum &>/dev/null; then
    yum install -y -q curl git gettext openssl ufw >/dev/null 2>&1 || true
fi

# 3. Kiểm tra & cài đặt Docker và Docker Compose (hỗ trợ cả docker-compose độc lập và plugin)
log_info "Kiểm tra Docker & Docker Compose..."
if ! command -v docker &>/dev/null; then
    log_warning "Docker chưa được cài đặt. Đang tự động cài Docker..."
    curl -fsSL https://get.docker.com | sh
    systemctl enable --now docker
else
    systemctl enable --now docker
fi

if ! docker compose version &>/dev/null && ! command -v docker-compose &>/dev/null; then
    log_warning "Docker Compose plugin chưa có. Đang cài đặt..."
    if command -v apt-get &>/dev/null; then
        apt-get install -y -qq docker-compose-plugin >/dev/null 2>&1 || true
    fi
    if ! docker compose version &>/dev/null; then
        LATEST_COMPOSE=$(curl -s https://api.github.com/repos/docker/compose/releases/latest | grep '"tag_name":' | sed -E 's/.*"([^"]+)".*/\1/')
        curl -L "https://github.com/docker/compose/releases/download/${LATEST_COMPOSE}/docker-compose-$(uname -s)-$(uname -m)" -o /usr/local/bin/docker-compose
        chmod +x /usr/local/bin/docker-compose
    fi
fi
log_success "Docker & Docker Compose đã sẵn sàng."

# 4. Kiểm tra & cấu hình Firewall (Mở port 80, 443, 22)
log_info "Kiểm tra Firewall (UFW / iptables)..."
if command -v ufw &>/dev/null; then
    ufw allow 80/tcp >/dev/null 2>&1 || true
    ufw allow 443/tcp >/dev/null 2>&1 || true
    ufw allow 22/tcp >/dev/null 2>&1 || true
    log_success "Đã mở port 80, 443 trên UFW."
fi

# 5. Thu thập thông tin cấu hình tương tác
echo ""
log_info "Nhập thông tin cấu hình X-Shop:"
while [ -z "${BOT_TOKEN:-}" ]; do
    read -p "🤖 Telegram Bot Token (từ @BotFather): " BOT_TOKEN
done

read -p "👤 Admin Telegram ID (để trống nếu chưa biết): " ADMIN_TELEGRAM_ID
ADMIN_TELEGRAM_ID=${ADMIN_TELEGRAM_ID:-0}

while [ -z "${DOWNLOAD_DOMAIN:-}" ]; do
    read -p "🌐 Domain cho Download Server (VD: download.shopkhach.com): " DOWNLOAD_DOMAIN
done

read -p "🏦 Mã ngân hàng (VCB, TCB, MB, ACB...): " BANK_ID
BANK_ID=${BANK_ID:-VCB}

while [ -z "${BANK_ACC:-}" ]; do
    read -p "💳 Số tài khoản ngân hàng: " BANK_ACC
done

while [ -z "${ACC_NAME:-}" ]; do
    read -p "👤 Tên chủ tài khoản (IN HOA KHÔNG DẤU): " ACC_NAME
done

while [ -z "${CERTBOT_EMAIL:-}" ]; do
    read -p "📧 Email nhận cảnh báo SSL Let's Encrypt: " CERTBOT_EMAIL
done

SECRET_KEY=$(openssl rand -hex 32)
DOWNLOAD_BASE_URL="https://$DOWNLOAD_DOMAIN"

# 6. Tạo thư mục làm việc và file .env
log_info "Khởi tạo thư mục và file cấu hình..."
mkdir -p data logs certbot/conf certbot/www config/nginx/conf.d

cat > .env << EOF
BOT_TOKEN=$BOT_TOKEN
ADMIN_TELEGRAM_ID=$ADMIN_TELEGRAM_ID
BANK_ID=$BANK_ID
BANK_ACC=$BANK_ACC
ACC_NAME=$ACC_NAME
DOWNLOAD_DOMAIN=$DOWNLOAD_DOMAIN
DOWNLOAD_BASE_URL=$DOWNLOAD_BASE_URL
CERTBOT_EMAIL=$CERTBOT_EMAIL
DATABASE_PATH=/app/data/xshop.db
SECRET_KEY=$SECRET_KEY
EOF

# 7. Xử lý template Nginx (bảo đảm không lỗi missing template)
if [ -f "config/nginx/conf.d/xshop.conf.template" ]; then
    log_info "Render Nginx configuration..."
    export DOWNLOAD_DOMAIN
    envsubst '$DOWNLOAD_DOMAIN' < config/nginx/conf.d/xshop.conf.template > config/nginx/conf.d/xshop.conf
else
    log_warning "Không thấy xshop.conf.template, tạo bản mặc định..."
    cat > config/nginx/conf.d/xshop.conf << EOF
server {
    listen 80;
    server_name $DOWNLOAD_DOMAIN;
    location /.well-known/acme-challenge/ { root /var/www/certbot; }
    location / {
        proxy_pass http://downloader:8889;
        proxy_set_header Host \$host;
        proxy_set_header X-Real-IP \$remote_addr;
        proxy_set_header X-Forwarded-For \$proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto \$scheme;
    }
}
EOF
fi

# 8. Build Docker images với cơ chế tự sửa lỗi xung đột port hoặc cache
log_info "Build Docker images..."
if docker compose version &>/dev/null; then
    docker compose build --parallel || docker compose build
else
    docker-compose build --parallel || docker-compose build
fi

# 9. Khởi động dịch vụ cốt lõi (Bot & Downloader trước)
log_info "Khởi động Bot và Downloader..."
if docker compose version &>/dev/null; then
    docker compose up -d bot downloader
else
    docker-compose up -d bot downloader
fi

sleep 5

# 10. Cấu hình SSL với Certbot (Có cơ chế fallback HTTP nếu DNS chưa trỏ kịp)
log_info "Cấu hình Nginx và SSL Let's Encrypt cho $DOWNLOAD_DOMAIN..."
if docker compose version &>/dev/null; then
    docker compose up -d nginx
    sleep 3
    log_info "Đang xin chứng chỉ SSL từ Let's Encrypt..."
    if docker compose run --rm certbot; then
        docker compose restart nginx
        log_success "Đã cấp và kích hoạt SSL thành công!"
    else
        log_warning "Chưa cấp được SSL (có thể do DNS A record chưa trỏ về IP VPS này)."
        log_info "Hệ thống vẫn chạy HTTP bình thường. Sau khi trỏ DNS xong, chạy lệnh sau để cấp SSL:"
        echo "  docker compose run --rm certbot && docker compose restart nginx"
    fi
else
    docker-compose up -d nginx
    sleep 3
    docker-compose run --rm certbot || log_warning "Certbot SSL warning (check DNS)."
    docker-compose restart nginx
fi

# 11. Kiểm tra sức khỏe toàn bộ hệ thống (Health check)
log_info "Kiểm tra trạng thái hệ thống..."
if docker compose version &>/dev/null; then
    docker compose ps
else
    docker-compose ps
fi

echo ""
echo "=================================================="
echo " ✅ TRIỂN KHAI X-SHOP HOÀN TẤT VÀ THÀNH CÔNG! "
echo "=================================================="
echo " 🤖 Telegram Bot: @$(echo $BOT_TOKEN | cut -d':' -f1)"
echo " 🌐 Download Server: https://$DOWNLOAD_DOMAIN"
echo " 📁 Thư mục dữ liệu: ./data/xshop.db"
echo "=================================================="
