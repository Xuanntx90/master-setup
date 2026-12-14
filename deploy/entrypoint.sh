#!/bin/bash
# X-Shop Docker Entrypoint Script
# Handles initialization, database migration, and service startup

set -e

echo "🚀 [Entrypoint] Starting X-Shop container initialization..."

# Function to wait for dependencies
wait_for_db() {
    echo "⏳ [Entrypoint] Waiting for database to be ready..."
    while [ ! -f /app/data/xshop.db ]; do
        sleep 1
    done
    echo "✅ [Entrypoint] Database file found"
}

# Function to initialize database
init_database() {
    echo "🔧 [Entrypoint] Initializing database schema..."
    cd /app
    python3 -c "
from database import init_db
init_db()
print('Database schema initialized')
"
    echo "✅ [Entrypoint] Database initialized"
}

# Function to seed initial data if empty
seed_data() {
    echo "🌱 [Entrypoint] Checking if seed data needed..."
    cd /app
    python3 -c "
import sqlite3
conn = sqlite3.connect('data/xshop.db')
cursor = conn.cursor()
cursor.execute('SELECT COUNT(*) FROM categories')
count = cursor.fetchone()[0]
conn.close()
if count == 0:
    print('SEED_NEEDED')
else:
    print('SEED_DONE')
"
}

# Main initialization sequence
main() {
    # Ensure data directories exist
    mkdir -p /app/data /app/logs
    
    # Initialize database
    init_database
    
    # Check if we need to seed data
    SEED_STATUS=$(seed_data)
    if [ "$SEED_STATUS" = "SEED_NEEDED" ]; then
        echo "🌱 [Entrypoint] Seeding initial categories and products..."
        cd /app
        python3 -c "
from database import init_db, seed_products
init_db()
seed_products()
print('Seed data completed')
"
        echo "✅ [Entrypoint] Seed data completed"
    else
        echo "ℹ️ [Entrypoint] Database already seeded, skipping..."
    fi
    
    # Run database migrations if any
    echo "🔄 [Entrypoint] Running migrations..."
    cd /app
    python3 -c "
import sqlite3
conn = sqlite3.connect('data/xshop.db')
cursor = conn.cursor()

# Migration: Add missing columns to licenses table
try:
    cursor.execute('ALTER TABLE licenses ADD COLUMN telegram_id INTEGER;')
    print('Added telegram_id to licenses')
except: pass

try:
    cursor.execute('ALTER TABLE licenses ADD COLUMN product_id INTEGER;')
    print('Added product_id to licenses')
except: pass

try:
    cursor.execute('ALTER TABLE licenses ADD COLUMN expires_at TIMESTAMP;')
    print('Added expires_at to licenses')
except: pass

try:
    cursor.execute('ALTER TABLE licenses ADD COLUMN created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP;')
    print('Added created_at to licenses')
except: pass

conn.commit()
conn.close()
print('Migrations completed')
"
    
    echo "✅ [Entrypoint] All initialization complete!"
    echo "🚀 [Entrypoint] Starting main application..."
}

# Run initialization
main

# Execute the main command passed to container
exec "$@"