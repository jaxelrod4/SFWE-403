# SFWE-403

Clinical Laboratory Management System backend: FastAPI, SQLAlchemy, PostgreSQL,
and bcrypt. Routers handle HTTP requests; services contain database logic.
The frontend provides a limited demo workspace at http://localhost:3000.
Swagger UI remains available at http://localhost:8000/docs.

## Demo frontend

See the [frontend walkthrough](frontend/README.md) for the demo sequence,
file responsibilities, and a step-by-step explanation of a request.
The [Word user and code guide](frontend/docs/CLMS-Frontend-Guide.docx) and its
[GitHub-readable version](frontend/docs/frontend-guide.md) cover the same workflows
in presentation order, with code examples and troubleshooting.

With Docker Desktop running, start the workspace from the repository root:

```powershell
docker compose up -d --build frontend
```

This also starts the database and backend. For an existing database, first run the
migration described below. Open [the demo workspace](http://localhost:3000) and
sign in with an existing manager-created account. A first login opens the required
password-change form; sign in again afterward. Tokens are stored in this tab's
session storage and removed on logout. Server permissions remain authoritative.

**Open the localhost URL, not `frontend/public/index.html` directly.** A `file://`
page does not serve the scripts at their root paths or forward requests to FastAPI.
If no manager exists yet, run the bootstrap command in the backend setup below.

The workspace includes patients (create, view, update, optional linked credentials),
inventory (create items, receive supplies, remove quantities with reasons, removal
history), test definitions and runs (start runs and view material usage), and
manager controls (staff creation, standalone accounts, account unlocking).
The Request activity panel shows the last 40 requests with passwords and tokens
redacted. Test runs and assay definitions shown in the UI are those opened or
created in the current browser session; enter an existing ID to open another run.

Choose **Explore sample workspace** to rehearse with labeled in-memory sample
records. Sample requests are simulated and never contact the backend. Changes are
discarded when you leave or reload sample mode. Sample mode does not validate all
backend rules; use a live login to demonstrate authentication and permissions.

The frontend is plain HTML, CSS, and JavaScript with no build dependencies. Nginx
proxies its API requests to the backend, so no CORS change is needed. To develop
without rebuilding Docker, keep the backend running on port 8000 and run:

```powershell
cd frontend
npm start
```

Stop the Docker frontend first if it already occupies port 3000. The development
server binds to loopback only. Optional `PORT` and `CLMS_API_URL` environment
variables change its port and upstream API. Run `npm run check` for syntax checks.
Rebuild the Docker frontend after changing files in `frontend/public`.

### Frontend code layout

The scripts are loaded in order with `defer` in `frontend/public/index.html`.
They share a single `appState` object and use named functions with a simple
button-action switch. No frontend build or package installation is required.

| File under `frontend/` | Purpose |
| --- | --- |
| `public/app.js` | Startup, navigation, login/logout, and event handlers |
| `public/js/state.js` | Current user, selected screen, loaded records, and role helpers |
| `public/js/api.js` | HTTP requests, token headers, error messages, and data refresh |
| `public/js/pages.js` | Login layout, navigation, and one HTML function per screen |
| `public/js/forms.js` | Form display and named save functions such as `savePatient()` |
| `public/js/helpers.js` | Shared inputs, dialogs, tables, formatting, and messages |
| `public/js/sample-data.js` | Browser-only sample records and simulated requests |
| `public/styles.css` | Colors, layout, controls, and responsive styles |

Follow a patient creation request through `handleAction()` → `openPatientForm()` →
`savePatient()` → `sendRequest()` → FastAPI → `refreshPageData()` → `renderPage()`.
The backend remains responsible for validation, permissions, and database writes.

## Task handoff guide

See the [task handoff guide](task-handoff-guide/README.md) for overlapping Jira tasks,
completed backend features, code and test locations, and remaining work for each
owner. A [Word copy](task-handoff-guide/CLMS-Team-Task-Handoff.docx) is also available.

## Start the backend

From the repository root:

```powershell
docker compose up -d db
docker compose run --build --rm backend python -m app.migrate
docker compose run --rm backend python -m app.bootstrap_manager
docker compose up -d backend
```

The bootstrap command prompts for the initial manager email and temporary password.
It refuses to create another manager if one already exists. Existing managers can
create additional accounts through the protected API.

The migration can be run repeatedly. It adds patient addresses, first-login password
state, and session storage without removing existing records. Existing users must
change their password on their next login. Older patients keep a null address until
their information is updated; newly created patients require an address.
Run the migration before starting the updated backend against an existing database.

Open [Swagger UI](http://localhost:8000/docs). Log in at `POST /api/auth/login`,
copy `access_token`, then paste it into **Authorize**. Swagger adds the Bearer prefix.
On the first login, call `POST /api/auth/change-password` before accessing protected
functions, then log in again and authorize with the new token.

## Story behavior

| Jira story | Implementation | Demonstration |
| --- | --- | --- |
| SXFT2-5 Basic Login | Email and password authentication against bcrypt hashes | Correct credentials return a token; incorrect credentials return 401 |
| SXFT2-6 Create Patient Account | All four laboratory roles can create patient records with demographic and insurance fields | `POST /api/patients/` returns 201 and the stored patient ID |
| SXFT2-20 Secure Log In | Expiring sessions, role checks, first-login password changes, five-attempt lockout, manager-only recovery | Unauthorized requests return 401; insufficient permissions return 403 |

Patient creation follows ConOps 6.1.4. Authentication follows 6.2.1-6.2.7.
Email is the login identifier, matching the existing account model. A patient record
can exist without login credentials, matching the existing nullable `user_id` design.
Patient creation and updates are available through the demo frontend. Patient
deletion and transaction audit reporting remain outside this implementation.

### Authentication

`POST /api/auth/login`:

```json
{
  "email": "manager@example.com",
  "password": "your temporary password"
}
```

The response includes `access_token`, `token_type`, `expires_in` (1800 seconds), and
`password_change_required`. Send `Authorization: Bearer <access_token>` on subsequent
requests. Only a SHA-256 digest of the random session token is stored in the database.
Passwords are hashed with bcrypt and never returned by the API. New passwords must
contain text, have at least eight characters, and fit bcrypt's 72 UTF-8 byte limit.
The local Docker setup uses HTTP; a deployed client must connect through HTTPS to
protect passwords and Bearer tokens in transit.

- `GET /api/auth/me`: returns the current account's ID, email, and role.
- `POST /api/auth/change-password`: accepts `current_password` and `password` (the
  new password). Requires the current password and a different new password.
  Revokes all of the user's sessions, so log in again afterward.
- `POST /api/auth/logout`: revokes the current session and returns 204.
- `POST /api/accounts/{account_id}/unlock`: manager-only recovery; clears the
  failed-attempt count and invalidates any remaining sessions.

Five consecutive incorrect passwords lock the account, including its active sessions.
A successful login before the fifth failure resets the count. Unknown emails, wrong
passwords, and locked accounts receive the same 401 message. Locked accounts stay
locked until a manager unlocks them. New accounts can use only `me`, password change,
and logout until the temporary password has been changed.

### Patient creation

Any manager, collector, technician, or cashier may submit:

```json
{
  "name": "Example Patient",
  "date_of_birth": "1990-01-02",
  "address": "123 Example Street",
  "phone_number": "520-555-0100",
  "email": "patient@example.com",
  "insurance_provider": "Example Insurance",
  "insurance_policy": "POL-123"
}
```

Name, birth date, address, and phone number are required. Birth dates cannot be in
the future; required text cannot be blank. Email and insurance fields remain optional
to preserve the existing patient model's behavior. Responses include all these fields.

To create a linked patient login in the same transaction, additionally provide:

```json
{
  "user_account": {
    "email": "patient@example.com",
    "password": "Temporary123!",
    "role": "patient"
  }
}
```

Only the patient role is accepted here. Duplicate login emails return 409 and roll
back both records. Patient/provider logins can access their identity and password
functions; they cannot list laboratory patient records or administer accounts.

### Staff and account administration

Only managers may access `/api/accounts/` and `/api/staff/`. Their existing request
and response shapes are preserved. Staff creation requires one of `manager`,
`collector`, `technician`, or `cashier`; patient/provider roles cannot be assigned to
staff records. Account emails are trimmed and lowercased when created.

### Lockout email setup

Copy `.env.example` to `.env` and configure `SMTP_HOST`, `SMTP_PORT`, `SMTP_FROM`,
and, if needed, `SMTP_USER`/`SMTP_PASSWORD`. Docker Compose passes these settings to
the backend. The SMTP server must support STARTTLS. After changing these settings,
run `docker compose up -d --force-recreate backend` to reload the container environment.
On the fifth failed login, the backend sends one email to all manager accounts.
Email delivery requires these settings and reachable SMTP; missing configuration or
delivery failures are logged while the account remains locked. Delivery is synchronous
and has no automatic retry. Tests use a mocked SMTP connection and send no real email.

## Tests

From the repository root, using Python 3.12 or newer:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend/requirements-dev.txt
$env:PYTHONPATH = "backend"
.\.venv\Scripts\python.exe -m pytest backend/tests -q
```

Tests use isolated in-memory SQLite databases. They cover login failures and success,
token expiry/revocation, first-login password changes, role restrictions, lockout and
recovery, email generation, patient validation, atomic linked account creation, and
repeatable migration. PostgreSQL row locking is used to serialize login attempts;
that concurrency behavior requires a running PostgreSQL instance to verify.

For a Jira demo, show the successful operations above, then repeat patient creation
without authorization (401), with a patient login (403), and with a blank address
(422). Show five incorrect logins, rejection of the correct password while locked,
manager unlock, and successful login afterward. Actual SMTP delivery and the Docker
deployment should be checked in the team's configured environment before closing
the stories as deployed.
