# SFWE-403

Clinical Laboratory Management System with a browser demo frontend and a FastAPI
backend. The frontend uses plain HTML, CSS, and JavaScript. The backend uses
SQLAlchemy, PostgreSQL, and bcrypt. Routers handle HTTP requests; services contain
database logic.

- [Application frontend](http://localhost:3000)
- [Swagger API documentation](http://localhost:8000/docs)

## Demo frontend

See the [frontend walkthrough](frontend/README.md) for the demo sequence,
file responsibilities, and a step-by-step explanation of a request.
The [current user and code guide](frontend/docs/frontend-guide.md) provides
additional explanations and troubleshooting.

With Docker Desktop running, start the workspace from the repository root:

```powershell
docker compose up -d db
docker compose run --build --rm backend python -m app.migrate
docker compose up -d --build backend frontend
```

The migration updates an existing database without clearing its records. Existing
materials receive a capacity of 100 if the old database did not have that field;
review that value before relying on their low-stock thresholds.

Open [the demo workspace](http://localhost:3000) and
sign in with an existing manager-created account. A first login opens the required
password-change form; sign in again afterward. Tokens are stored in this tab's
session storage and removed on logout. Server permissions remain authoritative.

**Open the localhost URL, not `frontend/public/index.html` directly.** A `file://`
page does not serve the scripts at their root paths or forward requests to FastAPI.
If no manager exists yet, run the bootstrap command in the backend setup below.

### Screens and features

| Screen or control | What it demonstrates |
| --- | --- |
| Overview | Loaded patient, inventory, staff, and session run counts |
| Patients | Create, view, and update profiles, with optional patient login creation |
| Patient records | Create and edit test results; managers can soft-delete a test record while keeping its patient profile |
| Inventory | Create materials with capacity and expiry, receive supplies, remove quantities with reasons, view removal history, check availability, and place supply orders |
| Test runs | Define material requirements, create/open a run, start it once, and inspect consumption; the backend rejects expired materials and insufficient stock |
| Operational Reports | Technicians and managers can record result receipts, log maintenance, and report turnaround, per-machine performance, and downtime |
| Reports & audit | Financial and inventory summaries, persistent audit events, test activity, and recording completed test payments |
| Point of sale | Record signed simulated test purchases with cash, debit, or credit labels and print or reopen itemized receipts |
| Team & access | Create staff profiles and standalone logins, and unlock accounts |
| Notifications | Managers can view saved low-stock and expiry messages from their own account |
| Request activity | Inspect the last 40 requests and responses, with passwords and tokens redacted |

Use a manager account for the complete demo. Collectors, technicians, and cashiers
can use patient profiles and patient test records. Patient and provider accounts
currently have limited Overview and password/session controls, without dedicated
patient or provider portals. The backend enforces these restrictions independently
of which navigation buttons the frontend enables.

### Suggested demo sequence

1. Sign in as a manager and show the API connection badge on Overview.
2. Create a patient, then create and update a test record using that patient's ID.
3. Create a material with unit mL, capacity 100, and a future expiry. Receive 20,
   remove 2 with a reason, and inspect its removal history.
4. Order another 25 and show that placing an order does not change the 18 in stock.
5. Define an assay requiring 1 mL, create and start its run, and show 17 remaining.
6. Show a prepared expired-material run being rejected, then open Notifications.
7. Soft-delete the disposable patient test record, inspect its DELETE request, and
   sign out. The patient's profile remains.

An optional technician login demonstrates that manager-only screens are disabled.
Complete required first-login password changes before recording the demo.

### Current scope and limitations

- Inventory History records manual removals. Receipts and test consumption do not
  appear together in that history; test usage has its own View usage dialog.
- Remove can dispose of expired quantities with a reason, but there is no control
  to archive or delete an empty or expired material from the directory.
- Supply orders are internal requests. They do not contact a supplier, process a
  payment, or automatically add stock when placed.
- Availability considers stock and expiry. Each material has one expiry date,
  rather than separate expiration dates for delivery lots.
- A manual removal crossing below 20% of capacity creates a low-stock notification.
  Capacity is a threshold reference, not a hard storage limit. Run consumption does
  not currently trigger that removal-based notification.
- Expiry checks run at backend startup and daily at 6 AM Phoenix time for items
  expiring within 30 days or already expired. A newly dated item may need the next
  check before a message appears. There is no mark-as-read or dismissal control.
- Orders, patient test records, runs, and assay definitions displayed are those
  created or opened in this browser session. Live changes persist in PostgreSQL,
  but the backend does not expose list-all endpoints for those resources. Keep
  returned IDs to reopen patient test records and runs after reloading.
- Patient test records and material-consuming test runs are separate workflows.

### Login token

The frontend stores the current token in Session Storage under `clms.token` for
`http://localhost:3000`. In browser Developer Tools, use Application/Storage, or run
`sessionStorage.getItem("clms.token")` in the Console. Paste the token into Swagger's
Authorize dialog when demonstrating the API. Treat it like a password and keep it
out of recordings. Sessions expire after 30 minutes; logout, lockout, and password
changes can revoke them sooner.

### Practice mode and local development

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
| `public/js/release-features.js` | Patient test records, soft deletion, supply orders, availability labels, and notifications |
| `public/js/helpers.js` | Shared inputs, dialogs, tables, formatting, and messages |
| `public/js/sample-data.js` | Browser-only sample records and simulated requests |
| `public/styles.css` | Colors, layout, controls, and responsive styles |

Follow a patient creation request through `handleAction()` → `openPatientForm()` →
`savePatient()` → `sendRequest()` → FastAPI → `refreshPageData()` → `renderPage()`.
The backend remains responsible for validation, permissions, and database writes.

## Operational Reports

SXFT2-32 implements ConOps §6.5.4. Run the standard migration to create the reporting tables, then sign in as a technician or manager and open **Operational Reports**. Use **Record result receipt** on a started run and **Log maintenance** for calibration, preventive maintenance, or repair. Use a consistent machine ID and select inclusive UTC dates in **Generate report**.

| Measure | Definition |
| --- | --- |
| Specimen turnaround | Collection to result receipt for runs with a linked specimen and timestamps in order |
| Machine performance | Recorded completions and average run start to result receipt per machine |
| Machine maintenance | Maintenance events and the sum of logged downtime minutes per machine |

The reporting period uses the result receipt date for runs and the performed date for maintenance. Machine IDs are trimmed and uppercased. Run results and maintenance events are entered by staff. The report presents operational measurements without patient details. See the [frontend guide](frontend/docs/frontend-guide.md#operational-reports) and [handoff guide](task-handoff-guide/README.md#sxft2-32-operational-reports) for the demo and API workflow.

## Sprint 5 reporting and audit

See the [Sprint 5 feature and code report](SPRINT-5-REPORT.md) for the five stories, their API and UI entry points, and a demo sequence. In the live workspace **Reports & audit** gives managers access to financial, inventory, and transaction audit reports, laboratory staff access to test activity, and cashiers and managers access to record completed test payments. Run the standard migration first.

## Sprint 6 point of sale

Run the standard migration, sign in as laboratory staff, and open **Point of sale** in the live workspace. Use **New purchase** to look up one or more test runs by ID, enter USD prices, choose the simulated payment method, and capture the customer’s typed signature for the entire cart. Record the checkout and use **Print receipt** or **Open receipt**. Saved receipts are available to the staff member who recorded the purchase and to managers.

The POS stores simulated purchases separately from the existing external-payment ledger. See the [Sprint 6 POS code guide](SPRINT-6-POS.md) for the story mapping, request flow, and demo.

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

## Clinical workflow demo

The live **Clinical workflow** screen connects physician registration and telephone orders, specimen collection and barcode issuance, patient lab history, and laboratory profile editing. Start as manager to create a physician, patient, supply, and test definition. Enter a physician order and copy its run ID. Sign in as collector and use the same patient and run IDs to collect the specimen and issue its PNG barcode. Reopen the run as manager before demonstrating operations, checkout, and reports. Test definitions and runs can be referenced by ID.

The browser uses the existing clinical endpoints and server role checks. Machine ID and result receipt time can be recorded under **Operational Reports**. Automated machine file import is outside this browser walkthrough.
