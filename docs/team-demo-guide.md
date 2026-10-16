# CLMS Team Demo Guide

Prepared for the SFWE 403 project team by Brandon Sisco

This guide demonstrates the backend implementation of SXFT2-5 Basic Login, SXFT2-6 Create Patient Account, and SXFT2-20 Secure Log In. Use Swagger UI to show working requests, expected responses, and access restrictions. Allow about 15 minutes for the demonstration after setup.

## Prepare the demonstration

Start Docker Desktop and wait for its engine to be ready. Open PowerShell or Git Bash in the SFWE-403 repository. Verify Docker before running the project commands:

```bash
docker info
docker compose up -d db
docker compose run --build --rm backend python -m app.migrate
docker compose up -d backend
docker compose ps
```

The migration adds the new columns and session table without deleting existing records. It can run repeatedly. Existing users must change their password on their next login. Older patient addresses can remain null; new patients require an address.

If the database has no manager account, run this command in your own terminal and enter your chosen credentials. Password input is hidden:

```bash
docker compose run --rm backend python -m app.bootstrap_manager
```

If the command says a manager already exists, use that account. It will not create a second initial manager. For later demos, use your current password rather than the original temporary password.

Open http://localhost:8000/docs. Expand a request, click Try it out, enter its body, and click Execute. At each step, show the response status and body. Use the example accounts below only as demonstration data. Choose unused email addresses on repeat runs.

## Explain the three stories

| Story | What to demonstrate |
| --- | --- |
| SXFT2-5 Basic Login | Valid email and password return a session token; incorrect credentials return 401. |
| SXFT2-6 Create Patient Account | Laboratory staff create patient records, optionally with linked patient credentials. |
| SXFT2-20 Secure Log In | Permissions, required password changes, session revocation, five-attempt lockout, and manager recovery. |

Presenter opening: We kept the existing FastAPI router and service structure. Login now creates a session, protected routes check permissions, and patient creation can save a profile and login together in one transaction.

<!-- pagebreak -->

## Demonstrate manager login and staff creation

1. Call POST /api/auth/login with your manager credentials. Email is the login identifier and matching ignores letter case.

```json
{"email": "manager@example.com", "password": "Temporary123!"}
```

Expect 200 with access_token, token_type set to bearer, expires_in set to 1800, and password_change_required. Copy the actual token. Click Authorize at the top of Swagger, paste only the token, and confirm. Swagger supplies the Bearer prefix.

2. If password_change_required is true, call POST /api/auth/change-password while authorized:

```json
{
  "current_password": "Temporary123!",
  "password": "ManagerUpdated123!"
}
```

Expect 204 with no body. This invalidates every session for the account. Log in with the new password, then replace the token in Authorize. New passwords need at least eight characters, non-whitespace text, and at most 72 UTF-8 bytes. They must differ from the current password.

3. Call GET /api/auth/me. Expect 200 with the current account ID, email, and role. Use this endpoint whenever you switch demonstration accounts to confirm whose token Swagger is using.

4. As the manager, call POST /api/staff/:

```json
{
  "name": "Alex Demo Technician",
  "date_of_birth": "1995-05-15",
  "phone_number": "520-555-0101",
  "user_account": {
    "email": "demo.tech@example.com",
    "password": "Temporary123!",
    "role": "technician"
  }
}
```

Expect 201 with the staff profile and nested login account. Save user_account.id for the later unlock demonstration. Staff IDs and account IDs are different. Accepted staff roles are manager, collector, technician, and cashier; patient and provider roles are rejected here.

5. Log in as the technician. Before changing the temporary password, GET /api/patients/ returns 403. Complete the password change to TechnicianUpdated123!, log in again, authorize the replacement token, and retry. Expect 200.

Explain: A valid password proves identity. The role check determines which functions that identity may use. The initial password change is required before protected laboratory functions become available.

<!-- pagebreak -->

## Demonstrate patient creation

With the technician token authorized, call POST /api/patients/:

```json
{
  "name": "Jordan Demo Patient",
  "date_of_birth": "1990-01-02",
  "address": "123 Example Street",
  "phone_number": "520-555-0100",
  "email": "jordan.demo@example.com",
  "insurance_provider": "Example Insurance",
  "insurance_policy": "POL-DEMO-123"
}
```

Expect 201 and a new patient ID. The response contains the address and insurance information. user_account is null because this request created a patient profile without login credentials. Call GET /api/patients/ to list records and GET /api/patients/{patient_id} with the returned ID to retrieve this patient.

Name, birth date, address, and phone number are required. Required text cannot be blank and birth dates cannot be in the future. Email and insurance fields remain optional to preserve the existing model behavior.

To create a patient with credentials, use the same full patient body, change the name and email for a second patient, and add this property at the top level:

```json
"user_account": {
  "email": "demo.patient@example.com",
  "password": "Temporary123!",
  "role": "patient"
}
```

Expect 201 with a nested user_account containing an ID, email, and patient role. The password and password hash are never returned. If the profile email is omitted, it is filled from the linked login email. Only the patient role is accepted for this nested account.

Demonstrate two failure cases while still authorized as laboratory staff:

1. Submit another patient with the same nested login email. Expect 409. List patients again and show that no partial patient was created.
2. Set address to an empty string or use a future birth date. Expect 422. Show the field validation message.

Explain: Patient records can exist without portal credentials. When credentials are requested, SQLAlchemy saves the profile and account in one transaction. A duplicate login causes the whole operation to fail instead of leaving a partial record. A profile email by itself is not a unique login account.

## Demonstrate a patient login

Log in as demo.patient@example.com. Complete its required password change, log in again, and authorize the new token. GET /api/auth/me succeeds. GET /api/patients/ returns 403 because patient users cannot list laboratory records. Patient and provider medical-record views are outside this implementation.

<!-- pagebreak -->

## Demonstrate lockout and recovery

Use the technician account for lockout and retain the manager credentials for recovery. Do not lock your only manager account during the demonstration.

1. Log in as the technician with its current password and save that token.
2. Call POST /api/auth/login five times with the technician email and an incorrect password. Each call returns 401. The fifth consecutive failure locks the account and invalidates its active sessions.
3. Try the correct password. It still returns 401. Authorize the saved technician token and call GET /api/auth/me; this also returns 401.
4. Log in as the manager using its current password and authorize the new manager token. Use GET /api/accounts/ if you need to find the technician account ID.
5. Call POST /api/accounts/{account_id}/unlock using the technician account ID. Expect 200. This resets the failure counter and revokes any remaining sessions.
6. Log in as the technician with the correct password. Expect 200 again. Unlocking does not change its password.

A successful login before the fifth failure resets the consecutive-failure count. Lockout has no automatic timeout. Unknown emails, wrong passwords, and locked accounts return the same login error message.

## Demonstrate logout and session lifetime

Authorize a valid token and call POST /api/auth/logout. Expect 204. Call GET /api/auth/me with the same token; expect 401. Swagger may still display the saved token, so clear it or replace it after logging in again.

Each token expires 30 minutes after login. Logout revokes only the current session. Password changes revoke all sessions for that account. The fifth failed login also revokes all sessions. The server stores only a SHA-256 digest of each random token; passwords use salted bcrypt hashes. These are opaque session tokens, not JWTs.

## Compare permissions

| Feature after initial password change | Manager | Other lab staff | Patient or provider |
| --- | --- | --- | --- |
| Identity and password functions | Yes | Yes | Yes |
| Create and retrieve patients | Yes | Yes | No |
| Administer staff and login accounts | Yes | No | No |
| Unlock an account | Yes | No | No |

Other laboratory staff means collector, technician, or cashier. Before the initial password change, users can only check their identity, change their password, or log out.

Explain: The same permission dependencies protect all requests to a router, so knowing an endpoint URL does not grant access to its records.

<!-- pagebreak -->

## Additional administration features

As a manager, use GET /api/staff/ and GET /api/staff/{staff_id} to inspect staff profiles. Use GET /api/accounts/ and GET /api/accounts/{account_id} to inspect login accounts. These existing routes now require manager authorization.

POST /api/accounts/ creates credentials without a linked profile. For example:

```json
{
  "email": "demo.provider@example.com",
  "password": "Temporary123!",
  "role": "provider"
}
```

Expect 201. Use /api/staff/ to create a staff profile with credentials, or /api/patients/ to create a patient profile with optional credentials. Login emails are trimmed and lowercased on creation. Duplicate checks recognize legacy mixed-case account emails as well.

## Configure lockout notifications

Use .env.example as a template for a local .env file. Configure SMTP_HOST, SMTP_PORT, SMTP_FROM and, if required by your server, SMTP_USER and SMTP_PASSWORD. The server must support STARTTLS. Do not commit the .env file. Recreate the backend after changing these settings:

```bash
docker compose up -d --force-recreate backend
docker compose logs --tail 100 backend
```

On the fifth failed login, the backend attempts one notification to all manager account emails. Missing configuration and delivery failures are logged; the account remains locked. Delivery is synchronous with no automatic retry. Only demonstrate actual email delivery after configuring a test mailbox.

## Verify the implementation

Run these commands in PowerShell from the repository root. If the virtual environment does not exist, first run python -m venv .venv.

```powershell
.\.venv\Scripts\python.exe -m pip install -r backend/requirements-dev.txt
$env:PYTHONPATH = "backend"
.\.venv\Scripts\python.exe -m pytest backend/tests -q
```

The implementation passed 31 tests using isolated SQLite databases and mocked SMTP. Docker startup, migration, Swagger HTTP 200, and the PostgreSQL connection were subsequently verified locally. Actual SMTP delivery and PostgreSQL concurrency behavior have not been verified.

If Docker reports that dockerDesktopLinuxEngine cannot be found, start Docker Desktop and wait until docker info returns a Server section, then rerun setup. If Swagger is unreachable, inspect docker compose ps and the backend logs. A 401 usually means credentials or the token are invalid; a 403 means permissions or the initial password-change requirement blocked the request. A 404 means a record was not found, 409 indicates a duplicate login, and 422 indicates invalid input.

The frontend, patient update or deletion, patient medical-record views, and transaction audit reporting are outside these changes. Deployed clients must use HTTPS for passwords and Bearer tokens.

<!-- pagebreak -->

## Brief code walkthrough

Paths below are relative to backend/app unless stated otherwise. We extended the existing structure rather than introducing a separate application architecture.

| File | What changed and why |
| --- | --- |
| main.py | Registers the authentication router alongside the existing routers. |
| routers/auth.py | Replaces the unfinished login stub with login, identity, password-change, and logout endpoints. |
| security.py | Extends bcrypt helpers with token validation and reusable role checks. |
| services/auth_service.py | New service for login, session creation, failure counting, password changes, and unlocking. |
| schemas.py | Defines request and response shapes; validates patient data, passwords, and linked patient roles. Response schemas omit hashes. |
| db/models.py | Adds patient address, the password-change flag, and the LoginSession table. |
| services/patient_service.py | Extends patient creation to optionally save linked credentials in the same transaction. |
| services/staff_service.py | Restricts staff roles and handles duplicate-account conflicts. |
| services/account_service.py | Adds case-insensitive duplicate email checks. |
| services/notification_service.py | New service that creates and sends manager lockout notifications. |
| migrate.py | New repeatable database upgrade command that preserves existing records. |
| bootstrap_manager.py | New command for creating the first manager without public manager registration. |
| backend/tests/test_auth_and_patients.py | Tests workflows, access restrictions, validation, lockout, session revocation, and migration behavior. |

Follow one patient request through the code: Swagger sends JSON; the security dependency checks the session and role; the schema validates input; the router calls patient_service; the service commits the database transaction; and the response schema returns approved fields.

Dependencies such as Depends(require_lab_staff) protect whole routers. SQLAlchemy models describe stored records and relationships; schemas describe what the API accepts and returns. The login service uses a PostgreSQL row lock to serialize attempts against an account so concurrent attempts do not overwrite the failure count.

Presenter closing: The backend supports the three stories with shared access controls and tested failure paths. We can demonstrate it through Swagger now, then connect a frontend to these same endpoints. The remaining environment checks are real SMTP delivery and PostgreSQL concurrency testing.
