# Runs at http://127.0.0.1:5000
import csv
import os
import sqlite3
import sys
from datetime import datetime

from flask import Flask, request, jsonify, g
from flask_cors import CORS
from werkzeug.exceptions import HTTPException

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.append(os.path.join(HERE, '..', 'fusion'))
from fusion_client import get_keystroke_score, get_mouse_score, get_stylometry_score
from fusion_engine import combine_scores, TYPING_SPEED_REF, MOUSE_SPEED_REF, FLESCH_REF
from werkzeug.security import check_password_hash
from auth import create_token
from auth_guard import require_token

app = Flask(__name__)
CORS(app, origins=['http://127.0.0.1:8000', 'http://localhost:8000'])
app.config['MAX_CONTENT_LENGTH'] = 5 * 1024 * 1024  # bigger requests get 413

KEYSTROKE_CSV = os.path.join(HERE, 'temp_submission_keystrokes.csv')
MOUSE_CSV = os.path.join(HERE, 'temp_submission_mouse.csv')
DB_PATH = os.path.join(HERE, '..', 'db', 'exam_drift.db')
FLAG_THRESHOLD = 0.5  # TEMPORARY placeholder until threshold tuning


def write_keystroke_csv(events, path):
    """Pair keydown/keyup events into one row per key press (times in ms)."""
    pending = {}
    presses = []
    for ev in events:
        key, t = ev['key'], ev['timestamp']
        if ev['event_type'] == 'keydown':
            if key not in pending:  # ignore auto-repeat
                pending[key] = t
        elif ev['event_type'] == 'keyup' and key in pending:
            presses.append((key, pending.pop(key), t))

    if len(presses) < 2:
        raise ValueError('Not enough keystrokes captured (need at least 2).')

    presses.sort(key=lambda p: p[1])
    with open(path, 'w', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['key', 'keydown_time', 'keyup_time', 'dwell_time', 'flight_time'])
        prev_up = None
        for key, down, up in presses:
            flight = '' if prev_up is None else down - prev_up
            writer.writerow([key, down, up, up - down, flight])
            prev_up = up


def write_mouse_csv(events, path):
    """Timestamps stay in milliseconds. The mouse extractor converts speed to px/sec."""
    with open(path, 'w', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['event_type', 'x', 'y', 'timestamp'])
        for ev in events:
            writer.writerow([ev['event_type'], ev['x'], ev['y'], ev['timestamp']])


def save_score(user_id, session_id, k_score, m_score, s_score, fusion_score):
    """Saves one score row. If no session_id is sent, a new session is created
    (our choice for now; login in Week 6 will replace the default user)."""
    conn = sqlite3.connect(DB_PATH)
    try:
        now = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        if session_id is None:
            cur = conn.execute('INSERT INTO sessions (user_id, start_time) VALUES (?, ?)', (user_id, now))
            session_id = cur.lastrowid
        elif conn.execute('SELECT 1 FROM sessions WHERE session_id = ? AND user_id = ?',
                          (session_id, user_id)).fetchone() is None:
            raise ValueError('Unknown session_id')
        flagged = 1 if fusion_score < FLAG_THRESHOLD else 0
        conn.execute('INSERT INTO scores (session_id, timestamp, keystroke_score, mouse_score, '
                     'stylometry_score, fusion_score, flagged) VALUES (?, ?, ?, ?, ?, ?, ?)',
                     (session_id, now, k_score, m_score, s_score, fusion_score, flagged))
        conn.commit()
        return session_id
    finally:
        conn.close()


@app.route('/submit-answer', methods=['POST'])
@require_token('test_taker')
def submit_answer():
    # Outside try, so an oversized body returns 413 and not 500
    data = request.get_json(silent=True)
    try:
        if data is None:
            return jsonify({'error': 'Request body must be JSON.'}), 400

        keystrokes = data['keystrokes']
        mouse = data['mouse']
        answer_text = data['answer_text']

        write_keystroke_csv(keystrokes, KEYSTROKE_CSV)
        write_mouse_csv(mouse, MOUSE_CSV)

        k = get_keystroke_score(KEYSTROKE_CSV)
        m = get_mouse_score(MOUSE_CSV)
        s = get_stylometry_score(answer_text)

        fusion_score = combine_scores(k, m, s)

        # per-signal scores stored = the same normalised values the fusion averages
        session_id = save_score(g.user['user_id'], data.get('session_id'),
                                k['typing_speed'] / TYPING_SPEED_REF,
                                m['avg_speed'] / MOUSE_SPEED_REF,
                                s['Flesch Reading Ease'] / FLESCH_REF,
                                fusion_score)

        return jsonify({'fusion_score': fusion_score, 'session_id': session_id,
                        'keystroke': k, 'mouse': m, 'stylometry': s})
    except HTTPException as e:
        raise e
    except KeyError as e:
        return jsonify({'error': f'Missing field in request: {e}'}), 400
    except Exception as e:
        return jsonify({'error': str(e)}), 500
    finally:
        for p in (KEYSTROKE_CSV, MOUSE_CSV):
            try:
                os.remove(p)
            except OSError:
                pass


@app.route('/sessions', methods=['GET'])
@require_token('test_maker')
def list_sessions():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    rows = conn.execute(
        'SELECT s.session_id, u.name AS user, s.start_time, '
        'sc.fusion_score AS latest_fusion_score, sc.flagged '
        'FROM sessions s JOIN users u ON u.user_id = s.user_id '
        'LEFT JOIN scores sc ON sc.score_id = ('
        '  SELECT score_id FROM scores WHERE session_id = s.session_id '
        '  ORDER BY timestamp DESC, score_id DESC LIMIT 1) '
        'ORDER BY s.start_time DESC').fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])


@app.route('/sessions/<int:session_id>', methods=['GET'])
@require_token('test_maker')
def session_detail(session_id):
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    rows = conn.execute(
        'SELECT timestamp, keystroke_score, mouse_score, stylometry_score, fusion_score, flagged '
        'FROM scores WHERE session_id = ? ORDER BY timestamp, score_id', (session_id,)).fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])

@app.route('/login', methods=['POST'])
def login():
    data = request.get_json(silent=True) or {}
    student_id = data.get('student_id')
    code = data.get('access_code')
    if (not isinstance(student_id, str) or not isinstance(code, str)
            or not student_id or not code
            or len(student_id) > 30 or len(code) > 100):
        return jsonify({'error': 'student_id and access_code are required'}), 400

    conn = sqlite3.connect(DB_PATH)
    row = conn.execute(
        'SELECT user_id, name, role, access_code_hash FROM users WHERE student_id = ?',
        (student_id,)).fetchone()
    conn.close()

    if row is None or not row[3] or not check_password_hash(row[3], code):
        return jsonify({'error': 'Invalid ID or access code'}), 401
    return jsonify({'token': create_token(row[0], row[2]), 'role': row[2], 'name': row[1]})
if __name__ == '__main__':
        app.run(port=5000, ssl_context='adhoc')