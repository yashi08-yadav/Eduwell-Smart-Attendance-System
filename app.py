import face_recognition
from flask import Flask, request, jsonify, render_template, redirect, url_for, session
import sqlite3
import numpy as np
from datetime import datetime
from functools import wraps 

# ---------------------------------------------------
# DATABASE CONFIGURATION
# ---------------------------------------------------
def adapt_array(arr):
    return arr.tobytes()

def convert_array(text):
    return np.frombuffer(text, dtype=np.float64)

sqlite3.register_adapter(np.ndarray, adapt_array)
sqlite3.register_converter("array", convert_array)

# ---------------------------------------------------
# APP CONFIGURATION
# ---------------------------------------------------
app = Flask(__name__)
app.secret_key = 'eduwell_secure_key_2025'

# ---------------------------------------------------
# HELPER FUNCTIONS
# ---------------------------------------------------
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'logged_in' not in session:
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

def get_db_connection():
    conn = sqlite3.connect('institute.db', detect_types=sqlite3.PARSE_DECLTYPES)
    return conn

# ---------------------------------------------------
# PAGE ROUTES (Views)
# ---------------------------------------------------
@app.route("/")
def home():
    return render_template("index.html")

@app.route("/counseling_page")
def counseling_page():
    return render_template("counseling.html")

@app.route("/quiz_list")
def quiz_list():
    conn = get_db_connection()
    c = conn.cursor()
    c.execute("""
        SELECT quizzes.id, quizzes.name, courses.name 
        FROM quizzes 
        LEFT JOIN courses ON quizzes.course_id = courses.id
    """)
    quizzes = c.fetchall()
    conn.close()
    return render_template("quiz_list.html", quizzes=quizzes)

# --- Auth ---
@app.route("/login", methods=['GET', 'POST'])
def login():
    error = None
    if request.method == 'POST':
        if request.form['username'] == 'admin' and request.form['password'] == '1234':
            session['logged_in'] = True
            return redirect(url_for('dashboard'))
        else:
            error = 'Invalid username or password'
    return render_template("login.html", error=error)

@app.route('/logout')
def logout():
    session.pop('logged_in', None)
    return redirect(url_for('login'))

# --- Admin Pages ---
@app.route("/dashboard")
@login_required 
def dashboard():
    conn = get_db_connection()
    c = conn.cursor()
    c.execute("""
        SELECT users.id, users.name, users.counseling_status, courses.name, users.roll_number 
        FROM users 
        LEFT JOIN courses ON users.course_id = courses.id
    """)
    users = c.fetchall()
    conn.close()
    return render_template("dashboard.html", users=users)

@app.route("/register_page")
@login_required 
def register_page():
    conn = get_db_connection()
    c = conn.cursor()
    c.execute("SELECT * FROM courses")
    courses = c.fetchall()
    conn.close()
    return render_template("register.html", courses=courses)

@app.route("/attendance_log")
@login_required 
def attendance_log():
    conn = get_db_connection()
    c = conn.cursor()
    c.execute("""
        SELECT users.name, attendance_log.timestamp
        FROM attendance_log
        JOIN users ON users.id = attendance_log.user_id
        ORDER BY attendance_log.timestamp DESC
    """)
    logs = c.fetchall()
    conn.close()
    return render_template("log.html", logs=logs)

@app.route("/courses_page")
@login_required
def courses_page():
    conn = get_db_connection()
    c = conn.cursor()
    c.execute("SELECT * FROM courses")
    courses = c.fetchall()
    conn.close()
    return render_template("courses.html", courses=courses)

@app.route("/quiz_admin")
@login_required
def quiz_admin():
    conn = get_db_connection()
    c = conn.cursor()
    c.execute("SELECT * FROM courses")
    courses = c.fetchall()
    c.execute("""
        SELECT quizzes.id, quizzes.name, courses.name 
        FROM quizzes 
        LEFT JOIN courses ON quizzes.course_id = courses.id
    """)
    quizzes = c.fetchall()
    conn.close()
    return render_template("quiz_admin.html", courses=courses, quizzes=quizzes)

@app.route("/report_page")
@login_required
def report_page():
    return render_template("report.html")

@app.route("/student_profile/<int:user_id>")
@login_required
def student_profile(user_id):
    conn = get_db_connection()
    c = conn.cursor()
    c.execute("""
        SELECT users.*, courses.name 
        FROM users 
        LEFT JOIN courses ON users.course_id = courses.id 
        WHERE users.id = ?
    """, (user_id,))
    user = c.fetchone()
    c.execute("SELECT timestamp FROM attendance_log WHERE user_id = ? ORDER BY timestamp DESC", (user_id,))
    attendance = c.fetchall()
    conn.close()
    return render_template("student_profile.html", user=user, attendance=attendance)

@app.route("/edit_user/<int:user_id>", methods=['GET', 'POST'])
@login_required
def edit_user(user_id):
    conn = get_db_connection()
    c = conn.cursor()
    if request.method == 'POST':
        c.execute("UPDATE users SET name = ?, counseling_status = ?, course_id = ? WHERE id = ?", 
                  (request.form['name'], request.form['counseling_status'], request.form['course_id'], user_id))
        conn.commit()
        conn.close()
        return redirect(url_for('dashboard'))
    
    c.execute("SELECT * FROM courses")
    courses = c.fetchall()
    c.execute("SELECT id, name, counseling_status, course_id FROM users WHERE id = ?", (user_id,))
    user = c.fetchone()
    conn.close()
    return render_template("edit_user.html", user=user, courses=courses)

@app.route("/quiz/<int:quiz_id>/questions", methods=['GET', 'POST'])
@login_required
def quiz_questions(quiz_id):
    conn = get_db_connection()
    c = conn.cursor()
    if request.method == 'POST':
        c.execute("""
            INSERT INTO questions (quiz_id, question_text, option_a, option_b, option_c, option_d, correct_answer)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (quiz_id, request.form['question_text'], request.form['option_a'], request.form['option_b'], 
              request.form['option_c'], request.form['option_d'], request.form['correct_answer']))
        conn.commit()
        return redirect(url_for('quiz_questions', quiz_id=quiz_id))
    
    c.execute("SELECT * FROM quizzes WHERE id = ?", (quiz_id,))
    quiz = c.fetchone()
    c.execute("SELECT * FROM questions WHERE quiz_id = ?", (quiz_id,))
    questions = c.fetchall()
    conn.close()
    return render_template("quiz_questions.html", quiz=quiz, questions=questions)

@app.route("/take_quiz/<int:quiz_id>", methods=['GET', 'POST'])
def take_quiz(quiz_id):
    conn = get_db_connection()
    c = conn.cursor()
    if request.method == 'POST':
        score = 0
        c.execute("SELECT id, correct_answer FROM questions WHERE quiz_id = ?", (quiz_id,))
        questions = c.fetchall()
        for q in questions:
            if request.form.get(f'question_{q[0]}') == q[1]:
                score += 1
        # Placeholder user_id 1 for demo
        c.execute("INSERT INTO quiz_results (user_id, quiz_id, score, total_questions) VALUES (?, ?, ?, ?)", 
                  (1, quiz_id, score, len(questions)))
        conn.commit()
        conn.close()
        return f"<div style='text-align:center; margin-top:50px; font-family:sans-serif;'><h1>Quiz Completed!</h1><h2>Score: {score}/{len(questions)}</h2><a href='/quiz_list'>Back</a></div>"

    c.execute("SELECT * FROM quizzes WHERE id = ?", (quiz_id,))
    quiz = c.fetchone()
    c.execute("SELECT * FROM questions WHERE quiz_id = ?", (quiz_id,))
    questions = c.fetchall()
    conn.close()
    return render_template("take_quiz.html", quiz=quiz, questions=questions)

# ---------------------------------------------------
# API ENDPOINTS (Logic Handlers)
# ---------------------------------------------------

# --- REGISTER (With Duplicate Check) ---
@app.route("/register", methods=['POST'])
@login_required 
def register():
    try:
        name = request.form['name']
        roll_number = request.form.get('roll_number', '')
        email = request.form.get('email', '')
        phone = request.form.get('phone', '')
        dob = request.form.get('dob', '')
        address = request.form.get('address', '')
        course_id = request.form.get('course_id', '')
        image_file = request.files['image']

        image = face_recognition.load_image_file(image_file)
        encodings = face_recognition.face_encodings(image)
        
        if not encodings:
            return jsonify({"status": "Error: No face found in the image."}), 400
        
        new_encoding = encodings[0]

        # --- DUPLICATE FACE CHECK ---
        conn = get_db_connection()
        c = conn.cursor()
        c.execute("SELECT name, encoding FROM users")
        existing_users = c.fetchall()
        
        for user in existing_users:
            existing_name = user[0]
            existing_encoding = user[1]
            # Strict comparison (tolerance=0.5)
            match = face_recognition.compare_faces([existing_encoding], new_encoding, tolerance=0.5)
            if match[0]:
                conn.close()
                return jsonify({"status": f"Error: Face already registered as '{existing_name}'!"}), 400
        
        # Insert
        c.execute("""
            INSERT INTO users (name, roll_number, email, phone, dob, address, encoding, counseling_status, course_id) 
            VALUES (?, ?, ?, ?, ?, ?, ?, 'Pending', ?)
        """, (name, roll_number, email, phone, dob, address, new_encoding, course_id))
        
        conn.commit()
        conn.close()
        return jsonify({"status": f"Student {name} registered successfully!"})

    except Exception as e:
        return jsonify({"status": f"Error: {str(e)}"}), 500

@app.route("/recognize", methods=['POST'])
def recognize():
    if 'image' not in request.files: return jsonify({"status": "No image file sent"}), 400
    
    image = face_recognition.load_image_file(request.files['image'])
    encodings = face_recognition.face_encodings(image)
    
    if not encodings: return jsonify({"status": "No face found in the image."}), 400
    unknown_encoding = encodings[0]

    conn = get_db_connection()
    c = conn.cursor()
    c.execute("SELECT id, name, encoding FROM users")
    users = c.fetchall()
    
    status = "Match not found."
    if users:
        matches = face_recognition.compare_faces([u[2] for u in users], unknown_encoding)
        if True in matches:
            user = users[matches.index(True)]
            today = datetime.now().strftime('%Y-%m-%d')
            
            c.execute("SELECT * FROM attendance_log WHERE user_id = ? AND date(timestamp) = ?", (user[0], today))
            if c.fetchone():
                status = f"Welcome, {user[1]}. You are already marked present."
            else:
                c.execute("INSERT INTO attendance_log (user_id, timestamp) VALUES (?, ?)", (user[0], datetime.now()))
                conn.commit()
                status = f"Match found! Welcome, {user[1]}. Attendance marked."
    
    conn.close()
    return jsonify({"status": status})

@app.route("/verify_qr", methods=['POST'])
def verify_qr():
    user_id = request.get_json().get('user_id')
    if not user_id: return jsonify({"error": "No ID"}), 400
    
    conn = get_db_connection()
    c = conn.cursor()
    c.execute("SELECT name, counseling_status FROM users WHERE id = ?", (user_id,))
    user = c.fetchone()
    conn.close()
    
    if user: return jsonify({"found": True, "name": user[0], "status": user[1]})
    return jsonify({"found": False, "status": "User not found"})

# --- Data Management ---
@app.route("/add_course", methods=['POST'])
@login_required
def add_course():
    try:
        conn = get_db_connection()
        conn.execute("INSERT INTO courses (name) VALUES (?)", (request.form['course_name'],))
        conn.commit(); conn.close()
    except: pass
    return redirect(url_for('courses_page'))

@app.route("/create_quiz", methods=['POST'])
@login_required
def create_quiz():
    try:
        conn = get_db_connection()
        conn.execute("INSERT INTO quizzes (name, course_id) VALUES (?, ?)", 
                     (request.form['quiz_name'], request.form['course_id']))
        conn.commit(); conn.close()
    except: pass
    return redirect(url_for('quiz_admin'))

@app.route("/get_report", methods=['POST'])
@login_required
def get_report():
    date_str = request.json['date']
    conn = get_db_connection()
    c = conn.cursor()
    c.execute("SELECT id, name FROM users")
    users = c.fetchall()
    c.execute("SELECT user_id FROM attendance_log WHERE date(timestamp) = ?", (date_str,))
    present_ids = {row[0] for row in c.fetchall()}
    conn.close()
    
    present = [(u[0], u[1]) for u in users if u[0] in present_ids]
    absent = [(u[0], u[1]) for u in users if u[0] not in present_ids]
    return jsonify({'present': present, 'absent': absent})

@app.route("/delete_user", methods=['POST'])
@login_required
def delete_user():
    uid = request.form['user_id']
    conn = get_db_connection()
    conn.execute("DELETE FROM attendance_log WHERE user_id = ?", (uid,))
    conn.execute("DELETE FROM users WHERE id = ?", (uid,))
    conn.commit(); conn.close()
    return redirect(url_for('dashboard'))

@app.route("/delete_course", methods=['POST'])
@login_required
def delete_course():
    conn = get_db_connection()
    conn.execute("DELETE FROM courses WHERE id = ?", (request.form['course_id'],))
    conn.commit(); conn.close()
    return redirect(url_for('courses_page'))

@app.route("/delete_quiz", methods=['POST'])
@login_required
def delete_quiz():
    qid = request.form['quiz_id']
    conn = get_db_connection()
    conn.execute("DELETE FROM questions WHERE quiz_id = ?", (qid,))
    conn.execute("DELETE FROM quiz_results WHERE quiz_id = ?", (qid,))
    conn.execute("DELETE FROM quizzes WHERE id = ?", (qid,))
    conn.commit(); conn.close()
    return redirect(url_for('quiz_admin'))

@app.route("/delete_question", methods=['POST'])
@login_required
def delete_question():
    conn = get_db_connection()
    conn.execute("DELETE FROM questions WHERE id = ?", (request.form['question_id'],))
    conn.commit(); conn.close()
    return redirect(url_for('quiz_questions', quiz_id=request.form['quiz_id']))

@app.route("/clear_log", methods=['POST'])
@login_required
def clear_log():
    conn = get_db_connection()
    conn.execute("DELETE FROM attendance_log")
    conn.commit(); conn.close()
    return redirect(url_for('attendance_log'))

# ---------------------------------------------------
# RUN SERVER
# ---------------------------------------------------
if __name__ == "__main__":
    app.run(host='0.0.0.0', port=5000, debug=True)