from flask import Flask, render_template, request, jsonify, session
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps
from datetime import datetime
from models import init_db, get_db

app = Flask(__name__)
app.secret_key = 'dev-secret-key-change-this-later'
init_db()

def login_required(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        if 'user_id' not in session:
            return jsonify({"error": "not logged in"}), 401
        return f(*args, **kwargs)
    return wrapper

@app.route('/')
def home():
    return render_template('login.html')

@app.route('/dashboard')
def dashboard():
    return render_template('dashboard.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'GET':
        return render_template('register.html')

    data = request.json
    if not data or not data.get('email') or not data.get('password'):
        return jsonify({"error": "email and password required"}), 400
    password_hash = generate_password_hash(data['password'])
    conn = get_db()
    try:
        conn.execute(
            'INSERT INTO users (email, password_hash, name) VALUES (?, ?, ?)',
            (data['email'], password_hash, data.get('name', ''))
        )
        conn.commit()
    except conn.IntegrityError:
        return jsonify({"error": "email already registered"}), 400
    finally:
        conn.close()
    return jsonify({"message": "user registered"}), 201
@app.route('/login', methods=['POST'])
def login():
    data = request.json
    if not data or not data.get('email') or not data.get('password'):
        return jsonify({"error": "email and password required"}), 400
    conn = get_db()
    user = conn.execute('SELECT * FROM users WHERE email = ?', (data['email'],)).fetchone()
    conn.close()
    if user is None or not check_password_hash(user['password_hash'], data['password']):
        return jsonify({"error": "invalid email or password"}), 401
    session['user_id'] = user['id']
    return jsonify({"message": "logged in", "name": user['name']}), 200

@app.route('/logout', methods=['POST'])
def logout():
    session.pop('user_id', None)
    return jsonify({"message": "logged out"}), 200

@app.route('/tasks', methods=['GET'])
@login_required
def get_tasks():
    conn = get_db()
    tasks = conn.execute(
        'SELECT * FROM tasks WHERE user_id = ?', (session['user_id'],)
    ).fetchall()
    conn.close()
    return jsonify([dict(t) for t in tasks]), 200

@app.route('/tasks', methods=['POST'])
@login_required
def add_task():
    data = request.json
    if not data or not data.get('title'):
        return jsonify({"error": "title required"}), 400
    conn = get_db()
    conn.execute(
        'INSERT INTO tasks (user_id, title, deadline, done, created_at) VALUES (?, ?, ?, ?, ?)',
        (session['user_id'], data['title'], data.get('deadline'), False, datetime.now().isoformat())
    )
    conn.commit()
    conn.close()
    return jsonify({"message": "task created"}), 201

@app.route('/tasks/<int:task_id>', methods=['PUT'])
@login_required
def update_task(task_id):
    data = request.json
    conn = get_db()
    task = conn.execute(
        'SELECT * FROM tasks WHERE id = ? AND user_id = ?', (task_id, session['user_id'])
    ).fetchone()
    if task is None:
        conn.close()
        return jsonify({"error": "task not found"}), 404

    done = data.get('done', task['done'])
    title = data.get('title', task['title'])
    deadline = data.get('deadline', task['deadline'])

    conn.execute(
        'UPDATE tasks SET title = ?, deadline = ?, done = ? WHERE id = ?',
        (title, deadline, done, task_id)
    )
    conn.commit()
    conn.close()
    return jsonify({"message": "task updated"}), 200

@app.route('/tasks/<int:task_id>', methods=['DELETE'])
@login_required
def delete_task(task_id):
    conn = get_db()
    task = conn.execute(
        'SELECT * FROM tasks WHERE id = ? AND user_id = ?', (task_id, session['user_id'])
    ).fetchone()
    if task is None:
        conn.close()
        return jsonify({"error": "task not found"}), 404

    conn.execute('DELETE FROM tasks WHERE id = ?', (task_id,))
    conn.commit()
    conn.close()
    return jsonify({"message": "task deleted"}), 200
@app.route('/progress', methods=['GET'])
@login_required
def get_progress():
    conn = get_db()
    tasks = conn.execute(
        'SELECT done FROM tasks WHERE user_id = ?', (session['user_id'],)
    ).fetchall()
    conn.close()

    total = len(tasks)
    if total == 0:
        return jsonify({"progress": 0, "total": 0, "done": 0}), 200

    done_count = sum(1 for t in tasks if t['done'])
    progress = round((done_count / total) * 100)

    return jsonify({"progress": progress, "total": total, "done": done_count}), 200

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)