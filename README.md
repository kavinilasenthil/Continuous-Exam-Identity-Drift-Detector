# Continuous Exam-Identity Drift Detector

A system for continuously monitoring behavioral signals such as keystroke dynamics, mouse behavior, and writing style to detect possible changes in a user's identity during an online exam.

## Project Structure

- `backend/features/` — Contains feature-extraction functions for keystroke, mouse, and stylometry signals.
- `backend/fusion/` — Contains the fusion logic that combines behavioral features into a single score.
- `docs/` — Contains research, documentation, and project-related documents.

## Setup

Run all commands from the repository's root folder.

1. Install the packages:

   ```
   python -m pip install -r requirements.txt
   python -m spacy download en_core_web_sm
   ```

2. Set up the database. **Warning:** `init_db.py` deletes any existing database and creates a fresh one.

   ```
   python backend/db/init_db.py
   ```

3. Set a secret for login tokens (PowerShell). Use your own long random phrase and never commit it.

   ```
   $env:JWT_SECRET = "your long random phrase"
   ```

4. Create test users (test accounts only, never real codes):

   ```
   python backend/db/create_user.py "Test Student" 25TST0001 testcode123 test_taker
   python backend/db/create_user.py "Test Proctor" 25TST0002 proctorcode123 test_maker
   ```

## Running the project

Start each server in its own terminal. Set `JWT_SECRET` in the gateway's terminal.

| Server | Command | Port |
|---|---|---|
| Gateway | `python backend/api/gateway_api.py` | 5000 |
| Keystroke | `python backend/api/keystroke_api.py` | 5001 |
| Mouse | `python backend/api/mouse_api.py` | 5002 |
| Stylometry | `python backend/api/stylometry_api.py` | 5003 |

Then serve the pages from another terminal:

```
python -m http.server 8000 --directory frontend
```

Open `http://127.0.0.1:8000/login.html`. The gateway uses HTTPS with a temporary self-signed certificate, so visit `https://127.0.0.1:5000` once and accept the browser warning. The frontend is still being connected to the gateway.

## Security notes

- Set `JWT_SECRET` before starting the gateway. Without it, login tokens use a fallback value that is public in this code.
- Never commit secrets, `.env` files or database files.
- Use test accounts only. Do not enter real names or access codes.
- The gateway uses HTTPS; the feature servers use plain HTTP. The stylometry server still has debug mode on, so run them only on your own computer.
- Keep the feature servers (ports 5001 to 5003) on `127.0.0.1`; they have no login.
- See `docs/security_requirements.md` and `docs/security_review.md`.
