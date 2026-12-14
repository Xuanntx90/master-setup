import logging
import random
import os
import urllib.parse
import io
import uuid
import qrcode
import subprocess
from datetime import datetime, timedelta
from dotenv import load_dotenv
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ApplicationBuilder, ContextTypes, CommandHandler, CallbackQueryHandler, MessageHandler, filters

# Import from database module
import sys
sys.path.insert(0, '/home/ubuntu/work/xshop')
from database import get_db, get_next_order_id, generate_license_key

load_dotenv()

logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)

BOT_TOKEN = os.getenv("XSHOP_BOT_TOKEN", "YOUR_BOT_TOKEN_HERE")
BANK_ID = os.getenv("BANK_ID", "MB")
BANK_ACC = os.getenv("BANK_ACC", "0383838383")
ACC_NAME = os.getenv("ACC_NAME", "NGUYEN VAN A")
ADMIN_TELEGRAM_ID = int(os.getenv("ADMIN_TELEGRAM_ID", "0"))
DOWNLOAD_BASE_URL = os.getenv("DOWNLOAD_BASE_URL", "http://129.146.38.120")

def safe_edit_or_send(query, text, reply_markup=None, parse_mode="HTML"):
    """Safely edit message text or send new message if it's a media message (document/photo/video)"""
    try:
        if query.message.document or query.message.photo or query.message.video:
            # It's a media message, send new text message instead of editing
            return query.message.reply_text(text, reply_markup=reply_markup, parse_mode=parse_mode)
        else:
            # Text message, can edit safely
            return query.edit_message_text(text, reply_markup=reply_markup, parse_mode=parse_mode)
    except Exception as e:
        logging.error(f"safe_edit_or_send error: {e}")
        # Fallback: send new message
        return query.message.reply_text(text, reply_markup=reply_markup, parse_mode=parse_mode)

def generate_vietqr_local(bank_id: str, bank_acc: str, amount: float, order_id: str, acc_name: str) -> io.BytesIO:
    """Tạo mã QR VietQR cục bộ bằng thư viện qrcode (không phụ thuộc mạng)"""
    encoded_name = urllib.parse.quote(acc_name)
    vietqr_url = f"https://img.vietqr.io/image/{bank_id}-{bank_acc}-compact2.png?amount={int(amount)}&addInfo={order_id}&accountName={encoded_name}"
    img = qrcode.make(vietqr_url)
    bio = io.BytesIO()
    img.save(bio, format="PNG")
    bio.seek(0)
    return bio

def seed_products():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM categories")
    if cursor.fetchone()[0] == 0:
        cursor.execute("INSERT INTO categories (name, parent_id) VALUES (?, ?)", ("📱 Apps & Tools", None))
        apps_id = cursor.lastrowid
        cursor.execute("INSERT INTO categories (name, parent_id) VALUES (?, ?)", ("💻 Source Code Web", None))
        web_id = cursor.lastrowid
        cursor.execute("INSERT INTO categories (name, parent_id) VALUES (?, ?)", ("🧩 Chrome Extensions", None))
        ext_id = cursor.lastrowid
        cursor.execute("INSERT INTO categories (name, parent_id) VALUES (?, ?)", ("🛠️ Dịch vụ Setup", None))
        setup_id = cursor.lastrowid
        
        cursor.execute("INSERT INTO products (category_id, name, description, price, file_path) VALUES (?, ?, ?, ?, ?)",
                       (apps_id, "Tool Cào TikTok/FB", "Công cụ cào data tự động, xuất Excel. Có module config riêng.", 300000, "files/tool_ca.rar"))
        cursor.execute("INSERT INTO products (category_id, name, description, price, file_path) VALUES (?, ?, ?, ?, ?)",
                       (web_id, "Web Showcase Portal", "Mã nguồn chuẩn Vercel, tích hợp Dashboard khách hàng.", 500000, "files/web.rar"))
        cursor.execute("INSERT INTO products (category_id, name, description, price, file_path) VALUES (?, ?, ?, ?, ?)",
                       (ext_id, "Auto Interaction Extension", "Tự động tương tác Chrome, chống block.", 150000, "files/ext.rar"))
        cursor.execute("INSERT INTO products (category_id, name, description, price, file_path) VALUES (?, ?, ?, ?, ?)",
                       (setup_id, "Setup VPS Trọn Gói", "Cài đặt panel, bảo mật, tối ưu máy chủ riêng.", 200000, "files/setup.pdf"))
        conn.commit()
    conn.close()

seed_products()

async def error_handler(update: object, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Global error handler: log lỗi chi tiết và thông báo cho user (nếu có update)"""
    logging.exception(f"Exception while handling update: {context.error}")
    if update and isinstance(update, Update) and update.effective_message:
        try:
            await update.effective_message.reply_text(
                "⚠️ Đã xảy ra lỗi xử lý yêu cầu. Hệ thống đã ghi nhận, vui lòng thử lại sau giây lát.",
                parse_mode="HTML"
            )
        except Exception:
            pass

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    if not user: return
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("INSERT OR IGNORE INTO users (telegram_id, username, full_name) VALUES (?, ?, ?)",
                   (user.id, user.username, user.full_name))
    conn.commit()
    conn.close()

    global ADMIN_TELEGRAM_ID
    if ADMIN_TELEGRAM_ID == 0:
        ADMIN_TELEGRAM_ID = user.id

    keyboard = [
        [InlineKeyboardButton("📦 Xem Danh Mục Sản Phẩm", callback_data="cat_root")],
        [InlineKeyboardButton("👤 Đơn Hàng Của Tôi", callback_data="my_orders")],
        [InlineKeyboardButton("☎️ Liên Hệ Admin", url="https://t.me/your_username")]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    welcome_text = (
        f"👋 Xin chào <b>{user.first_name}</b>!\n\n"
        f"🛡️ <b>X-Shop 365</b> — Uy tín 100% ⚡ Tự động hóa mọi tác vụ, tối ưu hóa mọi doanh thu.\n\n"
        f"🤖 Chuyên cung cấp Tools, Code và Dịch vụ Kỹ thuật tự động hóa chuyên nghiệp."
    )
    if update.message:
        await update.message.reply_text(welcome_text, reply_markup=reply_markup, parse_mode="HTML")
    elif update.callback_query and update.callback_query.message:
        await safe_edit_or_send(update.callback_query, welcome_text, reply_markup=reply_markup, parse_mode="HTML")

async def show_categories(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    if not query or not query.message or not query.data: return
    await query.answer()
    
    cat_id = query.data.split("_")[1]
    conn = get_db()
    cursor = conn.cursor()
    
    if cat_id == "root":
        cursor.execute("SELECT * FROM categories WHERE parent_id IS NULL")
        categories = cursor.fetchall()
        text = "📦 <b>DANH MỤC CHÍNH</b>\n\nChọn nhóm sản phẩm bạn quan tâm:"
        keyboard = [[InlineKeyboardButton(c['name'], callback_data=f"cat_{c['id']}")] for c in categories]
        keyboard.append([InlineKeyboardButton("🔙 Quay Lại", callback_data="main_menu")])
    else:
        cursor.execute("SELECT * FROM categories WHERE id = ?", (cat_id,))
        current_cat = cursor.fetchone()
        
        # Get all descendant category IDs (including self)
        cursor.execute("""
            WITH RECURSIVE descendants AS (
                SELECT id FROM categories WHERE id = ?
                UNION ALL
                SELECT c.id FROM categories c JOIN descendants d ON c.parent_id = d.id
            )
            SELECT id FROM descendants
        """, (cat_id,))
        descendant_ids = [row[0] for row in cursor.fetchall()]
        placeholders = ','.join(['?'] * len(descendant_ids))
        cursor.execute(f"SELECT * FROM products WHERE category_id IN ({placeholders})", descendant_ids)
        products = cursor.fetchall()
        
        text = f"📂 Danh mục: <b>{current_cat['name']}</b>\n\nChọn sản phẩm để xem chi tiết:"
        keyboard = [[InlineKeyboardButton(f"🔹 {p['name']}", callback_data=f"view_{p['id']}")] for p in products]
        keyboard.append([InlineKeyboardButton("🔙 Quay Lại", callback_data="cat_root")])
        
    conn.close()
    await query.message.edit_text(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="HTML")

async def view_product(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    if not query or not query.message or not query.data: return
    await query.answer()
    
    prod_id = query.data.split("_")[1]
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT p.*, c.name as cat_name FROM products p JOIN categories c ON p.category_id = c.id WHERE p.id = ?", (prod_id,))
    p = cursor.fetchone()
    conn.close()
    
    if not p: return
    
    price_str = f"{p['price']:,.0f}đ".replace(',', '.')
    text = (
        f"💎 <b>{p['name']}</b>\n"
        f"📁 Danh mục: {p['cat_name']}\n"
        f"💰 Giá: <b>{price_str}</b>\n\n"
        f"📝 <b>Mô tả:</b>\n{p['description']}\n\n"
        f"⚡ <i>Bấm 'Mua Ngay' để nhận mã QR thanh toán.</i>"
    )
    keyboard = [
        [InlineKeyboardButton("💳 Mua Ngay", callback_data=f"buy_{p['id']}")],
        [InlineKeyboardButton("🔙 Quay Lại", callback_data=f"cat_{p['category_id']}")]
    ]
    await query.message.edit_text(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="HTML")

async def buy_product(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    if not query or not query.message or not query.from_user or not query.data: return
    await query.answer()
    
    prod_id = query.data.split("_")[1]
    user_id = query.from_user.id
    
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM products WHERE id = ?", (prod_id,))
    p = cursor.fetchone()
    if not p:
        conn.close()
        return

    order_id = get_next_order_id()
    amount = p['price']
    # Tạo token tải file ngẫu nhiên an toàn (32 ký tự hex)
    download_token = uuid.uuid4().hex
    cursor.execute("INSERT INTO orders (order_id, telegram_id, product_id, amount, status, download_token) VALUES (?, ?, ?, ?, 'pending', ?)",
                   (order_id, user_id, p['id'], amount, download_token))
    conn.commit()
    conn.close()

    text = (
        f"🛒 <b>THANH TOÁN ĐƠN HÀNG: {order_id}</b>\n\n"
        f"📦 Sản phẩm: <b>{p['name']}</b>\n"
        f"💰 Số tiền: <code>{int(amount):,}</code> VNĐ\n"
        f"📝 Nội dung chuyển khoản: <code>{order_id}</code>\n\n"
        f"🏦 <b>Ngân hàng:</b> {BANK_ID}\n"
        f"🔢 <b>Số TK:</b> <code>{BANK_ACC}</code>\n"
        f"👤 <b>Chủ TK:</b> {ACC_NAME}\n\n"
        f"📥 <b>File bàn giao:</b> Sẽ được tự động gửi qua chat sau khi đối soát thành công.\n"
        f"🔑 <b>Mật khẩu giải nén:</b> <code>Xshop</code>\n\n"
        f"📸 <b>HƯỚNG DẪN:</b>\n"
        f"Sau khi chuyển khoản, vui lòng <b>gửi ảnh chụp màn hình biên lai</b> vào chat này. Hệ thống sẽ xác nhận và bàn giao file ngay."
    )
    keyboard = [
        [InlineKeyboardButton("🔄 Kiểm Tra Trạng Thái", callback_data=f"check_{order_id}")],
        [InlineKeyboardButton("🔙 Quay Lại", callback_data=f"main_menu")]
    ]
    
    try:
        qr_bytes = generate_vietqr_local(BANK_ID, BANK_ACC, amount, order_id, ACC_NAME)
        await context.bot.send_photo(chat_id=user_id, photo=qr_bytes, caption=text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="HTML")
    except Exception as e:
        logging.error(f"Failed to send QR photo: {e}")
        await context.bot.send_message(chat_id=user_id, text=text + "\n\n⚠️ (Lỗi tạo QR, vui lòng chuyển khoản theo thông tin trên)", reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="HTML")

async def handle_photo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    message = update.message
    if not user or not message or not message.photo: return

    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT o.*, p.name FROM orders o JOIN products p ON o.product_id = p.id WHERE o.telegram_id = ? AND o.status = 'pending' ORDER BY o.created_at DESC LIMIT 1", (user.id,))
    order = cursor.fetchone()
    conn.close()

    if not order:
        await message.reply_text("⚠️ Bạn chưa có đơn hàng nào cần thanh toán. Vui lòng bấm /start để chọn sản phẩm trước khi gửi biên lai.")
        return

    # Check 10-minute timeout
    created_at_str = order['created_at']
    try:
        created_time = datetime.strptime(created_at_str, "%Y-%m-%d %H:%M:%S")
        if datetime.now() > created_time + timedelta(minutes=10):
            # Mark as rejected due to timeout
            conn = get_db()
            cursor = conn.cursor()
            cursor.execute("UPDATE orders SET status = 'rejected' WHERE order_id = ?", (order['order_id'],))
            conn.commit()
            conn.close()
            await message.reply_text(f"⏰ Đơn hàng <b>{order['order_id']}</b> đã hết thời hạn thanh toán (10 phút). Vui lòng bấm /start để tạo đơn hàng mới.", parse_mode="HTML")
            return
    except Exception as e:
        logging.error(f"Timeout check error: {e}")

    order_id = order['order_id']
    photo_file = message.photo[-1].file_id

    # Anti-burst / Anti-album check: if another photo was received within the last 5 seconds, ignore extra photos in the album
    last_photo_at = order['last_photo_at']
    if last_photo_at:
        try:
            last_time = datetime.strptime(last_photo_at, "%Y-%m-%d %H:%M:%S.%f")
        except ValueError:
            try:
                last_time = datetime.strptime(last_photo_at, "%Y-%m-%d %H:%M:%S")
            except ValueError:
                last_time = datetime.min

        if datetime.now() - last_time < timedelta(seconds=5):
            # This is part of a multi-photo album send, ignore secondary photos silently or warn once
            logging.info(f"Ignored burst/album photo for order {order_id} from user {user.id}")
            return

    # Update last_photo_at immediately
    now_str = str(datetime.now())
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("UPDATE orders SET last_photo_at = ? WHERE order_id = ?", (now_str, order_id))
    conn.commit()
    conn.close()

    # Check if receipt already confirmed
    if order['receipt_file_id']:
        await message.reply_text(f"✅ Đơn hàng <b>{order_id}</b> đã được xác nhận biên lai. Hệ thống đang xử lý.", parse_mode="HTML")
        return

    # Check if a temporary receipt is already waiting for confirmation
    if order['temp_receipt_file_id']:
        await message.reply_text(
            f"⚠️ Bạn đang có một biên lai chờ xác nhận cho đơn hàng <b>{order_id}</b>.\n\n"
            f"Vui lòng bấm nút <b>'Xác Nhận Gửi Biên Lai'</b> hoặc <b>'Gửi Lại / Đổi Ảnh Khác'</b> ở tin nhắn trước đó.",
            parse_mode="HTML"
        )
        return

    # Save as temporary receipt and ask for confirmation
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("UPDATE orders SET temp_receipt_file_id = ? WHERE order_id = ?", (photo_file, order_id))
    conn.commit()
    conn.close()

    # Send confirmation request with buttons
    confirm_text = (
        f"📸 <b>Hệ thống đã nhận ảnh biên lai cho đơn hàng <code>{order_id}</code></b>\n\n"
        f"📦 Sản phẩm: {order['name']}\n"
        f"💰 Số tiền: <code>{order['amount']:,.0f}</code> VNĐ\n\n"
        f"❓ <b>Bạn có chắc chắn muốn xác nhận gửi biên lai này để hệ thống xử lý?</b>"
    )
    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton("✅ Xác Nhận Gửi Biên Lai", callback_data=f"confirm_receipt_{order_id}")],
        [InlineKeyboardButton("🔄 Gửi Lại / Đổi Ảnh Khác", callback_data=f"change_receipt_{order_id}")]
    ])

    try:
        # Send the photo back to user with confirmation buttons
        await context.bot.send_photo(
            chat_id=user.id,
            photo=photo_file,
            caption=confirm_text,
            reply_markup=keyboard,
            parse_mode="HTML"
        )
    except Exception as e:
        logging.error(f"Failed to send confirmation photo: {e}")
        await message.reply_text(confirm_text, reply_markup=keyboard, parse_mode="HTML")


async def confirm_receipt(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle confirmation of receipt - move temp to confirmed and notify admin"""
    query = update.callback_query
    if not query or not query.data:
        return
    
    await query.answer()
    order_id = query.data.split("_")[2]
    
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT o.*, p.name FROM orders o JOIN products p ON o.product_id = p.id WHERE o.order_id = ?", (order_id,))
    order = cursor.fetchone()
    conn.close()
    
    if not order or not order['temp_receipt_file_id']:
        await safe_edit_or_send(query, "❌ Không tìm thấy biên lai tạm thời. Vui lòng gửi lại.", parse_mode="HTML")
        return
    
    photo_file = order['temp_receipt_file_id']
    admin_id = ADMIN_TELEGRAM_ID if ADMIN_TELEGRAM_ID != 0 else query.from_user.id
    
    # Move temp to confirmed receipt
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("UPDATE orders SET receipt_file_id = ?, temp_receipt_file_id = NULL WHERE order_id = ?", (photo_file, order_id))
    conn.commit()
    conn.close()
    
    # Send to admin
    admin_text = (
        f"🔔 <b>BIÊN LAI MỚI ĐÃ XÁC NHẬN!</b>\n\n"
        f"🆔 Mã đơn: <b>{order_id}</b>\n"
        f"👤 Khách: {query.from_user.full_name} (@{query.from_user.username or 'N/A'}, ID: <code>{query.from_user.id}</code>)\n"
        f"📦 Sản phẩm: {order['name']}\n"
        f"💰 Số tiền: <code>{order['amount']:,.0f}</code> VNĐ\n\n"
        f"<i>Bấm nút bên dưới để duyệt đơn hàng:</i>"
    )
    keyboard = [
        [InlineKeyboardButton("✅ Duyệt Đơn & Cấp File", callback_data=f"approve_{order_id}")],
        [InlineKeyboardButton("❌ Từ Chối", callback_data=f"reject_{order_id}")]
    ]
    
    try:
        await context.bot.send_photo(
            chat_id=admin_id,
            photo=photo_file,
            caption=admin_text,
            reply_markup=InlineKeyboardMarkup(keyboard),
            parse_mode="HTML"
        )
        # Update user message
        await safe_edit_or_send(query, f"✅ Đã xác nhận biên lai cho đơn hàng <b>{order_id}</b>! Hệ thống đang xử lý đơn hàng của bạn.", parse_mode="HTML")
    except Exception as e:
        logging.error(f"Failed to notify admin: {e}")
        await safe_edit_or_send(query, "⚠️ Đã xác nhận biên lai nhưng có lỗi thông báo admin. Vui lòng liên hệ hỗ trợ.", parse_mode="HTML")


async def change_receipt(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle changing receipt - clear temp and ask for new photo"""
    query = update.callback_query
    if not query or not query.data:
        return
    
    await query.answer()
    order_id = query.data.split("_")[2]
    
    # Clear temporary receipt
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("UPDATE orders SET temp_receipt_file_id = NULL WHERE order_id = ?", (order_id,))
    conn.commit()
    conn.close()
    
    await safe_edit_or_send(query, "🔄 Đã hủy ảnh biên lai trước. Vui lòng gửi lại ảnh biên lai chính xác của bạn.", parse_mode="HTML")


async def handle_admin_action(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    if not query or not query.message or not query.data: return
    await query.answer()

    data_parts = query.data.split("_")
    action = data_parts[0]
    order_id = data_parts[1]

    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT o.*, p.name, p.file_path FROM orders o JOIN products p ON o.product_id = p.id WHERE o.order_id = ?", (order_id,))
    order = cursor.fetchone()

    if not order:
        conn.close()
        await query.message.edit_caption("❌ Đơn hàng không tồn tại!")
        return

    user_id = order['telegram_id']

    if action == "approve":
        # Generate unique license key
        license_key = generate_license_key()
        
        cursor.execute("UPDATE orders SET status = 'paid', paid_at = CURRENT_TIMESTAMP WHERE order_id = ?", (order_id,))
        # Insert license key
        cursor.execute("INSERT INTO licenses (license_key, order_id, status) VALUES (?, ?, 'active')", (license_key, order_id))
        conn.commit()
        conn.close()

        file_path_raw = order['file_path']
        
        # Resolve rclone / Google Drive remote path to local file if needed
        local_file_path = file_path_raw
        if ':' in file_path_raw:
            # Strip rclone remote prefix (e.g., "gdrive2:") before basename
            filename = file_path_raw.split(':', 1)[-1]
            local_dir = '/home/ubuntu/work/xshop/files'
            os.makedirs(local_dir, exist_ok=True)
            local_file_path = os.path.join(local_dir, filename)
            if not os.path.exists(local_file_path):
                try:
                    subprocess.run(['rclone', 'copyto', file_path_raw, local_file_path], check=True, timeout=60)
                except Exception as e:
                    logging.error(f"Failed to copy file from rclone: {e}")
        elif not os.path.isabs(file_path_raw):
            local_file_path = os.path.join('/home/ubuntu/work/xshop', file_path_raw)

        download_token = order['download_token']
        download_link = f"{DOWNLOAD_BASE_URL}/download?token={download_token}" if download_token else "Chưa có token tải (liên hệ Admin)"
        
        # Clean approval message directing to Order History
        success_text = (
            f"🎉 <b>ĐƠN HÀNG {order_id} ĐÃ ĐƯỢC DUYỆT THÀNH CÔNG!</b>\n\n"
            f"📦 Sản phẩm: <b>{order['name']}</b>\n"
            f"🔑 <b>Mật khẩu giải nén:</b> <code>Xshop</code>\n\n"
            f"💡 <b>Xem chi tiết License Key & Link tải dự phòng (Hiệu lực 24h):</b>\n"
            f"Bấm vào mục <b>\"👤 Đơn Hàng Của Tôi\"</b> ở menu chính và chọn đơn này nhé!"
        )

        keyboard = InlineKeyboardMarkup([
            [InlineKeyboardButton("🚀 Tiếp Tục Mua Sắm", callback_data="main_menu")],
            [InlineKeyboardButton("👤 Đơn Hàng Của Tôi", callback_data="my_orders")]
        ])

        try:
            if os.path.exists(local_file_path):
                with open(local_file_path, 'rb') as doc_file:
                    await context.bot.send_document(
                        chat_id=user_id,
                        document=doc_file,
                        filename=os.path.basename(local_file_path),
                        caption=success_text,
                        parse_mode="HTML",
                        reply_markup=keyboard
                    )
            else:
                await context.bot.send_message(chat_id=user_id, text=success_text + "\n\n⚠️ File sản phẩm tạm thời không khả dụng, vui lòng liên hệ Admin.", parse_mode="HTML", reply_markup=keyboard)
        except Exception as e:
            logging.error(f"Failed to send document to customer: {e}")
            await context.bot.send_message(chat_id=user_id, text=success_text, parse_mode="HTML", reply_markup=keyboard)

        await query.message.edit_caption(f"✅ <b>ĐÃ DUYỆT ĐƠN {order_id}</b> (Đã gửi file cho khách)", parse_mode="HTML")

    elif action == "reject":
        cursor.execute("UPDATE orders SET status = 'rejected' WHERE order_id = ?", (order_id,))
        conn.commit()
        conn.close()

        try:
            await context.bot.send_message(chat_id=user_id, text=f"❌ Đơn hàng <b>{order_id}</b> của bạn không được duyệt (Giao dịch không hợp lệ hoặc sai số tiền). Vui lòng liên hệ Admin.", parse_mode="HTML")
        except Exception as e:
            logging.error(f"Failed to notify customer: {e}")

        await query.message.edit_caption(f"❌ <b>ĐÃ TỪ CHỐI ĐƠN {order_id}</b>", parse_mode="HTML")

async def check_payment(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    if not query or not query.message or not query.data: return
    await query.answer("Đang kiểm tra...")
    order_id = query.data.split("_")[1]
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT o.*, p.name FROM orders o JOIN products p ON o.product_id = p.id WHERE o.order_id = ?", (order_id,))
    order = cursor.fetchone()
    conn.close()
    if order and order['status'] == 'paid':
        await query.message.reply_text(f"✅ <b>Đơn hàng đã được duyệt!</b>\nSản phẩm: {order['name']}\nFile đã được gửi trực tiếp qua chat. Mật khẩu giải nén: <code>Xshop</code>", parse_mode="HTML")
    else:
        await query.message.reply_text("⏳ Hệ thống đang đối soát giao dịch tự động. Vui lòng gửi ảnh chụp màn hình biên lai chuyển khoản vào bot nhé!", parse_mode="HTML")

async def my_orders(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    if not query or not query.message or not query.from_user: return
    await query.answer()
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT o.*, p.name FROM orders o JOIN products p ON o.product_id = p.id WHERE o.telegram_id = ? ORDER BY o.created_at DESC", (query.from_user.id,))
    orders = cursor.fetchall()
    conn.close()
    
    status_map = {'pending': '⏳ Chờ duyệt', 'paid': '✅ Đã duyệt', 'rejected': '❌ Từ chối'}
    
    if not orders:
        text = "👤 <b>LỊCH SỬ ĐƠN HÀNG:</b>\n\nChưa có đơn hàng nào."
        keyboard = [[InlineKeyboardButton("🔙 Quay Lại", callback_data="main_menu")]]
    else:
        text = "👤 <b>LỊCH SỬ ĐƠN HÀNG:</b>\n\nChọn đơn hàng để xem chi tiết (License Key, Link tải):"
        keyboard = []
        for o in orders:
            btn_text = f"{o['order_id']} - {o['name']} ({status_map.get(o['status'], o['status'])})"
            keyboard.append([InlineKeyboardButton(btn_text, callback_data=f"order_detail_{o['order_id']}")])
        keyboard.append([InlineKeyboardButton("🔙 Quay Lại", callback_data="main_menu")])
    
    await safe_edit_or_send(query, text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="HTML")

async def order_detail(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    if not query or not query.message or not query.data: return
    await query.answer()
    
    order_id = query.data.split("_")[2]
    conn = get_db()
    cursor = conn.cursor()
    # Get order + license key
    cursor.execute("""
        SELECT o.*, p.name, l.license_key 
        FROM orders o 
        JOIN products p ON o.product_id = p.id
        LEFT JOIN licenses l ON l.order_id = o.order_id
        WHERE o.order_id = ?
    """, (order_id,))
    order = cursor.fetchone()
    conn.close()
    
    if not order:
        await safe_edit_or_send(query, "❌ Đơn hàng không tồn tại!", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 Quay Lại", callback_data="my_orders")]]), parse_mode="HTML")
        return
    
    status_map = {'pending': '⏳ Chờ duyệt', 'paid': '✅ Đã duyệt', 'rejected': '❌ Từ chối'}
    license_key = order['license_key'] or 'Chưa cấp (đang chờ duyệt)'
    
    text = (
        f"📦 <b>CHI TIẾT ĐƠN HÀNG: {order_id}</b>\n\n"
        f"• Sản phẩm: <b>{order['name']}</b>\n"
        f"• Trạng thái: {status_map.get(order['status'], order['status'])}\n"
        f"• Mật khẩu giải nén: <code>Xshop</code>\n"
        f"• License Key: <code>{license_key}</code>\n"
    )
    
    if order['status'] == 'paid':
        text += (
            f"\n⚠️ <b>LƯU Ý QUAN TRỌNG:</b> Vui lòng tải về và <b>lưu trữ cục bộ</b> ngay để sử dụng lâu dài.\n"
            f"💡 <b>Hướng dẫn kích hoạt:</b> Chạy phần mềm, nhập License Key trên. Lần đầu sẽ tự động gắn với máy tính (HWID)."
        )
        # Add direct download button via Telegram
        keyboard = [
            [InlineKeyboardButton("📥 Tải Xuống File Ngay", callback_data=f"getfile_{order_id}")],
            [InlineKeyboardButton("🔙 Quay Lại Danh Sách", callback_data="my_orders")]
        ]
    else:
        keyboard = [[InlineKeyboardButton("🔙 Quay Lại Danh Sách", callback_data="my_orders")]]

    await safe_edit_or_send(query, text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="HTML")

async def get_file(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Gửi file trực tiếp cho khách khi bấm nút Tải Xuống File Ngay"""
    query = update.callback_query
    if not query or not query.message or not query.data:
        return
    await query.answer("📥 Đang chuẩn bị file...")
    
    order_id = query.data.split("_")[1]
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT o.*, p.file_path, p.name
        FROM orders o
        JOIN products p ON o.product_id = p.id
        WHERE o.order_id = ?
    """, (order_id,))
    order = cursor.fetchone()
    conn.close()
    
    if not order:
        await safe_edit_or_send(query, "❌ Đơn hàng không tồn tại!", parse_mode="HTML")
        return

    if order['status'] != 'paid':
        await safe_edit_or_send(query, "❌ Đơn hàng chưa được duyệt!", parse_mode="HTML")
        return
    
    file_path_raw = order['file_path']
    
    # Resolve rclone / Google Drive remote path to local file
    local_file_path = file_path_raw
    if ':' in file_path_raw:
        filename = file_path_raw.split(':', 1)[-1]
        local_dir = '/home/ubuntu/work/xshop/files'
        os.makedirs(local_dir, exist_ok=True)
        local_file_path = os.path.join(local_dir, filename)
        if not os.path.exists(local_file_path):
            try:
                subprocess.run(['rclone', 'copyto', file_path_raw, local_file_path], check=True, timeout=60)
            except Exception as e:
                logging.error(f"Failed to copy file from rclone: {e}")
                await safe_edit_or_send(query, "❌ Không thể tải file từ kho lưu trữ, vui lòng liên hệ Admin.", parse_mode="HTML")
                return
    elif not os.path.isabs(file_path_raw):
        local_file_path = os.path.join('/home/ubuntu/work/xshop', file_path_raw)
    
    if not os.path.exists(local_file_path):
        await safe_edit_or_send(query, "❌ File không tồn tại, vui lòng liên hệ Admin.", parse_mode="HTML")
        return
    
    # Send document directly with navigation keyboard
    try:
        keyboard = InlineKeyboardMarkup([
            [InlineKeyboardButton("🚀 Tiếp Tục Mua Sắm", callback_data="main_menu")],
            [InlineKeyboardButton("👤 Đơn Hàng Của Tôi", callback_data="my_orders")]
        ])
        with open(local_file_path, 'rb') as doc_file:
            await context.bot.send_document(
                chat_id=query.from_user.id,
                document=doc_file,
                filename=os.path.basename(local_file_path),
                caption=f"📦 File sản phẩm: <b>{order['name']}</b>\n🔑 Mật khẩu giải nén: <code>Xshop</code>",
                parse_mode="HTML",
                reply_markup=keyboard
            )
    except Exception as e:
        logging.error(f"Failed to send document: {e}")
        await safe_edit_or_send(query, "❌ Không thể gửi file, vui lòng thử lại sau.", parse_mode="HTML")


async def handle_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not update.message: return
    user = update.effective_user
    name = user.first_name if user else "Bạn"
    text = (
        f"👋 Xin chào <b>{name}</b>!\n\n"
        f"🤖 Chào mừng bạn đến với <b>X-Shop Bot</b>.\n"
        f"Hệ thống chuyên cung cấp Tools, Code và Dịch vụ kỹ thuật tự động.\n\n"
        f"Vui lòng bấm nút bên dưới để mở giao diện mua sắm:"
    )
    keyboard = [[InlineKeyboardButton("🚀 Bắt Đầu Mua Sắm (/start)", callback_data="main_menu")]]
    await update.message.reply_text(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="HTML")

def main():
    from database import init_db
    init_db()  # Ensure database schema is up-to-date
    app = ApplicationBuilder().token(BOT_TOKEN).build()
    app.add_error_handler(error_handler)
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CallbackQueryHandler(start, pattern="^main_menu$"))
    app.add_handler(CallbackQueryHandler(show_categories, pattern="^cat_.*"))
    app.add_handler(CallbackQueryHandler(view_product, pattern="^view_.*"))
    app.add_handler(CallbackQueryHandler(buy_product, pattern="^buy_.*"))
    app.add_handler(CallbackQueryHandler(check_payment, pattern="^check_.*"))
    app.add_handler(CallbackQueryHandler(handle_admin_action, pattern="^(approve|reject)_.*"))
    app.add_handler(CallbackQueryHandler(confirm_receipt, pattern="^confirm_receipt_.*"))
    app.add_handler(CallbackQueryHandler(change_receipt, pattern="^change_receipt_.*"))
    app.add_handler(CallbackQueryHandler(my_orders, pattern="^my_orders$"))
    app.add_handler(CallbackQueryHandler(order_detail, pattern="^order_detail_.*"))
    app.add_handler(CallbackQueryHandler(get_file, pattern="^getfile_.*"))
    app.add_handler(MessageHandler(filters.PHOTO, handle_photo))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_text))
    
    print("X-Shop Bot running with Semi-Auto Admin Approval workflow (WAL mode, local QR, error handler)...")
    app.run_polling()

if __name__ == '__main__':
    main()