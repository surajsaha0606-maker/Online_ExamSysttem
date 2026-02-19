from flask import Flask, render_template, request, redirect, session
import sqlite3
import os

# ──────────────── PATH SETUP ────────────────
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
TEMPLATE_DIR = os.path.join(BASE_DIR, 'templates')

app = Flask(__name__, template_folder=TEMPLATE_DIR)
app.secret_key = 'super-secret-key-change-this-in-production'

print("Running from:", BASE_DIR)
print("Templates folder:", TEMPLATE_DIR)

# ──────────────── DATABASE SETUP ────────────────
def init_db():
    conn = sqlite3.connect('exam.db')
    c = conn.cursor()
    
    # Users table
    c.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL
        )
    ''')
    
    # Questions table
    c.execute('''
        CREATE TABLE IF NOT EXISTS questions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            question TEXT NOT NULL,
            option1 TEXT NOT NULL,
            option2 TEXT NOT NULL,
            option3 TEXT NOT NULL,
            option4 TEXT NOT NULL,
            answer TEXT NOT NULL
        )
    ''')
    
    conn.commit()
    conn.close()

init_db()

# ──────────────── ROUTES ────────────────
@app.route('/')
def home():
    return redirect('/login')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        name = request.form.get('name')
        email = request.form.get('email')
        password = request.form.get('password')
        
        if not all([name, email, password]):
            return "Please fill all fields", 400
            
        conn = sqlite3.connect('exam.db')
        c = conn.cursor()
        try:
            c.execute(
                "INSERT INTO users (name, email, password) VALUES (?, ?, ?)",
                (name, email, password)
            )
            conn.commit()
            return redirect('/login')
        except sqlite3.IntegrityError:
            conn.close()
            return "Email already registered", 400
        finally:
            conn.close()
    
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')
        
        conn = sqlite3.connect('exam.db')
        c = conn.cursor()
        c.execute(
            "SELECT * FROM users WHERE email = ? AND password = ?",
            (email, password)
        )
        user = c.fetchone()
        conn.close()
        
        if user:
            session['user_id'] = user[0]
            session['user_name'] = user[1]
            return redirect('/dashboard')
        else:
            return "Invalid email or password", 401
    
    return render_template('login.html')

@app.route('/dashboard')
def dashboard():
    if 'user_name' not in session:
        return redirect('/login')
    return render_template('dashboard.html', name=session['user_name'])

@app.route('/exam')
def exam():
    if 'user_name' not in session:
        return redirect('/login')
        
    conn = sqlite3.connect('exam.db')
    c = conn.cursor()
    c.execute("SELECT * FROM questions")
    questions = c.fetchall()
    conn.close()
    
    return render_template('exam.html', questions=questions)

@app.route('/submit', methods=['POST'])
def submit():
    if 'user_name' not in session:
        return redirect('/login')
    
    conn = sqlite3.connect('exam.db')
    c = conn.cursor()
    c.execute("SELECT id, answer FROM questions")
    correct_answers = {row[0]: row[1] for row in c.fetchall()}
    conn.close()
    
    score = 0
    total = len(correct_answers)
    
    for qid_str, selected in request.form.items():
        try:
            qid = int(qid_str)
            if qid in correct_answers and selected == correct_answers[qid]:
                score += 1
        except ValueError:
            continue
    
    return render_template('result.html', score=score, total=total)

@app.route('/logout')
def logout():
    session.pop('user_id', None)
    session.pop('user_name', None)
    return redirect('/login')

# ──────────────── RUN ────────────────
if __name__ == '__main__':
    app.run(debug=True)