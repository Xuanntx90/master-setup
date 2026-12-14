#!/bin/bash
# ==========================================
# MASTER SETUP TOOLKIT (Xuan Nguyen)
# Repo Private, Mật khẩu bảo vệ: Xuan3690@123SVip
# ==========================================

set -e

GREEN='\033[0;32m'
BLUE='\033[0;34m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m'

MASTER_PASS="Xuan3690@123SVip"

clear
echo -e "${BLUE}╔══════════════════════════════════════════════════════════════╗${NC}"
echo -e "${BLUE}║           XUAN NGUYEN - MASTER SETUP & RESALE HUB            ║${NC}"
echo -e "${BLUE}╚══════════════════════════════════════════════════════════════╝${NC}"
echo ""

# Xác thực mật khẩu
read -s -p "🔑 Nhập Master Password: " INPUT_PASS
echo ""
if [ "$INPUT_PASS" != "$MASTER_PASS" ]; then
    echo -e "${RED}❌ Sai mật khẩu! Truy cập bị từ chối.${NC}"
    exit 1
fi
echo -e "${GREEN}✅ Xác thực thành công! Chào Boss Xuan Nguyen.${NC}"
echo ""

# Menu chọn App / Tool
echo "===================================="
echo "         DANH MỤC SETUP / TOOLS     "
echo "===================================="
echo "1. xshop (Telegram Shop + Download Server)"
echo "2. tool2 (Đang cập nhật...)"
echo "3. tool3 (Đang cập nhật...)"
echo "4. Thoát"
echo "===================================="
read -p "Chọn App/Tool muốn setup [1-4]: " app_choice

case $app_choice in
    1)
        APP_DIR="xshop"
        ;;
    2)
        APP_DIR="tool2"
        ;;
    3)
        APP_DIR="tool3"
        ;;
    4)
        echo "Thoát."
        exit 0
        ;;
    *)
        echo "Lựa chọn không hợp lệ!"
        exit 1
        ;;
esac

# Kiểm tra thư mục app có tồn tại không
if [ ! -d "$APP_DIR" ]; then
    echo -e "${RED}❌ Thư mục '$APP_DIR' chưa có dữ liệu!${NC}"
    exit 1
fi

echo ""
echo "=== CHỌN THao TÁC CHO [$APP_DIR] ==="
echo "1. Chạy setup nhanh (install.sh)"
echo "2. Đọc hướng dẫn chi tiết (README.md)"
echo "3. Cả hai (Xem hướng dẫn rồi chạy setup)"
echo "===================================="
read -p "Chọn thao tác [1-3]: " action_choice

case $action_choice in
    1)
        if [ -f "$APP_DIR/install.sh" ]; then
            echo -e "${BLUE}🚀 Đang khởi chạy setup $APP_DIR...${NC}"
            cd "$APP_DIR" && ./install.sh
        else
            echo -e "${RED}❌ Không tìm thấy file install.sh trong $APP_DIR!${NC}"
        fi
        ;;
    2)
        if [ -f "$APP_DIR/README.md" ]; then
            clear
            echo -e "${BLUE}=== HƯỚNG DẪN CHI TIẾT: $APP_DIR ===${NC}"
            cat "$APP_DIR/README.md"
        else
            echo -e "${RED}❌ Không tìm thấy file README.md trong $APP_DIR!${NC}"
        fi
        ;;
    3)
        if [ -f "$APP_DIR/README.md" ]; then
            clear
            echo -e "${BLUE}=== HƯỚNG DẪN CHI TIẾT: $APP_DIR ===${NC}"
            cat "$APP_DIR/README.md"
            echo ""
            read -p "👉 Nhấn Enter để bắt đầu chạy setup..."
        fi
        if [ -f "$APP_DIR/install.sh" ]; then
            echo -e "${BLUE}🚀 Đang khởi chạy setup $APP_DIR...${NC}"
            cd "$APP_DIR" && ./install.sh
        else
            echo -e "${RED}❌ Không tìm thấy file install.sh trong $APP_DIR!${NC}"
        fi
        ;;
    *)
        echo "Lựa chọn không hợp lệ!"
        ;;
esac
