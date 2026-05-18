from flask import Flask, request, jsonify, send_from_directory
import sqlite3, hashlib, os, json

app = Flask(__name__)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH  = os.path.join(BASE_DIR, 'pelet.db')
STATIC   = os.path.join(BASE_DIR, 'static')

# PIN 5882 -> SHA256
PIN_HASH = 'b62ae2df8a426804bc7c58955ceeb977e240a0727ae0018eb62a6c637ab5b135'

# ── DB ──────────────────────────────────────────────────────
def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    conn.executescript('''
        CREATE TABLE IF NOT EXISTS bahan (
            id    INTEGER PRIMARY KEY,
            data  TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS formulasi (
            id      INTEGER PRIMARY KEY AUTOINCREMENT,
            data    TEXT NOT NULL,
            created DATETIME DEFAULT CURRENT_TIMESTAMP
        );
    ''')
    conn.commit()
    conn.close()

# ── AUTH ─────────────────────────────────────────────────────
def check_pin(pin):
    if not pin:
        return False
    return hashlib.sha256(str(pin).encode()).hexdigest() == PIN_HASH

def pin_required(f):
    from functools import wraps
    @wraps(f)
    def decorated(*args, **kwargs):
        pin = request.headers.get('X-PIN') or request.json.get('pin','') if request.is_json else request.headers.get('X-PIN','')
        if not check_pin(pin):
            return jsonify({'ok': False, 'msg': 'PIN salah'}), 401
        return f(*args, **kwargs)
    return decorated

# ── STATIC ───────────────────────────────────────────────────
@app.route('/')
def index():
    return send_from_directory(STATIC, 'index.html')

@app.route('/<path:filename>')
def static_files(filename):
    return send_from_directory(STATIC, filename)

# ── API: VERIFY PIN ──────────────────────────────────────────
@app.route('/api/verify-pin', methods=['POST'])
def verify_pin():
    data = request.get_json() or {}
    if check_pin(data.get('pin', '')):
        return jsonify({'ok': True})
    return jsonify({'ok': False, 'msg': 'PIN salah'}), 401

# ── API: BAHAN ───────────────────────────────────────────────
@app.route('/api/bahan', methods=['GET'])
def get_bahan():
    conn = get_db()
    rows = conn.execute('SELECT id, data FROM bahan ORDER BY id').fetchall()
    conn.close()
    result = []
    for r in rows:
        try:
            obj = json.loads(r['data'])
            obj['id'] = r['id']
            result.append(obj)
        except:
            pass
    return jsonify({'ok': True, 'data': result})

@app.route('/api/bahan', methods=['POST'])
def save_bahan():
    body = request.get_json() or {}
    if not check_pin(body.get('pin', '')):
        return jsonify({'ok': False, 'msg': 'PIN salah'}), 401
    items = body.get('bahan', [])
    conn = get_db()
    conn.execute('DELETE FROM bahan')
    for b in items:
        bid = b.get('id')
        conn.execute('INSERT INTO bahan (id, data) VALUES (?, ?)',
                     (bid, json.dumps(b)))
    conn.commit()
    conn.close()
    return jsonify({'ok': True})

# ── API: FORMULASI ───────────────────────────────────────────
@app.route('/api/formulasi', methods=['GET'])
def get_formulasi():
    conn = get_db()
    rows = conn.execute('SELECT id, data FROM formulasi ORDER BY id DESC').fetchall()
    conn.close()
    result = []
    for r in rows:
        try:
            obj = json.loads(r['data'])
            obj['id'] = r['id']
            result.append(obj)
        except:
            pass
    return jsonify({'ok': True, 'data': result})

@app.route('/api/formulasi', methods=['POST'])
def add_formulasi():
    body = request.get_json() or {}
    if not check_pin(body.get('pin', '')):
        return jsonify({'ok': False, 'msg': 'PIN salah'}), 401
    data = body.get('data', {})
    conn = get_db()
    cur = conn.execute('INSERT INTO formulasi (data) VALUES (?)', (json.dumps(data),))
    fid = cur.lastrowid
    conn.commit()
    conn.close()
    data['id'] = fid
    return jsonify({'ok': True, 'data': data})

@app.route('/api/formulasi/<int:fid>', methods=['DELETE'])
def del_formulasi(fid):
    body = request.get_json() or {}
    if not check_pin(body.get('pin', '')):
        return jsonify({'ok': False, 'msg': 'PIN salah'}), 401
    conn = get_db()
    conn.execute('DELETE FROM formulasi WHERE id = ?', (fid,))
    conn.commit()
    conn.close()
    return jsonify({'ok': True})

# ── MAIN ─────────────────────────────────────────────────────
if __name__ == '__main__':
    init_db()
    print('PeletCalc backend running at http://0.0.0.0:9090')
    app.run(host='0.0.0.0', port=9191, debug=False)
