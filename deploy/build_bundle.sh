#!/bin/bash
# ==========================================
# X-Shop Build Deploy Bundle Script
# Run this on YOUR machine to create the deployable package for clients
# ==========================================

set -e

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

log_info() { echo -e "${BLUE}[INFO]${NC} $1"; }
log_success() { echo -e "${GREEN}[SUCCESS]${NC} $1"; }
log_warning() { echo -e "${YELLOW}[WARNING]${NC} $1"; }

BUNDLE_NAME="xshop-deploy-bundle"
BUNDLE_DIR="/tmp/$BUNDLE_NAME"
OUTPUT_FILE="$HOME/$BUNDLE_NAME.tar.gz"

echo -e "${BLUE}"
echo "╔══════════════════════════════════════════════════════════════╗"
echo "║              X-SHOP DEPLOY BUNDLE BUILDER                     ║"
echo "╚══════════════════════════════════════════════════════════════╝"
echo -e "${NC}"

# Clean previous build
log_info "Dọn dẹp bản build cũ..."
rm -rf "$BUNDLE_DIR" "$OUTPUT_FILE"
mkdir -p "$BUNDLE_DIR"

# Copy deploy folder structure
log_info "Đóng gói deploy scripts & configs..."
cp -r /home/ubuntu/work/xshop/deploy/* "$BUNDLE_DIR/"

# Copy application source code (needed for Docker build)
log_info "Đóng gói source code..."
mkdir -p "$BUNDLE_DIR/app"
cp /home/ubuntu/work/xshop/bot.py "$BUNDLE_DIR/app/"
cp /home/ubuntu/work/xshop/database.py "$BUNDLE_DIR/app/"
cp /home/ubuntu/work/xshop/download_server.py "$BUNDLE_DIR/app/"

# Copy web assets for reference (optional)
mkdir -p "$BUNDLE_DIR/web"
cp -r /home/ubuntu/work/xshop/web/* "$BUNDLE_DIR/web/" 2>/dev/null || true

# Copy seed database (pre-populated with categories)
log_info "Đóng gói database mẫu (đã seed categories)..."
mkdir -p "$BUNDLE_DIR/data"
if [ -f /home/ubuntu/work/xshop/xshop.db ]; then
    cp /home/ubuntu/work/xshop/xshop.db "$BUNDLE_DIR/data/xshop.db.seed"
    log_success "Đã copy database mẫu"
else
    log_warning "Không tìm thấy xshop.db, sẽ tạo mới khi deploy"
fi

# Create README for the bundle
cat > "$BUNDLE_DIR/README.md" << 'EOF'
# X-Shop Deploy Bundle

Gói triển khai nhanh cho X-Shop v1.0 (Telegram Bot + Download Server + Nginx SSL).

## Cách sử dụng trên VPS khách hàng:

```bash
# 1. Upload bundle lên VPS
scp xshop-deploy-bundle.tar.gz root@VPS_KHACH:/root/

# 2. SSH vào VPS khách
ssh root@VPS_KHACH

# 3. Giải nén và chạy
tar -xzf xshop-deploy-bundle.tar.gz
cd xshop-deploy-bundle
chmod +x install.sh
./install.sh
```

Script `install.sh` sẽ tự động:
- Cài Docker & Docker Compose (nếu chưa có)
- Hỏi thông tin cấu hình (Bot Token, Domain, Ngân hàng...)
- Build Docker images
- Khởi động services
- Cấp SSL Let's Encrypt tự động
- Dọn dẹp file cài đặt

## Sau khi cài xong:
- Bot Telegram: Hoạt động ngay
- Download Server: https://download.domain-khach.com
- Database: ./data/xshop.db
- SSL Certs: ./certbot/conf/live/domain/

## Quản lý:
```bash
docker compose logs -f bot      # Xem log bot
docker compose restart          # Restart all
docker compose down             # Stop all
```

## Yêu cầu VPS:
- Ubuntu 20.04/22.04/24.04
- 1GB RAM+, 10GB disk
- Port 80, 443, 8889 mở
- Domain đã trỏ A record về IP VPS
EOF

# Create the tarball
log_info "Tạo file nén deploy bundle..."
cd /tmp
tar -czf "$OUTPUT_FILE" "$BUNDLE_NAME"

# Cleanup temp
rm -rf "$BUNDLE_DIR"

# Show result
BUNDLE_SIZE=$(du -h "$OUTPUT_FILE" | cut -f1)
log_success "=========================================="
log_success "✅ DEPLOY BUNDLE ĐÃ TẠO THÀNH CÔNG!"
log_success "=========================================="
echo ""
echo -e "${GREEN}📦 File: $OUTPUT_FILE${NC}"
echo -e "${GREEN}📏 Kích thước: $BUNDLE_SIZE${NC}"
echo ""
echo -e "${BLUE}Để triển khai cho khách hàng:${NC}"
echo "  scp $OUTPUT_FILE root@VPS_KHACH:/root/"
echo "  ssh root@VPS_KHACH 'tar -xzf $BUNDLE_NAME.tar.gz && cd $BUNDLE_NAME && ./install.sh'"
echo ""