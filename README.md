# Mail Authentication Demo (FastAPI)

A compact FastAPI app you can run during your session to **demonstrate 4 email-based auth patterns**:

1. **Email verification** on signup
2. **Email + Password** login
3. **Magic link** login
4. **Email OTP** login

Emails are **printed to the terminal** (and logged to `app/sent_emails.log`) so you can copy links/codes live during the demo.

---

## Quick Start

```bash
# 1) Create and activate a virtual env (optional but recommended)
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate

# 2) Install dependencies
pip install -r requirements.txt

# 3) Run the API
uvicorn app.main:app --reload
```

Open: http://127.0.0.1:8000/docs to try endpoints.

### Environment (optional)

Create a `.env` file (or set env vars) if you like:

```
SECRET_KEY=devsecret-change-me
JWT_EXPIRE_MIN=30
APP_BASE_URL=http://127.0.0.1:8000
```

---

## Endpoints Overview

### Signup & Verification
- `POST /signup` — body: `{ "email": "user@example.com", "password": "Secret123!" }`
  - Creates user (unverified), sends verification email (printed/logged).
- `GET /verify?token=...` — consumes verification token and marks the user verified.

### Password Login
- `POST /login/password` — body: `{ "email": "...", "password": "..." }`
  - Requires verified email. Returns a bearer token.

### Magic Link Login
- `POST /login/magic/request` — body: `{ "email": "..." }`
  - Sends a single-use magic link.
- `GET /login/magic/consume?token=...`
  - Returns a bearer token if valid.

### Email OTP Login
- `POST /login/otp/request` — body: `{ "email": "..." }`
  - Sends a 6-digit code (valid for 5 min).
- `POST /login/otp/verify` — body: `{ "email": "...", "otp": "123456" }`
  - Returns a bearer token if valid.

### Authenticated Test
- `GET /me` — supply `Authorization: Bearer <token>`

---

## Security Notes (for the session)
- Tokens are short-lived and **single-use** where appropriate.
- Passwords are stored as **bcrypt hashes**.
- JWTs are **signed** with `SECRET_KEY`.
- Magic links and OTPs **expire** and are invalidated after use.
- Rate-limiting, IP throttling, and production mail delivery are out-of-scope but discussed.

---

## Folder Structure

```
mail-auth-demo/
├── app/
│   ├── main.py
│   ├── db.py
│   ├── models.py
│   ├── schemas.py
│   ├── auth.py
│   ├── emailer.py
│   └── utils.py
├── requirements.txt
└── README.md
```

---

## Live Demo Script (suggested)
1. **Signup** a new user → copy **verification link** from logs → open in browser.
2. Try **password login** → show `401` if unverified, **200** after verification.
3. Request a **magic link** → open the link → observe auto-login token response.
4. Request **OTP** → copy code from terminal → verify → receive token.
5. Hit **/me** with the bearer token to show authenticated identity.
```
