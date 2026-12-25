import sys
import datetime

import jwt
import pytest
import requests
import urllib3

sys.path.insert(0, 'backend/api')
try:
    from auth import SECRET
except ImportError:      # auth.py (Dhanvanthri) is not pushed yet
    SECRET = None

urllib3.disable_warnings()
BASE = 'https://127.0.0.1:5000'


def login(student_id, code):
    return requests.post(BASE + '/login',
                         json={'student_id': student_id, 'access_code': code}, verify=False)


def bearer(token):
    return {'Authorization': 'Bearer ' + token}


def test_wrong_code_is_rejected():
    assert login('25TST0001', 'wrong-code').status_code == 401


def test_unknown_id_gives_same_message_as_wrong_code():
    assert login('25TST0001', 'wrong-code').json() == login('99XXX9999', 'wrong-code').json()


def test_no_token_on_submit_is_rejected():
    assert requests.post(BASE + '/submit-answer', json={}, verify=False).status_code == 401


def test_test_taker_cannot_open_dashboard_data():
    token = login('25TST0001', 'testcode123').json()['token']
    assert requests.get(BASE + '/sessions', headers=bearer(token), verify=False).status_code == 403


@pytest.mark.skipif(SECRET is None, reason='auth.py not available yet')
def test_expired_token_is_rejected():
    past = datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(hours=1)
    token = jwt.encode({'sub': '1', 'role': 'test_taker', 'exp': past}, SECRET, algorithm='HS256')
    r = requests.post(BASE + '/submit-answer', json={}, headers=bearer(token), verify=False)
    assert r.status_code == 401


def test_tampered_token_is_rejected():
    token = login('25TST0001', 'testcode123').json()['token']
    bad = token[:-1] + ('A' if token[-1] != 'A' else 'B')   # change the last character
    r = requests.post(BASE + '/submit-answer', json={}, headers=bearer(bad), verify=False)
    assert r.status_code == 401


def test_sql_injection_id_is_rejected_cleanly():
    assert login("' OR '1'='1", 'anything').status_code == 401


def test_login_missing_field_gives_400():
    r = requests.post(BASE + '/login', json={'student_id': '25TST0001'}, verify=False)
    assert r.status_code == 400


def test_proctor_token_cannot_submit_answer():
    token = login('25TST0002', 'proctorcode123').json()['token']
    r = requests.post(BASE + '/submit-answer', json={}, headers=bearer(token), verify=False)
    assert r.status_code == 403


def test_proctor_can_open_dashboard_data():
    token = login('25TST0002', 'proctorcode123').json()['token']
    assert requests.get(BASE + '/sessions', headers=bearer(token), verify=False).status_code == 200


def test_oversized_body_is_rejected():
    token = login('25TST0001', 'testcode123').json()['token']
    big = 'x' * (6 * 1024 * 1024)    # 6 MB, over the 5 MB limit
    headers = dict(bearer(token), **{'Content-Type': 'application/json'})
    assert requests.post(BASE + '/submit-answer', data=big, headers=headers, verify=False).status_code == 413