# Full Stack Authentication System

Next.js (App Router, TypeScript, Zustand) + FastAPI (SQLAlchemy, Alembic) + PostgreSQL.

Everything in the brief is implemented, including all four bonus items:

| Requirement | Where |
| --- | --- |
| Registration (argon2 hashing, unique email) | `POST /api/v1/auth/register` |
| Login → JWT access token (15 min) + refresh token (7 days) | `POST /api/v1/auth/login` |
| Token refresh (with rotation) | `POST /api/v1/auth/refresh` |
| Logout (refresh token revoked in DB) | `POST /api/v1/auth/logout` |
| Protected pages | `/dashboard`, `/profile`, `/admin/users` |
| Profile page (name, email, created date) | `/profile` |
| **Bonus** Password reset (link is logged) | `/forgot-password` → `/reset-password` |
| **Bonus** Roles (`user`, `admin`) | `GET /api/v1/users` + `/admin/users` |
| **Bonus** Login rate limiting (per email + per IP) | `LoginRateLimiter`, returns `429` |
| **Bonus** Email verification (link is logged) | `/verify-email`; unverified users can't edit their profile |

---

## Running locally

**Prerequisites:** Python 3.11+, Node.js 20+, PostgreSQL 14+ running locally.

### 1. Database

Create a role and a database (any names work; just match `DATABASE_URL`):

```sql
CREATE ROLE auth WITH LOGIN PASSWORD 'auth' CREATEDB;
CREATE DATABASE auth_db OWNER auth;
```

`CREATEDB` lets the test suite create its own `auth_db_test` database automatically.

### 2. Backend (http://localhost:8000)

```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate    macOS/Linux: source .venv/bin/activate
pip install -e ".[dev]"
cp .env.example .env            # then set JWT_SECRET_KEY (command is in the file)
alembic upgrade head            # creates the tables
uvicorn app.main:app --reload
```

- Swagger UI: http://localhost:8000/docs · OpenAPI JSON: http://localhost:8000/openapi.json
- Create an admin: `python -m app.scripts.create_admin --email admin@example.com --password Admin1234`
  (creates the account, or promotes an existing one; admins are marked verified).
- **Emails are not sent.** Verification and password-reset links are printed in the uvicorn log
  (`INFO app.email: EMAIL to=... `). Copy the link into the browser.

### 3. Frontend (http://localhost:3000)

```bash
cd frontend
npm install
cp .env.example .env.local
npm run dev
```

### 4. Checks

```bash
# backend
pytest                       # 25 tests; the integration ones use a real PostgreSQL (TEST_DATABASE_URL)
ruff check . && ruff format --check .

# frontend
npm run lint && npm run typecheck && npm run build
```

## Environment variables

**`backend/.env`** (see `backend/.env.example`)

| Variable | Purpose | Default |
| --- | --- | --- |
| `DATABASE_URL` | SQLAlchemy URL, e.g. `postgresql+psycopg://auth:auth@localhost:5432/auth_db` | required |
| `TEST_DATABASE_URL` | Database used by `pytest` (created if missing) | `.../auth_db_test` |
| `JWT_SECRET_KEY` | HMAC key for signing access tokens | required |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Access token lifetime | `15` |
| `REFRESH_TOKEN_EXPIRE_DAYS` | Refresh token lifetime | `7` |
| `FRONTEND_URL` | CORS origin and base URL for emailed links | `http://localhost:3000` |
| `LOGIN_MAX_FAILED_PER_EMAIL` / `LOGIN_MAX_FAILED_PER_IP` | Failed logins allowed per window | `5` / `20` |
| `LOGIN_ATTEMPT_WINDOW_MINUTES` | Rate-limit window | `15` |
| `TRUST_FORWARDED_FOR` | Read client IP from `X-Forwarded-For` (only behind a trusted proxy) | `false` |

**`frontend/.env.local`** (see `frontend/.env.example`)

| Variable | Purpose |
| --- | --- |
| `API_URL` | FastAPI base URL. Server-side only; the browser never talks to the API directly. |

No real credentials are committed; `.env` files are git-ignored.

---

## Architecture

```
Browser ──(httpOnly cookies)──> Next.js route handlers (/api/*) ──(Bearer JWT)──> FastAPI ──> PostgreSQL
```

### Backend layers (`backend/app`)

```
api/          HTTP only: routes, request/response schemas wiring, dependencies, error mapping
  deps.py       auth guards: get_current_user → require_verified_user → require_admin
  responses.py  one error shape for everything (domain, validation, 404/405, 500)
services/     business rules (AuthService, UserService, LoginRateLimiter, EmailSender)
repositories/ SQLAlchemy queries, nothing else
models/       ORM tables          schemas/  Pydantic DTOs (validation + responses)
core/         config, security primitives (hashing, JWT, token hashing), domain errors
```

Services raise domain errors (`InvalidCredentialsError`, `EmailAlreadyRegisteredError`, ...) and
know nothing about HTTP; `api/responses.py` turns them into status codes. Dependencies are
injected via FastAPI `Depends`, which is also how tests swap in a capturing email sender.

### API conventions

- Prefix `/api/v1`, resource-style paths, verbs match semantics (`PATCH /users/me`).
- Status codes: `200` OK, `201` created, `202` accepted (emails queued), `204` no body,
  `400` bad/expired link token, `401` not authenticated, `403` forbidden / email not verified,
  `409` duplicate email, `422` validation, `429` rate limited (with `Retry-After`), `500`.
- Every error has the same body so the frontend has one code path:

  ```json
  { "error": { "code": "VALIDATION_ERROR", "message": "Some fields are invalid.",
               "details": [{ "field": "password", "message": "String should have at least 8 characters" }] } }
  ```

### Database

Tables `users`, `refresh_tokens`, `action_tokens` (single-use email-verification / password-reset
tokens, one table distinguished by `purpose`). All have UUID ids and `created_at`/`updated_at`.
Migration: `backend/alembic/versions/0001_initial_schema.py`. Plain SQL equivalent:
`backend/schema.sql`.

### Frontend (`frontend/src`)

```
proxy.ts                     optimistic route guard (Next 16's name for middleware)
app/api/auth/{login,refresh,logout}   set / rotate / clear the httpOnly cookies
app/api/backend/[...path]    forwards other calls to FastAPI, adding the Bearer token from the cookie
lib/api-client.ts            browser fetch wrapper: on 401 → refresh once → retry
store/auth-store.ts          Zustand: current user + status (no tokens)
app/(guest)/...              login, register, forgot/reset password, verify email
app/(protected)/layout.tsx   layout guard; loads the user, redirects if the session is invalid
```

---

## Decisions and trade-offs

**App Router.** Route groups give a clean split between guest and protected pages with one layout
guard each, and route handlers make the BFF below a few small files. Pages that need the user
are client components reading the Zustand store, because the session can only be refreshed (and
cookies rewritten) in a route handler, not during server rendering.

**Tokens live in httpOnly cookies behind a BFF.** The API returns tokens in the JSON body (as
the brief asks), but the browser never sees that body: Next.js route handlers receive the tokens
and store them as `httpOnly`, `SameSite=Lax`, `Secure` (in production) cookies. JavaScript
can't read them, so XSS can't steal them, and nothing sensitive is in `localStorage`. The access
cookie is scoped to `/api`; the refresh cookie to `/` so `proxy.ts` can see it. `SameSite=Lax`
stops cross-site POSTs from carrying the cookies (CSRF). The generic proxy refuses
`auth/login|refresh|logout` so it can't be used to read raw tokens.

**Transparent refresh.** Any API call that gets `401` triggers one `POST /api/auth/refresh`
and is retried. Concurrent 401s share a single in-flight refresh. If refresh fails, the store is
cleared and the layout guard redirects to `/login?next=...` (the `next` value is checked to be
a same-origin path, preventing open redirects).

**Route protection in two layers.** `proxy.ts` redirects requests with no session cookie before
any page renders, which is fast but doesn't validate the token. The protected layout
then loads `/users/me`, which does. The backend authorises every request regardless; the
frontend checks (including hiding the admin page) are only UX.

**Refresh tokens are opaque random strings, stored hashed, and rotated.** They don't need to be
JWTs because the server looks them up anyway. Only their SHA-256 is stored, so a database
leak doesn't expose usable sessions (a fast hash is fine for 384-bit random values; passwords
use argon2). Each refresh revokes the old token and issues a new one. If a revoked token is
presented again, which suggests it was stolen, every session for that user is revoked. The
row is locked (`SELECT ... FOR UPDATE`) so two simultaneous refreshes can't both succeed. The
trade-off: two browser tabs refreshing at exactly the same moment can trip reuse detection and
sign the user out. Within one tab the single-flight refresh prevents this.

**Access tokens are short-lived (15 min) stateless JWTs** with `sub`, `type`, `iat`, `exp`.
They aren't revocable, so logout and password reset are effective at the latest 15 minutes
later for the access token, and immediately for refresh. `get_current_user` still loads the
user from the database, so a deleted user is locked out at once and roles are never stale.

**No account enumeration.** Wrong password and unknown email return the same `401` body. Login
for an unknown email still runs an argon2 verification so response time doesn't reveal whether
the account exists. `forgot-password` always returns the same `202`.

**Rate limiting** counts *failed* logins in a sliding window: 5 per email and 20 per IP per 15
minutes. The per-email limit stops guessing one account's password from many IPs; the per-IP
limit stops one IP spraying many accounts. While locked out, even the correct password gets
`429` with `Retry-After`. It's in memory, which is fine for one API process; several replicas
would need Redis behind the same interface. Because all traffic arrives from the Next.js
server, the BFF forwards `X-Forwarded-For`, and the API only trusts it when
`TRUST_FORWARDED_FOR=true`.

**Email verification and password reset** share one `action_tokens` table: single-use, hashed,
with expiry (24 h / 30 min). Issuing a new link invalidates older unused ones. "Limited access"
for unverified users means they can sign in and see their profile but can't edit it
(`PATCH /users/me` → `403 EMAIL_NOT_VERIFIED`) and can't use admin endpoints. A password reset
revokes all refresh tokens, and also marks the email verified since the user just proved they
control the inbox. Emails go through an `EmailSender` interface; the development implementation
logs them.

**Validation** happens on both sides: zod + react-hook-form for instant feedback, Pydantic as
the source of truth. Backend `422` field errors are mapped back onto the matching form fields.
Passwords need 8–128 characters with at least one letter and one number; emails are stored
lower-cased so uniqueness is case-insensitive.

**Tests run against real PostgreSQL**, migrated with Alembic, rather than SQLite, so they cover
the actual migration, enum types, timezone-aware timestamps and row locking. The rate limiter
also has pure unit tests with a fake clock.

**Not done, on purpose:** refresh-token cleanup job (expired rows are harmless; a cron
`DELETE ... WHERE expires_at < now()` would do), account lockout emails, a real email
provider, and Docker.
