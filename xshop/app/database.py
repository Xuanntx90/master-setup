import sqlite3
import os
import uuid

DB_PATH = '/home/ubuntu/work/xshop/xshop.db'

def get_db():
    conn = sqlite3.connect(DB_PATH, timeout=30.0)
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.row_factory = sqlite3.Row
    return conn

def generate_license_key() -> str:
    """Sinh license key định dạng XKEY-XXXX-XXXX-XXXX"""
    part = uuid.uuid4().hex[:12].upper()
    return f"XKEY-{part[0:4]}-{part[4:8]}-{part[8:12]}"

def init_db():
    conn = get_db()
    cursor = conn.cursor()
    
    # Bảng người dùng
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS users (
        telegram_id INTEGER PRIMARY KEY,
        username TEXT,
        full_name TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    ''')
    
    # Bảng sequence tạo mã đơn hàng tuần tự an toàn concurrency
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS order_seq (
        id INTEGER PRIMARY KEY AUTOINCREMENT
    )
    ''')
    
    # Bảng danh mục (Hỗ trợ đa cấp: parent_id IS NULL là danh mục cha)
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS categories (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        parent_id INTEGER,
        FOREIGN KEY (parent_id) REFERENCES categories(id)
    )
    ''')
    
    # Bảng sản phẩm
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS products (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        category_id INTEGER,
        name TEXT NOT NULL,
        description TEXT,
        price REAL NOT NULL,
        file_path TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (category_id) REFERENCES categories(id)
    )
    ''')
    
    # Bảng đơn hàng
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS orders (
        order_id TEXT PRIMARY KEY,
        telegram_id INTEGER,
        product_id INTEGER,
        amount REAL,
        status TEXT DEFAULT 'pending',
        payment_ref TEXT,
        download_token TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        paid_at TIMESTAMP,
        FOREIGN KEY (telegram_id) REFERENCES users(telegram_id),
        FOREIGN KEY (product_id) REFERENCES products(id)
    )
    ''')
    
    # Thêm cột download_token nếu chưa có (migration an toàn)
    try:
        cursor.execute("ALTER TABLE orders ADD COLUMN download_token TEXT;")
        conn.commit()
    except Exception:
        pass
    
    # Thêm cột receipt_file_id nếu chưa có (track ảnh biên lai đã gửi)
    try:
        cursor.execute("ALTER TABLE orders ADD COLUMN receipt_file_id TEXT;")
        conn.commit()
    except Exception:
        pass
    
    # Thêm cột temp_receipt_file_id nếu chưa có (track ảnh biên lai tạm thời chờ xác nhận)
    try:
        cursor.execute("ALTER TABLE orders ADD COLUMN temp_receipt_file_id TEXT;")
        conn.commit()
    except Exception:
        pass
    
    # Thêm cột last_photo_at nếu chưa có (track thời gian gửi ảnh cuối để chống album/đồng thời)
    try:
        cursor.execute("ALTER TABLE orders ADD COLUMN last_photo_at TIMESTAMP;")
        conn.commit()
    except Exception:
        pass
    
    # Bảng License Key
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS licenses (
        license_key TEXT PRIMARY KEY,
        order_id TEXT,
        hwid TEXT,
        activated_at TIMESTAMP,
        status TEXT DEFAULT 'active',
        FOREIGN KEY (order_id) REFERENCES orders(order_id)
    )
    ''')
    
    conn.commit()
    conn.close()

def get_next_order_id() -> str:
    """Tạo mã đơn hàng tuần tự an toàn: XShop101, XShop102, ..."""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("INSERT INTO order_seq DEFAULT VALUES")
    seq_id = cursor.lastrowid + 100
    conn.commit()
    conn.close()
    return f"XShop{seq_id}"

if __name__ == "__main__":
    init_db()
    print(f"Database initialized with WAL mode and order sequence at {DB_PATH}")
