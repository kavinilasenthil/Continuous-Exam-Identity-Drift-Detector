# Security Requirements: Continuous Exam-Identity Drift Detector

Status: privacy rules agreed by the team. Based on the code on `main` as of 26 December 2026. See also `security_review.md`.

## 1. What we protect

| Asset | Why it matters |
|---|---|
| Access codes and login tokens | Whoever holds them can act as that user |
| Keystroke and mouse data | Behavioural data about a person; recorded keys can reveal what was typed |
| Typed answers | Personal text and exam content |
| Scores and flags | A wrong or altered flag can harm a student |

### Who might attack

- **A cheating candidate**, who lets someone else write or sends fake behaviour data.
- **Someone guessing codes**, to log in as another user.
- **Someone with access to the machine**, who can read the database or temporary files.
- **An insider**, who views or changes results without a reason to.

## 2. Threats

| # | Threat | Example in our system | OWASP category (2021) | What we do now | What we plan | Owner |
|---|---|---|---|---|---|---|
| 1 | Guessing login codes | Repeated calls to `/login` | A07 Identification and Authentication Failures | Codes are hashed; same error for unknown ID and wrong code | Limit repeated attempts (later) | Dhanvanthri |
| 2 | Stolen, reused or forged tokens | `auth.py` falls back to a secret that is visible in our public code, so anyone could forge a token if `JWT_SECRET` is not set | A07 | Tokens expire after 2 hours | Refuse to start without `JWT_SECRET` | Dhanvanthri |
| 3 | Fake or replayed behaviour data | A script posts invented key events to `/submit-answer` | A04 Insecure Design | Nothing | Design decision needed; treat flags as prompts for human review | Team |
| 4 | SQL injection | `' OR '1'='1` as a student ID | A03 Injection | Queries use `?` placeholders | Keep this rule and test it | Srinethra |
| 5 | Exposure of stored data | `exam_drift.db` was committed to a public repository | A02 Cryptographic Failures | No longer tracked; older copies remain in Git history | Use test data only | Kavinila, Srinethra |
| 6 | CORS too wide | Another website calls the gateway | A05 Security Misconfiguration | Only the frontend address on port 8000 is allowed | Keep the list short | Pragun |
| 7 | Debug mode left on | Flask debugger on a running server | A05 | Still on in the stylometry server only | Turn it off | Stylometry server owner |
| 8 | Traffic without HTTPS | Codes, tokens and answers readable in transit | A02 | Gateway uses HTTPS with a self-signed certificate | Make every page call it over HTTPS | Pragun, Aryan |
| 9 | Unauthorised dashboard access | A test_taker, or anyone, reads `/sessions` | A01 Broken Access Control | A test_maker token is required | Send the token from the dashboard | Pragun, Aryan |
| 10 | Writing to another user's session | A caller sends someone else's `session_id` | A01 | User comes from the token and session ownership is checked | Test this | Srinethra |

## 3. Privacy and retention (agreed by the team)

The database stores names, roles, student IDs, hashed access codes, session times and scores. The servers write temporary CSV files while scoring and delete them afterwards.

1. **Store only scores and account details** in the database, not raw key or mouse events. *Status: in place.*
2. **Delete temporary CSV files** as soon as scoring finishes. *Status: done on all servers.*
3. **Do not keep typed answers** in this system after scoring. *Status: in place.*
4. **Delete sessions and scores after 90 days**, or sooner once any review is closed. *Status: agreed; the cleanup script is not built yet.*
5. **Only test_maker users see results.** A flag alone never decides that a student cheated; a person reviews it. *Status: access check built and tested; human review is a process rule; the browser dashboard is not yet connected to login.*
6. **Use test users only.** No real names or codes while this is a prototype. *Status: team practice.*

## 4. Draft consent notice

> During this exam, your typing rhythm, mouse movement and writing style are analysed to check that the same person is taking it throughout. The system gives a score and may flag a session for a person to review. Your typed answer is processed to calculate the score. Please continue only if you agree to this.

## 5. Limits we accept for now

- The HTTPS certificate will be temporary and self-signed, so browsers will show a warning.
- Tokens will be kept in `sessionStorage`, which scripts on the page can read.
- There is no limit on repeated login attempts.
- The feature servers have no login, so they must stay on this computer only.
- Fake behaviour data from the browser cannot yet be detected.
- The score threshold is a placeholder, so flags are not reliable yet.
