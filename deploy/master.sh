#!/bin/bash
# ==========================================
# MASTER GHOST USB SCRIPT (Xuan Nguyen's Resale Toolkit)
# ==========================================

set -e

GREEN='\033[0;32m'
BLUE='\033[0;34m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m'

MASTER_PASS="xuan3690" # Mật khẩu của A
GITHUB_RAW="https://raw.githubusercontent.com/Xuanntx90/xshop-deploy-public/master"

clear
echo -e "${BLUE}╔══════════════════════════════════════════════════════════════╗${NC}"
echo -e "${BLUE}║           XUAN NGUYEN - MASTER RESALE GHOST TOOLKIT          ║${NC}"
echo -e "${BLUE}╚══════════════════════════════════════════════════════════════╝${NC}"
echo ""

# Xác thực quyền của A
read -s -p "🔑 Nhập Master Password: " INPUT_PASS
echo ""
if [ "$INPUT_PASS" != "$MASTER_PASS" ]; then
    echo -e "${RED}❌ Sai mật khẩu! Từ chối truy cập.${NC}"
    exit 1
fi
echo -e "${GREEN}✅ Xác thực thành công! Chào Boss Xuan Nguyen.${NC}"
echo ""

# Menu chọn sản phẩm
echo "===================================="
echo "      CHỌN SẢN PHẨM / TOOL SETUP        "
echo "===================================="
echo "1. X-Shop (Telegram Shop + Download Server)"
echo "2. Tool khác (Đang cập nhật...)"
echo "3. Thoát"
echo "===================================="
read -p "Chọn [1-3]: " product_choice

case $product_choice in
    1)
        echo ""
        echo "=== CHỌN PHIÊN BẢN X-SHOP ==="
        echo "1. xshop-v1.0 (Stable Release)"
        echo "2. xshop-v1.1 (Beta / Latest)"
        echo "============================="
        read -p "Chọn phiên bản [1-2]: " ver_choice
        
        case $ver_choice in
            1) VERSION="v1.0" ;;
            2) VERSION="v1.1" ;;
            *) echo "Lựa chọn không hợp lệ!"; exit 1 ;;
        es:
        
        echo -e "${BLUE}📦 Đang tải bộ cài X-Shop $VERSION...${NC}"
        
        # Tải bundle từ GitHub private/public repo của A
        BUNDLE_URL="https://github.com/Xuanntx90/xshop-deploy-public/archive/refs/heads/master.tar.gz"
        
        mkdir -p /tmp/xshop_install
        cd /tmp/xshop_install
        
        echo "1/3. Đang tải source code..."
        curl -L -s -o bundle.tar.gz "$BUNDLE_URL"
        
        echo "2/3. Giải nén..."
        tar -xzf bundle.tar.gz --strip-components=1
        
        echo "3/3. Sẵn sàng chạy cài đặt bước-theo-bước..."
        echo ""
        read -p "👉 Nhấn Enter để bắt đầu cài đặt X-Shop $VERSION cho khách..."
        
        if [ -f "./install.sh" ]; then
            chmod +x ./install.sh
            ./install.sh
        else
            echo -e "${RED}❌ Không tìm thấy script install.sh!${NC}"
            exit 1
        fi
        ;;
    2)
        echo "Đang phát triển..."
        ;;
    3)
        echo "Thoát."
        exit 0
        ;;
    *)
        echo "Lựa chọn không hợp lệ!"
        ;;
esac
