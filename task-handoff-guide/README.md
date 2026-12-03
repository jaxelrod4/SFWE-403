# CLMS Task Overlap Handoff Guide

Prepared for the SFWE 403 project team by Brandon Sisco

Our work on SXFT2-5 Basic Login, SXFT2-6 Create Patient Account, and SXFT2-20 Secure Log In also implemented functionality covered by other team stories. This guide identifies what teammates can reuse, what was already present, and what remains to complete their tasks.

The implementation is on brandons-branch through commit 4dd2d08. Repository paths below are relative to the project root. The work follows the existing FastAPI routers, service functions, Pydantic schemas, and SQLAlchemy models.

## Status of the overlapping work

Done backend means the described API feature is implemented and relevant automated checks exist. It does not mean a Jira issue has been closed or that unspecified acceptance criteria have been met. The screenshots provided task titles, so each owner should compare their full story criteria before moving the issue to Done. A dedicated frontend is not included.

| Task | Status | Handoff to its owner |
| --- | --- | --- |
| SXFT2-14 Unique Password | Partial | Initial password replacement is implemented. Confirm the intended meaning of unique. |
| SXFT2-2 Update Patient Information | Not done | Add an update API and its tests using the existing patient structure. |
| SXFT2-7 View Patient Information | Done backend | Reuse existing list and detail APIs with the new access checks and response fields. |
| SXFT2-23 Staff Accounts | Done backend | Reuse manager-only creation and retrieval. Confirm any additional lifecycle requirements. |
| SXFT2-16 Five Failed Login Attempts | Done backend | Reuse lockout logic. Real SMTP delivery and PostgreSQL concurrency checks remain. |
| SXFT2-28 Change Password | Done backend | Reuse the authenticated password-change endpoint. |
| SXFT2-46 Unlock Accounts | Done backend | Reuse manager-only account recovery. |

## Before starting additional work

Review your local changes before switching branches. Fetch the repository and use brandons-branch, or the resulting main branch once the team has merged it. Run the migration before using the updated backend against an older database. The README contains full setup instructions.

Use http://localhost:8000/docs for verification. Log in through POST /api/auth/login, copy access_token into Swagger Authorize, and complete the initial password change if required. Log in again afterward and replace the token. New users cannot access protected functions until their temporary password is changed.

The implementation passed 31 automated tests. Docker startup, migration, Swagger availability, and the PostgreSQL connection were verified locally. SMTP delivery tests use a mock server, and SQLite tests do not verify PostgreSQL row locking.

<!-- pagebreak -->

## SXFT2 14 Unique Password

Status: Partial. The first-login password requirement is implemented. Broader meanings of password uniqueness require confirmation from the task owner.

What overlaps: New accounts receive password_change_required = true. A user can authenticate with the temporary password but cannot use protected laboratory functions until replacing it. The new password must differ from the current password. Passwords need at least eight characters, non-whitespace text, and at most 72 UTF-8 bytes.

Where to look: backend/app/db/models.py defines UserAccount.password_change_required. backend/app/security.py defines require_roles(), which enforces the initial change. backend/app/schemas.py contains PasswordInput and PasswordChange. backend/app/services/auth_service.py contains change_password(). backend/app/migrate.py sets the new flag on existing accounts when adding the column.

Evidence: In backend/tests/test_auth_and_patients.py, see test_first_login_requires_new_password_and_revokes_sessions and test_reject_invalid_passwords.

Owner next steps: Confirm whether unique means replacing the temporary password, preventing reuse of older passwords, or a different rule. The code only rejects reuse of the current password. It has no password history, cross-user uniqueness checks, or rules requiring specific character categories. If the story only requires the first-login replacement flow, its backend behavior is already available; demonstrate it and complete any required interface.

## SXFT2 28 Change Password

Status: Done backend. The authenticated password-change workflow is implemented and tested. It supports both first-login replacement and later changes.

How completed: POST /api/auth/change-password accepts the current password and the replacement. The service verifies the current password, rejects the same password, hashes the new value with bcrypt, clears the initial-change flag, and revokes all sessions for the account. A successful response is 204 with no body. The user then logs in again with the new password.

```json
{
  "current_password": "Temporary123!",
  "password": "UpdatedPassword123!"
}
```

Where to look: backend/app/routers/auth.py exposes change_password(); backend/app/services/auth_service.py implements it; backend/app/schemas.py defines PasswordChange; backend/app/security.py supplies password hashing and verification.

Evidence: test_first_login_requires_new_password_and_revokes_sessions checks an incorrect current password, rejection of the same password, a successful change, invalidation of the old token and password, and successful login with the replacement. test_reject_invalid_passwords covers the shared password-validation rules through account creation.

Owner next steps: Connect any required form to this endpoint and replace the stored token after reauthentication. Add tests for any extra acceptance criteria. Forgotten-password recovery, email reset links, and administrator password resets are not part of this feature.

<!-- pagebreak -->

## SXFT2 16 Account Lockout After Five Failed Login Attempts

Status: Done backend. The five-consecutive-failure rule, session revocation, and manager notification integration are implemented. Deployment verification remains for email delivery and concurrent requests in PostgreSQL.

How completed: auth_service.login() verifies the password and increments UserAccount.failed_login_attempts when an existing unlocked account receives an incorrect password. On the fifth failure, it revokes all sessions. Later logins are rejected even with the correct password. A successful login before the fifth failure resets the count. Lockout has no automatic timeout.

The login query uses with_for_update() to serialize attempts for the same account in PostgreSQL. Unknown emails, incorrect passwords, and locked accounts share the same 401 message. get_current_session() also checks the account failure count so locked accounts cannot use active tokens.

Where to look: backend/app/services/auth_service.py, login(); backend/app/security.py, MAX_LOGIN_ATTEMPTS and get_current_session(); backend/app/db/models.py, UserAccount.failed_login_attempts; backend/app/services/notification_service.py, notify_manager_lockout().

Evidence: In backend/tests/test_auth_and_patients.py, test_lockout_revokes_tokens_notifies_once_and_requires_manager checks the fifth failure, blocked correct credentials, revoked tokens, and notification invocation. test_success_resets_sequential_failures checks counter reset. test_lockout_email_uses_configured_smtp checks email construction and SMTP interaction with a mock.

Owner next steps: Configure SMTP_HOST, SMTP_PORT, SMTP_FROM and optional SMTP_USER and SMTP_PASSWORD in the local .env. Use a server supporting STARTTLS. Recreate the backend with docker compose up -d --force-recreate backend. Verify receipt in a test mailbox and run concurrent failed-login checks against PostgreSQL. Missing settings or delivery failures are logged; the account remains locked. Email has no automatic retry.

## SXFT2 46 Unlock Accounts

Status: Done backend. Manager-only account recovery is implemented and tested.

How completed: POST /api/accounts/{account_id}/unlock requires a manager whose initial password change is complete. unlock_account() finds and locks the account row, resets failed_login_attempts to zero, removes any remaining sessions, and commits. It returns 200 with an account summary. A nonexistent ID returns 404. Unlocking does not change the password or clear an outstanding initial-password requirement.

Where to look: backend/app/routers/accounts.py exposes unlock_account() and applies require_manager to the router. backend/app/services/auth_service.py implements recovery. backend/app/security.py defines the manager dependency.

Evidence: test_lockout_revokes_tokens_notifies_once_and_requires_manager checks that anonymous users and cashiers cannot unlock, managers can unlock, old tokens remain invalid, and a fresh login succeeds afterward.

Owner next steps: Connect any required manager interface to the existing endpoint. Use the login account ID, not the staff or patient record ID. The manager can find IDs through GET /api/accounts/. No duplicate unlock service is needed for this backend scope.

<!-- pagebreak -->

## SXFT2 7 View Patient Information

Status: Done backend for laboratory staff list and detail retrieval. The GET endpoints existed before our work; we secured them and expanded their response fields.

What overlaps: GET /api/patients/ lists patient records. GET /api/patients/{patient_id} retrieves one patient and returns 404 if missing. The router now requires an authenticated manager, collector, technician, or cashier who has completed the initial password change. Patient and provider roles cannot use these endpoints.

PatientSummary now includes address and insurance_policy alongside the existing patient fields. PatientOut can include the linked account ID, email, and role. It never returns password hashes. Legacy records may return a null address because the migration does not invent values.

Where to look: backend/app/routers/patients.py, list_patients() and get_patient(); backend/app/services/patient_service.py, list_patients() and get_patient(); backend/app/schemas.py, PatientSummary and PatientOut; backend/app/security.py, require_lab_staff.

Evidence: test_role_access_and_patient_creation exercises role restrictions, patient creation, and a detail read. test_anonymous_and_forged_tokens_denied covers anonymous and invalid-token access to the patient list. test_first_login_requires_new_password_and_revokes_sessions checks the list before and after the required password change.

Owner next steps: Build any required list or detail screen on these APIs. Verify the story's expected fields and audiences; patient access to their own medical records is not implemented. Add coverage for any required search, pagination, or viewing scenarios. Those features are not supplied by the current list endpoint.

## SXFT2 23 Staff Accounts

Status: Done backend for manager-controlled staff creation and retrieval. Creation, list, and detail functions already existed; our work added authorization and validation around them.

What overlaps: Only managers may access /api/staff/. POST /api/staff/ creates a staff profile and linked login, returning 201. The nested role must be manager, collector, technician, or cashier. Login email is normalized, and duplicate account emails return 409. A duplicate detected during commit rolls back the transaction. New credentials require an initial password change.

GET /api/staff/ and GET /api/staff/{staff_id} remain available to managers. POST /api/accounts/ creates credentials without a staff profile. bootstrap_manager.py provisions the first manager locally and refuses to run when a manager already exists.

Where to look: backend/app/routers/staff.py; backend/app/services/staff_service.py, create_staff(), list_staff(), get_staff(); backend/app/schemas.py, StaffAccountCreate and StaffOut; backend/app/services/account_service.py; backend/app/bootstrap_manager.py.

Evidence: test_only_manager_can_create_accounts_and_staff checks manager-only creation, role validation, and duplicate handling. test_legacy_mixed_case_email_cannot_be_duplicated checks older mixed-case addresses. test_role_access_and_patient_creation also checks staff-list permissions for all six roles.

Owner next steps: Reuse the creation and retrieval APIs for any required interface. Compare full acceptance criteria before closing. Staff editing, deletion, deactivation, and role changes are not implemented. The existence of a Staff Accounts title alone does not establish that those extra operations are required.

<!-- pagebreak -->

## SXFT2 2 Update Patient Information

Status: Not done. No PUT or PATCH endpoint, update service, or update-specific tests were added. Patient creation and viewing do not complete this story.

What can be reused: The Patient model already stores name, birth date, address, phone number, email, insurance_provider, and insurance_policy. The patient service already looks up records, the schemas contain validation patterns, and require_lab_staff restricts the router to laboratory personnel.

Where to start: backend/app/routers/patients.py for the endpoint; backend/app/services/patient_service.py for database updates; backend/app/schemas.py for a dedicated update request; backend/app/db/models.py for stored fields. Keep creation and update request shapes distinct so partial updates do not require every creation field.

Suggested completion sequence:

1. Confirm editable fields and whether the story expects a full replacement or partial changes. A PATCH /api/patients/{patient_id} endpoint is a reasonable partial-update design, but is not present today.
2. Define an update schema with intentional rules for omitted fields and explicit nulls. Reuse birth-date and blank-text validation. Do not allow required stored values to become invalid through a partial request.
3. Add a service that finds the patient, returns 404 when missing, applies permitted supplied fields, commits, and returns the updated patient. Avoid allowing patient updates to change login roles or password hashes through nested account data.
4. Protect the endpoint with the existing laboratory-staff dependency and return PatientOut. Add rollback handling where database constraints can fail.
5. Test successful updates, unchanged omitted fields, invalid input, missing patients, and denied anonymous, patient, and provider access. Connect the required edit form after the API works.

These are proposed next steps for the owner, not claims of completed functionality.

## Shared checks before closing tasks

All named tests are in backend/tests/test_auth_and_patients.py. Their fixtures in backend/tests/conftest.py create isolated SQLite databases and sample roles. To run the suite from PowerShell at the repository root:

```powershell
$env:PYTHONPATH = "backend"
.\.venv\Scripts\python.exe -m pytest backend/tests -q
```

Install backend/requirements-dev.txt into a local virtual environment first if needed. Keep tests for new behavior beside the existing cases, and use the shared role dependencies instead of duplicating access rules. Reuse bcrypt helpers for passwords and the existing session model for authentication.

For every task, compare the backend behavior above with the complete Jira acceptance criteria, demonstrate the relevant successful and denied requests, and finish any required frontend or deployment checks. Mark the Jira issue Done only when its full agreed scope is satisfied. This document marks code status; it does not change Jira statuses.

Suggested team message: Several access-management APIs are already available on brandons-branch. Please use this guide to find the services, endpoints, and tests for your story before building overlapping code. Password changes and unlocking are implemented; lockout also has email integration awaiting environment checks. Patient updates remain open, and Unique Password needs its intended uniqueness rule confirmed.

## SXFT2-32 Operational Reports

The report covers ConOps §6.5.4 for technicians and managers. Run the standard migration to create `operational_run_results` and `machine_maintenance` in existing installations.

| API | Purpose |
| --- | --- |
| `PUT /api/operations/runs/{run_id}/result` | Record the machine ID and result-received timestamp for a started run. Repeating the same receipt is safe. |
| `POST /api/operations/maintenance` | Log a machine ID, maintenance type, performed timestamp, and nonnegative downtime minutes. |
| `GET /api/operations/report?start=YYYY-MM-DD&end=YYYY-MM-DD` | Return aggregate turnaround and machine metrics plus maintenance history for inclusive UTC dates. |

The report uses the existing specimen-to-run link for collection time and the run's recorded start time for machine duration. Enter machine activity in the live frontend or Swagger. Write timestamps with a UTC offset. Section [Operational Reports](../frontend/docs/frontend-guide.md#operational-reports) walks through the demo. The code is in `backend/app/routers/operations.py`, `backend/app/services/operations_service.py`, and `backend/app/db/models.py`. Tests cover permissions, repeated receipts, a run without a linked specimen, date boundaries, and empty results.

## Sprint 5 reporting and audit handoff

| Story | Role and API | Data source |
| --- | --- | --- |
| SXFT2-39 Audit Log | Manager · `GET /api/reports/audit` | Committed write requests and rejected logins in `audit_events` |
| SXFT2-24 Financial Reports | Manager · `GET /api/reports/financial` | USD payments recorded by managers or cashiers through `PUT /api/reports/payments/{run_id}` |
| SXFT2-26 Inventory Reports | Manager · `GET /api/reports/inventory` | Receipts, manual removals, and test consumption |
| SXFT2-37 All Test Activity Logged | Laboratory staff · `GET /api/reports/test-activity` | Orders, runs, specimens, result receipts, and manual record audit events |

Supply all report requests with start and end dates in YYYY-MM-DD format. Dates are inclusive UTC dates. The standard migration creates the payment and audit tables. The [Sprint 5 report](../SPRINT-5-REPORT.md) explains the code, historical data limits, and demo sequence.

## Sprint 6 purchasing and point of sale

The checkout stories are SXFT2-13, SXFT2-15, SXFT2-18, and SXFT2-21. The standard migration creates `test_purchases` and `test_purchase_items`. The router provides `GET /api/purchases/runs/{run_id}` for lookup, `POST /api/purchases/` for signed simulated checkout, and `GET /api/purchases/{purchase_id}` for receipts. The checkout service saves every item and its parent purchase in one commit and associates the audit event with the purchase ID. The receipt ID can be used to reprint the same purchase.

Cash, debit, and credit are method labels. The existing financial reports keep using the external-payment ledger. See the [Sprint 6 POS code guide](../SPRINT-6-POS.md) for the story mapping, code walkthrough, and test scenarios.
