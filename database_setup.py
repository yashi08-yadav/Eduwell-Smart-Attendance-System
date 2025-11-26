import sqlite3
import numpy as np

def adapt_array(arr): return arr.tobytes()
def convert_array(text): return np.frombuffer(text, dtype=np.float64)
sqlite3.register_adapter(np.ndarray, adapt_array)
sqlite3.register_converter("array", convert_array)

conn = sqlite3.connect('institute.db')
c = conn.cursor()

# 1. Courses Table
c.execute('''
    CREATE TABLE IF NOT EXISTS courses (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL UNIQUE
    )
''')

# 2. Users Table (UPDATED with Student Details)
c.execute('''
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        roll_number TEXT UNIQUE,  -- New
        email TEXT,               -- New
        phone TEXT,               -- New
        dob DATE,                 -- New
        address TEXT,             -- New
        encoding array NOT NULL,
        counseling_status TEXT DEFAULT 'Pending',
        course_id INTEGER,
        FOREIGN KEY (course_id) REFERENCES courses (id)
    )
''')

# 3. Attendance Log Table
c.execute('''
    CREATE TABLE IF NOT EXISTS attendance_log (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (user_id) REFERENCES users (id)
    )
''')

# 4. Quiz Tables (Existing)
c.execute('''CREATE TABLE IF NOT EXISTS quizzes (id INTEGER PRIMARY KEY, name TEXT, course_id INTEGER)''')
c.execute('''CREATE TABLE IF NOT EXISTS questions (id INTEGER PRIMARY KEY, quiz_id INTEGER, question_text TEXT, option_a TEXT, option_b TEXT, option_c TEXT, option_d TEXT, correct_answer TEXT)''')
c.execute('''CREATE TABLE IF NOT EXISTS quiz_results (id INTEGER PRIMARY KEY, user_id INTEGER, quiz_id INTEGER, score INTEGER, total_questions INTEGER)''')

conn.commit()
conn.close()
print("Database updated with Student Management fields!")