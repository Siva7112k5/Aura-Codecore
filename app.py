from flask import Flask, request, jsonify, session, render_template
from flask_cors import CORS
from functools import wraps
import sqlite3
import os
from werkzeug.security import generate_password_hash, check_password_hash

# ✅ Point Flask to the correct template & static folders
app = Flask(__name__, 
            template_folder='../templates',   # templates/ is in the project root
            static_folder='../static')        # static/ is in the project root

app.secret_key = 'ac2-super-secret-change-in-production'
CORS(app, supports_credentials=True, origins='*')

# Database path
DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'contacts.db')

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with get_db() as conn:
        conn.execute('''CREATE TABLE IF NOT EXISTS contacts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT NOT NULL,
            phone TEXT,
            service TEXT,
            message TEXT NOT NULL,
            is_read INTEGER DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )''')
        conn.execute('''CREATE TABLE IF NOT EXISTS admins (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )''')
        cursor = conn.execute('SELECT id FROM admins WHERE username = ?', ('admin',))
        if not cursor.fetchone():
            conn.execute('INSERT INTO admins (username, password_hash) VALUES (?, ?)',
                        ('admin', generate_password_hash('ac2admin2024')))
    print("✅ Database initialized")

def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not session.get('admin_logged_in'):
            return jsonify({'error': 'Unauthorized'}), 401
        return f(*args, **kwargs)
    return decorated

# ===================== 🖥️ FRONTEND ROUTES =====================

@app.route('/')
def index():
    """Serve the main website (index.html)"""
    return render_template('index.html')

@app.route('/admin')
def admin_panel():
    """Serve the admin dashboard (admin.html)"""
    return render_template('admin.html')

# ===================== 📬 PUBLIC API =====================

@app.route('/api/contact', methods=['POST', 'OPTIONS'])
def submit_contact():
    if request.method == 'OPTIONS':
        return '', 200
    try:
        data = request.get_json(force=True)
        name = data.get('name', '').strip()
        email = data.get('email', '').strip()
        phone = data.get('phone', '').strip()
        service = data.get('service', '').strip()
        message = data.get('message', '').strip()

        if not name or not email or not message:
            return jsonify({'error': 'Name, email, message required'}), 400

        with get_db() as conn:
            conn.execute('INSERT INTO contacts (name, email, phone, service, message) VALUES (?,?,?,?,?)',
                        (name, email, phone, service, message))
        return jsonify({'success': True, 'message': 'Received!'}), 201
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# ===================== 🔐 AUTH =====================

@app.route('/api/admin/login', methods=['POST', 'OPTIONS'])
def login():
    if request.method == 'OPTIONS':
        return '', 200
    data = request.get_json(force=True)
    username = data.get('username', '').strip()
    password = data.get('password', '').strip()

    if not username or not password:
        return jsonify({'error': 'Credentials required'}), 400

    with get_db() as conn:
        admin = conn.execute('SELECT * FROM admins WHERE username = ?', (username,)).fetchone()

    if admin and check_password_hash(admin['password_hash'], password):
        session['admin_logged_in'] = True
        session['admin_username'] = username
        return jsonify({'success': True})

    return jsonify({'error': 'Invalid credentials'}), 401

@app.route('/api/admin/logout', methods=['POST'])
def logout():
    session.clear()
    return jsonify({'success': True})

# ===================== 🔒 PROTECTED API =====================

@app.route('/api/admin/stats')
@login_required
def stats():
    with get_db() as conn:
        total = conn.execute('SELECT COUNT(*) FROM contacts').fetchone()[0]
        unread = conn.execute('SELECT COUNT(*) FROM contacts WHERE is_read=0').fetchone()[0]
        today = conn.execute("SELECT COUNT(*) FROM contacts WHERE date(created_at)=date('now')").fetchone()[0]
    return jsonify({'total_messages': total, 'unread_messages': unread, 'today_messages': today})

@app.route('/api/admin/messages')
@login_required
def messages():
    with get_db() as conn:
        rows = conn.execute('SELECT * FROM contacts ORDER BY created_at DESC').fetchall()
    return jsonify({'messages': [dict(r) for r in rows], 'total': len(rows)})

@app.route('/api/admin/messages/<int:mid>/read', methods=['PUT'])
@login_required
def mark_read(mid):
    with get_db() as conn:
        conn.execute('UPDATE contacts SET is_read=1 WHERE id=?', (mid,))
    return jsonify({'success': True})

@app.route('/api/admin/messages/<int:mid>', methods=['DELETE'])
@login_required
def delete(mid):
    with get_db() as conn:
        conn.execute('DELETE FROM contacts WHERE id=?', (mid,))
    return jsonify({'success': True})

# ===================== 🚀 START =====================
if __name__ == '__main__':
    init_db()
    print("\n" + "="*50)
    print("✅ AURA CODE CORE Backend Running!")
    print("="*50)
    print("🌐 Website:    http://localhost:5000/")
    print("📊 Admin:      http://localhost:5000/admin")
    print("📧 API:        http://localhost:5000/api/contact")
    print("="*50 + "\n")
    app.run(debug=True, host='127.0.0.1', port=5000)