from flask import Flask, request, jsonify, render_template, session
from flask_cors import CORS
import mysql.connector
import hashlib
import os
import json
from datetime import datetime, timedelta
from functools import wraps

app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'fintrack-secret-2025')
app.config['SESSION_COOKIE_SAMESITE'] = 'Lax'
app.config['SESSION_COOKIE_HTTPONLY'] = True
app.config['SESSION_COOKIE_SECURE']   = False   # set True only if using HTTPS
CORS(app, supports_credentials=True, origins=['http://localhost:5000','http://127.0.0.1:5000'])

# ── DB CONFIG ──────────────────────────────────────────────────────────────────
DB_CONFIG = {
    'host':     os.environ.get('DB_HOST', 'localhost'),
    'user':     os.environ.get('DB_USER', 'root'),
    'password': os.environ.get('DB_PASS', ''),
    'database': os.environ.get('DB_NAME', 'fintrack_db')
}

def get_db():
    return mysql.connector.connect(**DB_CONFIG)

def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()

# ── AUTH DECORATOR ─────────────────────────────────────────────────────────────
def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            return jsonify({'error': 'Unauthorized. Please login.'}), 401
        return f(*args, **kwargs)
    return decorated

# ── INIT DB ────────────────────────────────────────────────────────────────────
def init_db():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INT AUTO_INCREMENT PRIMARY KEY,
            name VARCHAR(100) NOT NULL,
            email VARCHAR(150) UNIQUE NOT NULL,
            password VARCHAR(255) NOT NULL,
            currency VARCHAR(10) DEFAULT 'INR',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS categories (
            id INT AUTO_INCREMENT PRIMARY KEY,
            user_id INT NOT NULL,
            name VARCHAR(100) NOT NULL,
            type ENUM('income','expense') NOT NULL,
            color VARCHAR(20) DEFAULT '#7c83ff',
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        )
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS transactions (
            id INT AUTO_INCREMENT PRIMARY KEY,
            user_id INT NOT NULL,
            category_id INT,
            amount DECIMAL(12,2) NOT NULL,
            type ENUM('income','expense') NOT NULL,
            description VARCHAR(255),
            date DATE NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
            FOREIGN KEY (category_id) REFERENCES categories(id) ON DELETE SET NULL
        )
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS budgets (
            id INT AUTO_INCREMENT PRIMARY KEY,
            user_id INT NOT NULL,
            category_id INT NOT NULL,
            month_year VARCHAR(7) NOT NULL,
            amount DECIMAL(12,2) NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
            FOREIGN KEY (category_id) REFERENCES categories(id) ON DELETE CASCADE,
            UNIQUE KEY unique_budget (user_id, category_id, month_year)
        )
    """)
    conn.commit()
    cursor.close()
    conn.close()

# ── AUTH ROUTES ────────────────────────────────────────────────────────────────
@app.route('/api/register', methods=['POST'])
def register():
    data = request.json
    name     = data.get('name','').strip()
    email    = data.get('email','').strip().lower()
    password = data.get('password','')
    if not name or not email or not password:
        return jsonify({'error': 'All fields required'}), 400
    if len(password) < 6:
        return jsonify({'error': 'Password must be at least 6 characters'}), 400
    conn = get_db()
    cursor = conn.cursor()
    try:
        cursor.execute("INSERT INTO users (name, email, password) VALUES (%s,%s,%s)",
                       (name, email, hash_password(password)))
        user_id = cursor.lastrowid
        # Seed default categories
        defaults = [
            (user_id,'Salary','income','#4caf8a'),
            (user_id,'Freelance','income','#56cfb2'),
            (user_id,'Food & Dining','expense','#ff7eb3'),
            (user_id,'Transport','expense','#ffcc44'),
            (user_id,'Shopping','expense','#7c83ff'),
            (user_id,'Utilities','expense','#ff5e6c'),
            (user_id,'Entertainment','expense','#ff9966'),
            (user_id,'Education','expense','#4fc3f7'),
        ]
        cursor.executemany("INSERT INTO categories (user_id,name,type,color) VALUES (%s,%s,%s,%s)", defaults)
        conn.commit()
        session['user_id'] = user_id
        session['user_name'] = name
        return jsonify({'message': 'Account created!', 'name': name}), 201
    except mysql.connector.IntegrityError:
        return jsonify({'error': 'Email already registered'}), 409
    finally:
        cursor.close(); conn.close()

@app.route('/api/login', methods=['POST'])
def login():
    data = request.json
    email    = data.get('email','').strip().lower()
    password = data.get('password','')
    conn = get_db()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM users WHERE email=%s AND password=%s",
                   (email, hash_password(password)))
    user = cursor.fetchone()
    cursor.close(); conn.close()
    if not user:
        return jsonify({'error': 'Invalid email or password'}), 401
    session['user_id']   = user['id']
    session['user_name'] = user['name']
    return jsonify({'message': 'Login successful', 'name': user['name']})

@app.route('/api/logout', methods=['POST'])
def logout():
    session.clear()
    return jsonify({'message': 'Logged out'})

@app.route('/api/me', methods=['GET'])
@login_required
def me():
    return jsonify({'user_id': session['user_id'], 'name': session['user_name']})

# ── CATEGORIES ─────────────────────────────────────────────────────────────────
@app.route('/api/categories', methods=['GET'])
@login_required
def get_categories():
    conn = get_db()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM categories WHERE user_id=%s ORDER BY type, name",
                   (session['user_id'],))
    cats = cursor.fetchall()
    cursor.close(); conn.close()
    return jsonify(cats)

@app.route('/api/categories', methods=['POST'])
@login_required
def add_category():
    data = request.json
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("INSERT INTO categories (user_id,name,type,color) VALUES (%s,%s,%s,%s)",
                   (session['user_id'], data['name'], data['type'], data.get('color','#7c83ff')))
    conn.commit()
    cat_id = cursor.lastrowid
    cursor.close(); conn.close()
    return jsonify({'id': cat_id, 'message': 'Category added'}), 201

# ── TRANSACTIONS ───────────────────────────────────────────────────────────────
@app.route('/api/transactions', methods=['GET'])
@login_required
def get_transactions():
    month = request.args.get('month')   # YYYY-MM
    type_ = request.args.get('type')
    limit = int(request.args.get('limit', 50))
    conn  = get_db()
    cursor = conn.cursor(dictionary=True)
    query = """
        SELECT t.*, c.name as category_name, c.color as category_color
        FROM transactions t
        LEFT JOIN categories c ON t.category_id = c.id
        WHERE t.user_id = %s
    """
    params = [session['user_id']]
    if month:
        query += " AND DATE_FORMAT(t.date, '%Y-%m') = %s"; params.append(month)
    if type_:
        query += " AND t.type = %s"; params.append(type_)
    query += " ORDER BY t.date DESC, t.created_at DESC LIMIT %s"; params.append(limit)
    cursor.execute(query, params)
    rows = cursor.fetchall()
    for r in rows: r['date'] = str(r['date'])
    cursor.close(); conn.close()
    return jsonify(rows)

@app.route('/api/transactions', methods=['POST'])
@login_required
def add_transaction():
    data = request.json
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO transactions (user_id, category_id, amount, type, description, date)
        VALUES (%s,%s,%s,%s,%s,%s)
    """, (session['user_id'], data.get('category_id'), data['amount'],
          data['type'], data.get('description',''), data['date']))
    conn.commit()
    txn_id = cursor.lastrowid
    cursor.close(); conn.close()
    return jsonify({'id': txn_id, 'message': 'Transaction added'}), 201

@app.route('/api/transactions/<int:txn_id>', methods=['DELETE'])
@login_required
def delete_transaction(txn_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM transactions WHERE id=%s AND user_id=%s",
                   (txn_id, session['user_id']))
    conn.commit()
    cursor.close(); conn.close()
    return jsonify({'message': 'Deleted'})

# ── DASHBOARD SUMMARY ──────────────────────────────────────────────────────────
@app.route('/api/summary', methods=['GET'])
@login_required
def summary():
    month = request.args.get('month', datetime.now().strftime('%Y-%m'))
    conn  = get_db()
    cursor = conn.cursor(dictionary=True)
    # Total income & expense for month
    cursor.execute("""
        SELECT type, SUM(amount) as total
        FROM transactions
        WHERE user_id=%s AND DATE_FORMAT(date,'%Y-%m')=%s
        GROUP BY type
    """, (session['user_id'], month))
    totals = {r['type']: float(r['total']) for r in cursor.fetchall()}
    income  = totals.get('income', 0)
    expense = totals.get('expense', 0)
    # By category (expense)
    cursor.execute("""
        SELECT c.name, c.color, SUM(t.amount) as total
        FROM transactions t
        JOIN categories c ON t.category_id=c.id
        WHERE t.user_id=%s AND t.type='expense' AND DATE_FORMAT(t.date,'%Y-%m')=%s
        GROUP BY c.id ORDER BY total DESC
    """, (session['user_id'], month))
    by_cat = cursor.fetchall()
    for r in by_cat: r['total'] = float(r['total'])
    # Monthly trend (last 6 months)
    cursor.execute("""
        SELECT DATE_FORMAT(date,'%Y-%m') as month,
               SUM(CASE WHEN type='income' THEN amount ELSE 0 END) as income,
               SUM(CASE WHEN type='expense' THEN amount ELSE 0 END) as expense
        FROM transactions WHERE user_id=%s
        GROUP BY month ORDER BY month DESC LIMIT 6
    """, (session['user_id'],))
    trend = cursor.fetchall()
    for r in trend: r['income']=float(r['income']); r['expense']=float(r['expense'])
    cursor.close(); conn.close()
    return jsonify({
        'month': month, 'income': income, 'expense': expense,
        'savings': round(income - expense, 2),
        'by_category': by_cat, 'trend': list(reversed(trend))
    })

# ── BUDGETS ────────────────────────────────────────────────────────────────────
@app.route('/api/budgets', methods=['GET'])
@login_required
def get_budgets():
    month = request.args.get('month', datetime.now().strftime('%Y-%m'))
    conn  = get_db()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("""
        SELECT b.*, c.name as category_name, c.color,
               COALESCE(SUM(t.amount),0) as spent
        FROM budgets b
        JOIN categories c ON b.category_id=c.id
        LEFT JOIN transactions t ON t.category_id=b.category_id
            AND t.user_id=b.user_id AND DATE_FORMAT(t.date,'%Y-%m')=b.month_year AND t.type='expense'
        WHERE b.user_id=%s AND b.month_year=%s
        GROUP BY b.id
    """, (session['user_id'], month))
    rows = cursor.fetchall()
    for r in rows: r['amount']=float(r['amount']); r['spent']=float(r['spent'])
    cursor.close(); conn.close()
    return jsonify(rows)

@app.route('/api/budgets', methods=['POST'])
@login_required
def set_budget():
    data  = request.json
    month = data.get('month_year', datetime.now().strftime('%Y-%m'))
    conn  = get_db()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO budgets (user_id,category_id,month_year,amount) VALUES (%s,%s,%s,%s)
        ON DUPLICATE KEY UPDATE amount=%s
    """, (session['user_id'], data['category_id'], month, data['amount'], data['amount']))
    conn.commit()
    cursor.close(); conn.close()
    return jsonify({'message': 'Budget saved'}), 201

# ── SERVE FRONTEND ─────────────────────────────────────────────────────────────
@app.route('/')
@app.route('/<path:path>')
def serve(path=''):
    return render_template('index.html')

if __name__ == '__main__':
    try: init_db()
    except Exception as e: print(f'DB init warning: {e}')
    app.run(debug=True, port=5000)
