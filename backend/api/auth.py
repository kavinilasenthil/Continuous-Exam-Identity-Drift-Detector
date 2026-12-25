import os, datetime
import jwt

SECRET = os.environ.get('JWT_SECRET')
if not SECRET:
    SECRET = 'dev-only-secret-change-me'
    print('WARNING: JWT_SECRET not set, using an insecure development secret')

def create_token(user_id, role, hours=2):
    now = datetime.datetime.now(datetime.timezone.utc)
    payload = {'sub': str(user_id), 'role': role, 'iat': now,
               'exp': now + datetime.timedelta(hours=hours)}
    return jwt.encode(payload, SECRET, algorithm='HS256')

def decode_token(token):
    return jwt.decode(token, SECRET, algorithms=['HS256'])