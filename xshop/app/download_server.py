import os
import sqlite3
import subprocess
from datetime import datetime, timedelta
from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse, JSONResponse, StreamingResponse, HTMLResponse

app = FastAPI()
DB_PATH = '/home/ubuntu/work/xshop/xshop.db'
RCLONE_REMOTE = 'gdrive2:'  # Google Drive remote configured in rclone

def get_db():
    conn = sqlite3.connect(DB_PATH, timeout=30.0)
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.row_factory = sqlite3.Row
    return conn

def stream_from_rclone(remote_path: str):
    """Stream file from rclone remote (Google Drive) using subprocess"""
    process = subprocess.Popen(
        ['rclone', 'cat', remote_path],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        bufsize=8192
    )
    return process

@app.get("/download")
def download_file(token: str):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT o.*, p.file_path, p.name FROM orders o JOIN products p ON o.product_id = p.id WHERE o.download_token = ? AND o.status = 'paid'", (token,))
    order = cursor.fetchone()
    conn.close()

    if not order:
        raise HTTPException(status_code=403, detail="Đơn hàng chưa được thanh toán hoặc không tồn tại!")

    paid_at_str = order['paid_at']
    if paid_at_str:
        try:
            paid_time = datetime.strptime(paid_at_str, "%Y-%m-%d %H:%M:%S")
            expiry_time = paid_time + timedelta(hours=24)
            if datetime.now() > expiry_time:
                raise HTTPException(
                    status_code=403, 
                    detail="⚠️ Link tải đã hết hiệu lực 24 giờ. Vui lòng liên hệ Admin để được cấp lại."
                )
        except ValueError:
            pass

    file_path = order['file_path']
    filename = os.path.basename(file_path)
    
    # If file_path is a Google Drive remote path (e.g., gdrive2:xshop_files/file.rar)
    if file_path.startswith(('gdrive', 'rclone:', 'gdrive2:', 'gdrive3:')) or ':' in file_path:
        # Stream directly from Google Drive via rclone
        def iterfile():
            process = stream_from_rclone(file_path)
            try:
                if process.stdout:
                    while True:
                        chunk = process.stdout.read(8192)
                        if not chunk:
                            break
                        yield chunk
            finally:
                if process.stdout:
                    process.stdout.close()
                process.wait()
        
        return StreamingResponse(
            iterfile(),
            media_type='application/octet-stream',
            headers={'Content-Disposition': f'attachment; filename="{filename}"'}
        )
    
    # Local file fallback
    if not os.path.isabs(file_path):
        file_path = os.path.join('/home/ubuntu/work/xshop', file_path)
    
    if not os.path.exists(file_path):
        os.makedirs(os.path.dirname(file_path), exist_ok=True)
        with open(file_path, "wb") as f:
            f.write(b"X-Shop Secure Package Content - Demo")
    
    return FileResponse(path=file_path, filename=filename, media_type='application/octet-stream')

@app.get("/api/license/activate")
def activate_license(key: str = Query(...), hwid: str = Query(...)):
    """Kích hoạt License Key lần đầu gắn với HWID của máy khách"""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM licenses WHERE license_key = ?", (key,))
    lic = cursor.fetchone()
    
    if not lic:
        conn.close()
        return JSONResponse(status_code=404, content={"success": False, "message": "License key không tồn tại!"})
    
    if lic['status'] != 'active':
        conn.close()
        return JSONResponse(status_code=403, content={"success": False, "message": "License key đã bị khóa hoặc hết hạn!"})
    
    if lic['hwid']:
        if lic['hwid'] == hwid:
            conn.close()
            return {"success": True, "message": "License đã được kích hoạt trên thiết bị này từ trước.", "hwid": hwid}
        else:
            conn.close()
            return JSONResponse(status_code=403, content={"success": False, "message": "License key đã được kích hoạt trên một thiết bị khác!"})
    
    # Gắn HWID và thời gian kích hoạt
    cursor.execute("UPDATE licenses SET hwid = ?, activated_at = CURRENT_TIMESTAMP WHERE license_key = ?", (hwid, key))
    conn.commit()
    conn.close()
    return {"success": True, "message": "Kích hoạt license thành công!", "hwid": hwid}

@app.get("/api/license/check")
def check_license(key: str = Query(...), hwid: str = Query(...)):
    """Kiểm tra trạng thái license định kỳ"""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM licenses WHERE license_key = ? AND hwid = ?", (key, hwid))
    lic = cursor.fetchone()
    conn.close()
    
    if not lic or lic['status'] != 'active':
        return JSONResponse(status_code=403, content={"success": False, "message": "License không hợp lệ hoặc sai thiết bị!"})
    
    return {"success": True, "message": "License hợp lệ.", "status": "active"}

@app.get("/", response_class=HTMLResponse)
def index_page():
    html_path = '/home/ubuntu/work/xshop/index.html'
    if os.path.exists(html_path):
        with open(html_path, 'r', encoding='utf-8') as f:
            return f.read()
    return "<h1>X-Shop Showcase</h1><p>index.html not found.</p>"

@app.get("/api/catalog")
def get_catalog():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM categories")
    categories = [dict(row) for row in cursor.fetchall()]
    
    cursor.execute("SELECT * FROM products")
    products = [dict(row) for row in cursor.fetchall()]
    conn.close()
    
    return {"categories": categories, "products": products}
