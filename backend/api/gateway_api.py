# Runs at http://127.0.0.1:5000/submit-answer
import csv
import os
import sys

from flask import Flask, request, jsonify

sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'fusion'))
from fusion_client import get_keystroke_score, get_mouse_score, get_stylometry_score
from fusion_engine import combine_scores

app = Flask(__name__)

HERE = os.path.dirname(os.path.abspath(__file__))
KEYSTROKE_CSV = os.path.join(HERE, 'temp_submission_keystrokes.csv')
MOUSE_CSV = os.path.join(HERE, 'temp_submission_mouse.csv')


@app.after_request
def add_cors_headers(response):
    # lets the exam page (opened from a file) call this server
    response.headers['Access-Control-Allow-Origin'] = '*'
    response.headers['Access-Control-Allow-Headers'] = 'Content-Type'
    response.headers['Access-Control-Allow-Methods'] = 'POST, OPTIONS'
    return response


def write_keystroke_csv(events, path):
    """Pair keydown/keyup events into one row per key press, with the
    columns keystroke_features.py expects (times in milliseconds)."""
    pending = {}
    presses = []
    for ev in events:
        key, t = ev['key'], ev['timestamp']
        if ev['event_type'] == 'keydown':
            if key not in pending:          # ignore auto-repeat
                pending[key] = t
        elif ev['event_type'] == 'keyup' and key in pending:
            presses.append((key, pending.pop(key), t))

    if len(presses) < 2:
        raise ValueError('Not enough keystrokes captured (need at least 2).')

    presses.sort(key=lambda p: p[1])        # order by keydown time

    with open(path, 'w', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['key', 'keydown_time', 'keyup_time', 'dwell_time', 'flight_time'])
        prev_up = None
        for key, down, up in presses:
            dwell = up - down
            flight = '' if prev_up is None else down - prev_up
            writer.writerow([key, down, up, dwell, flight])
            prev_up = up


def write_mouse_csv(events, path):
    """Columns mouse_features.py expects. Timestamps converted from ms to
    seconds so avg_speed is in px/sec, matching the fusion reference."""
    with open(path, 'w', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['event_type', 'x', 'y', 'timestamp'])
        for ev in events:
            writer.writerow([ev['event_type'], ev['x'], ev['y'], ev['timestamp'] / 1000])


@app.route('/submit-answer', methods=['POST', 'OPTIONS'])
def submit_answer():
    if request.method == 'OPTIONS':
        return '', 204
    try:
        data = request.get_json()
        if data is None:
            return jsonify({'error': 'Request body must be JSON.'}), 400

        keystrokes = data['keystrokes']
        mouse = data['mouse']
        answer_text = data['answer_text']

        write_keystroke_csv(keystrokes, KEYSTROKE_CSV)
        write_mouse_csv(mouse, MOUSE_CSV)

        keystroke_result = get_keystroke_score(KEYSTROKE_CSV)
        mouse_result = get_mouse_score(MOUSE_CSV)
        stylometry_result = get_stylometry_score(answer_text)

        fusion_score = combine_scores(keystroke_result, mouse_result, stylometry_result)

        return jsonify({
            'fusion_score': fusion_score,
            'keystroke': keystroke_result,
            'mouse': mouse_result,
            'stylometry': stylometry_result
        })

    except KeyError as e:
        return jsonify({'error': f'Missing field in request: {e}'}), 400
    except Exception as e:
        return jsonify({'error': str(e)}), 500


if __name__ == '__main__':
    app.run(port=5000, debug=True)