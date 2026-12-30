\# Security Review (Week 6)



Reviewed by Srinethra. Scope: gateway, the three feature servers, the database and the repository, checked against the code as of this week.



| # | Finding | Where | Severity | Suggested fix | Owner |

|---|---|---|---|---|---|

| a1 | debug=True in the gateway; the Flask debugger can run code if the server is ever exposed | backend/api/gateway\_api.py (last line) | Medium | Remove debug=True, or read it from an environment variable | Srinethra | Gateway Fixed

| a2 | debug=True in the keystroke, mouse and stylometry servers | keystroke\_api.py, mouse\_api.py, stylometry\_api.py | Medium | Same fix in each file | Dhanvanthri, Pragun, Aryan | Keystroke and mouse servers fixed; stylometry_api.py still has debug=True (line 30).

| b | No secrets found in the gateway. The test database file is committed to a public repository and will hold password hashes once login exists | backend/db/exam\_drift.db | High (from Week 6) | Stop tracking the .db file and add \*.db to .gitignore | Kavinila with Srinethra |

| c | Gateway queries use ? placeholders, so no SQL injection found. mouse\_api.py saves every upload to one fixed file name, so two simultaneous uploads could overwrite each other | gateway\_api.py; mouse\_api.py | Low | Use a temporary file per request, as keystroke\_api.py does | Pragun | Fixed

| d | Error replies send str(e) back to the client and can leak internal details | gateway\_api.py and all three feature servers | Medium | Print the error in the server window and return a generic message | Srinethra and each owner | Keystroke server fixed; mouse_api.py (line 23) and stylometry_api.py (line 26) still return the raw error text.

| e | CORS currently allows every origin | gateway\_api.py (CORS(app)) | Medium | Restrict to the frontend address | Pragun | Fixed

| f | The feature servers have no login and must only be reachable from this computer | ports 5001 to 5003 | Medium | Keep the default host 127.0.0.1 and never set host='0.0.0.0' | All |

| g | The gateway saves scores under a fixed default user and trusts a session\_id sent by the browser, so any caller could add scores to any session | gateway\_api.py save\_score | High | Take the user from the token and check the session belongs to that user | Srinethra and Pragun | Fixed

| h | Behaviour data comes from the browser, so a determined cheater can send fake keystroke or mouse events. This is the biggest open risk and is not fixed this week | whole pipeline | High | Not fixed this week; needs a design decision later | Team |

| i | GET /sessions and GET /sessions/<id> have no login yet, so anyone can read every session | gateway\_api.py | High | Add the token check (Pragun's auth\_guard) | Pragun | Fixed

| j | No limit on request size | gateway\_api.py | Low | Set MAX\_CONTENT\_LENGTH to 5 MB | Pragun | Fixed

| k | JWT_SECRET used for testing is 25 bytes, below the 32-byte recommended minimum | Environment variable on each laptop | Low | Use a random phrase of at least 32 characters; never commit it | All |

Tests run: 11 passed, 0 failed (backend/tests/test_security.py). Stand-in stylometry was used on Srinethra's laptop, so the real stylometry service has not been tested with the gateway.

