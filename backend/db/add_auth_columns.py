import sqlite3

conn = sqlite3.connect('backend/db/exam_drift.db')
for stmt in (
    'ALTER TABLE users ADD COLUMN student_id TEXT',
    'ALTER TABLE users ADD COLUMN access_code_hash TEXT',
    'CREATE UNIQUE INDEX IF NOT EXISTS idx_users_student_id ON users(student_id)',
):
    try:
        conn.execute(stmt)
    except sqlite3.OperationalError as e:
        print('Skipped:', e)
conn.commit()
conn.close()