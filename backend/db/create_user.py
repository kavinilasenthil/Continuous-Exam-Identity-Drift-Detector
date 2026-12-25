import sqlite3, sys
from werkzeug.security import generate_password_hash

name, student_id, access_code, role = sys.argv[1:5]
if role not in ('test_taker', 'test_maker'):
    sys.exit('role must be test_taker or test_maker')

conn = sqlite3.connect('backend/db/exam_drift.db')
conn.execute(
    'INSERT INTO users (name, role, student_id, access_code_hash) VALUES (?, ?, ?, ?)',
    (name, role, student_id, generate_password_hash(access_code)))
conn.commit()
conn.close()
print('Created user', student_id)