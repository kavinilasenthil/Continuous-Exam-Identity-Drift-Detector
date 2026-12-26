# Runs at http://127.0.0.1:5002/mouse-score
from flask import Flask, request, jsonify
import sys, os
import tempfile
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'features'))
from mouse_features import extract_mouse_features

app = Flask(__name__)


@app.route('/mouse-score', methods=['POST'])
def mouse_score():
    tmp_path = None
    try:
        if 'file' not in request.files:
            return jsonify({'error': "No file sent. Attach a CSV with the key 'file'."}), 400
        # A new temporary file for each request, so uploads can't overwrite each other
        with tempfile.NamedTemporaryFile(delete=False, suffix='.csv') as tmp:
            tmp_path = tmp.name
        request.files['file'].save(tmp_path)
        return jsonify(extract_mouse_features(tmp_path))
    except Exception as e:
        return jsonify({'error': 'Could not process mouse file: ' + str(e)}), 400
    finally:
        if tmp_path and os.path.exists(tmp_path):
            os.remove(tmp_path)


if __name__ == '__main__':
    app.run(port=5002)