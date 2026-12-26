from functools import wraps
from flask import request, jsonify, g
import jwt
from auth import decode_token


def require_token(*roles):
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            header = request.headers.get('Authorization', '')
            if not header.startswith('Bearer '):
                return jsonify({'error': 'Missing token'}), 401
            try:
                payload = decode_token(header[7:])
            except jwt.InvalidTokenError:
                return jsonify({'error': 'Invalid or expired token'}), 401
            if roles and payload.get('role') not in roles:
                return jsonify({'error': 'Not allowed for this role'}), 403
            g.user = {'user_id': int(payload['sub']), 'role': payload['role']}
            return fn(*args, **kwargs)
        return wrapper
    return decorator