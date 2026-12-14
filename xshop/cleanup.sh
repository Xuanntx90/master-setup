#!/bin/bash
# ==========================================
# X-Shop Post-Install Cleanup Script
# Removes installation artifacts, keeps only runtime data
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

echo -e "${BLUE}"
echo "╔══════════════════════════════════════════════════════════════╗"
echo "║                  X-SHOP CLEANUP UTILITY                       ║"
echo "╚══════════════════════════════════════════════════════════════╝"
echo -e "${NC}"

# Clean Docker build cache
log_info "Dọn dẹp Docker build cache..."
docker builder prune -af >/dev/null 2>&1 || true
log_success "Docker build cache đã xóa"

# Clean apt cache (if any)
log_info "Dọn dẹp apt cache..."
apt-get clean >/dev/null 2>&1 || true
rm -rf /var/lib/apt/lists/* >/dev/null 2>&1 || true
log_success "Apt cache đã xóa"

# Clean temporary files
log_info "Dọn dẹp file tạm..."
rm -rf /tmp/* /var/tmp/* >/dev/null 2>&1 || true
log_success "File tạm đã xóa"

# Clean shell history
log_info "Xóa lịch sử lệnh shell..."
history -c >/dev/null 2>&1 || true
rm -f ~/.bash_history >/dev/null 2>&1 || true
log_success "Lịch sử lệnh đã xóa"

# Keep only essential runtime files
log_info "Giữ lại các file runtime quan trọng:"
echo "  ✅ .env (cấu hình)"
echo "  ✅ data/xshop.db (database)"
echo "  ✅ certbot/conf/ (SSL certificates)"
echo "  ✅ logs/ (runtime logs)"
echo "  ✅ docker-compose.yml (orchestration)"
echo "  ✅ config/ (nginx templates)"
echo ""
echo "  ❌ Sẽ xóa: Dockerfile*, requirements.txt, install.sh, entrypoint.sh, *.template"
echo ""

read -p "Bạn có muốn xóa các file cài đặt (Dockerfile, install.sh, templates...)? (y/N): " CONFIRM
if [[ "$CONFIRM" =~ ^[Yy]$ ]]; then
    log_info "Xóa file cài đặt..."
    
    # Remove build-time files
    rm -f Dockerfile.bot Dockerfile.downloader requirements.txt entrypoint.sh
    rm -f install.sh cleanup.sh build_bundle.sh
    rm -f config/.env.template config/nginx/conf.d/xshop.conf.template
    rm -f config/nginx/conf.d/xshop.conf  # rendered version
    
    log_success "Đã xóa các file cài đặt. Chỉ giữ lại file runtime."
else
    log_info "Giữ nguyên file cài đặt (có thể dùng để update sau)."
fi

echo ""
log_success "🧹 DỌN DẸP HOÀN TẤT - HỆ THỐNG SẠCH SẼ!"
echo ""
echo -e "${YELLOW}Lưu ý: Thư mục hiện tại giờ chỉ chứa:${NC}"
echo "  .env                    # Config bí mật"
echo "  docker-compose.yml      # Orchestration"
echo "  data/xshop.db           # Database"
echo "  certbot/conf/           # SSL Certs"
echo "  logs/                   # Logs"
echo "  config/nginx/nginx.conf # Nginx main config"
echo ""
echo -e "${GREEN}Để quản lý services: docker compose [up|down|restart|logs]${NC}"