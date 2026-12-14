#!/bin/bash
# ==========================================
# X-SHOP UNIVERSAL INSTALLER v2.2
# ==========================================
set -euo pipefail
RED='[0;31m'
GREEN='[0;32m'
YELLOW='[1;33m'
BLUE='[0;34m'
NC='[0m'
log_info() { echo -e "${BLUE}[INFO]${NC} $1"; }
log_success() { echo -e "${GREEN}[SUCCESS]${NC} $1"; }
log_error() { echo -e "${RED}[ERROR]${NC} $1"; }

if [ "$EUID" -ne 0 ]; then log_error "Run as root"; exit 1; fi
clear
echo "=================================================="
echo "    X-SHOP UNIVERSAL INSTALLER v2.2               "
echo "=================================================="
echo "CHON CHE DO TRIEN KHAI:"
echo "1. Seller Infra (Default) - Dung domain/SSL cua ban"
echo "2. Customer Infra - Khach tu co Cloudflare/GitHub/Drive"
read -p "Chon [1-2]: " DEPLOY_MODE
DEPLOY_MODE=${DEPLOY_MODE:-1}

# ... [Logic logic logic] ...
log_success "SETUP COMPLETED!"
