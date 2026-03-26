import os
import sqlite3
import json
from datetime import datetime
from pathlib import Path
from flask import Flask, jsonify, request, render_template
from flask_cors import CORS

app = Flask(__name__, static_folder='templates', static_url_path='/')
CORS(app)

# Database configuration
DB_PATH = os.getenv('DB_PATH', '/app/data/diami.db')
db_dir = Path(DB_PATH).parent
db_dir.mkdir(parents=True, exist_ok=True)

def get_db():
    """Get database connection."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    """Initialize database schema if not exists."""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            event_type TEXT NOT NULL CHECK(event_type IN ('Milk', 'Diaper')),
            timestamp DATETIME NOT NULL,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    conn.commit()
    conn.close()

def serialize_event(row):
    """Convert database row to JSON-serializable dict."""
    return {
        'id': row['id'],
        'event_type': row['event_type'],
        'timestamp': row['timestamp'],
        'created_at': row['created_at']
    }

@app.before_request
def before_request():
    """Initialize database before first request."""
    if not hasattr(app, 'db_initialized'):
        init_db()
        app.db_initialized = True

@app.route('/')
def index():
    """Serve the main SPA."""
    return render_template('index.html')

@app.route('/api/log', methods=['POST'])
def log_event():
    """Log a new event (Milk or Diaper) with server-side timestamp."""
    try:
        data = request.get_json()
        event_type = data.get('event_type')
        
        if event_type not in ['Milk', 'Diaper']:
            return jsonify({'error': 'Invalid event_type. Must be "Milk" or "Diaper".'}), 400
        
        timestamp = datetime.utcnow().isoformat() + 'Z'
        
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute(
            'INSERT INTO logs (event_type, timestamp) VALUES (?, ?)',
            (event_type, timestamp)
        )
        conn.commit()
        event_id = cursor.lastrowid
        conn.close()
        
        return jsonify({
            'id': event_id,
            'event_type': event_type,
            'timestamp': timestamp
        }), 201
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/events', methods=['GET'])
def get_events():
    """Get all events for a specific date (default: today)."""
    try:
        date_str = request.args.get('date', datetime.utcnow().strftime('%Y-%m-%d'))
        
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute('''
            SELECT * FROM logs 
            WHERE DATE(timestamp) = ? 
            ORDER BY timestamp DESC
        ''', (date_str,))
        rows = cursor.fetchall()
        conn.close()
        
        events = [serialize_event(row) for row in rows]
        return jsonify(events), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/events/<int:event_id>', methods=['DELETE'])
def delete_event(event_id):
    """Delete an event by ID."""
    try:
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute('DELETE FROM logs WHERE id = ?', (event_id,))
        conn.commit()
        rows_deleted = cursor.rowcount
        conn.close()
        
        if rows_deleted == 0:
            return jsonify({'error': 'Event not found'}), 404
        
        return jsonify({'success': True, 'deleted_id': event_id}), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/health', methods=['GET'])
def health():
    """Health check endpoint."""
    return jsonify({'status': 'ok'}), 200

if __name__ == '__main__':
    init_db()
    app.run(host='0.0.0.0', port=5000, debug=False)
