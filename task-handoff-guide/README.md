# CLMS Task Overlap Handoff Guide

Prepared for the SFWE 403 project team by Brandon Sisco

This handoff maps the original access and patient stories to the final implementation on `final-demo-clinical-workflows`. It also traces the clinical order, reporting, and checkout workflows that use those accounts and patient records. For setup and automated checks, use the [submission README](../README.md). For role-by-role demo steps, open the [frontend guide](../frontend/docs/frontend-guide.md).

## Access and patient stories

| Jira story | What to demonstrate |
| --- | --- |
| SXFT2-5 Basic Login and SXFT2-20 Secure Log In | Sign in, complete the first-login change, and sign in again. Use the role-specific workspace and sign out to revoke the session. |
| SXFT2-6 Create Patient Account | In Patients, create a profile with the optional linked login. |
| SXFT2-14 Unique Password and SXFT2-28 Change Password | Replace the temporary password. The server rejects the current password as its own replacement. Password history and cross-account uniqueness are outside the implemented checks. |
| SXFT2-2 Update Patient Information and SXFT2-7 View Patient Information | Open a patient and edit a profile field. Sign back in and verify that the edit persisted. |
| SXFT2-23 Staff Accounts | Use Team & access as manager to create a staff profile and login. |
| SXFT2-16 Five Failed Login Attempts and SXFT2-46 Unlock Accounts | Use a disposable staff account to demonstrate lockout. A manager unlocks it by login account ID. SMTP delivery depends on configuration. |

## SXFT2 14 Unique Password

The first-login change is enforced. The implemented uniqueness check compares the replacement with the current password.

What overlaps: New accounts receive password_change_required = true. A user can authenticate with the temporary password but cannot use protected laboratory functions until replacing it. The new password must differ from the current password. Passwords need at least eight characters, non-whitespace text, and at most 72 UTF-8 bytes.

Where to look: backend/app/db/models.py defines UserAccount.password_change_required. backend/app/security.py defines require_roles(), which enforces the initial change. backend/app/schemas.py contains PasswordInput and PasswordChange. backend/app/services/auth_service.py contains change_password(). backend/app/migrate.py sets the new flag on existing accounts when adding the column.

Evidence: In backend/tests/test_auth_and_patients.py, see test_first_login_requires_new_password_and_revokes_sessions and test_reject_invalid_passwords.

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

## SXFT2 16 Account Lockout After Five Failed Login Attempts

Status: Done backend. The five-consecutive-failure rule, session revocation, and manager notification integration are implemented. Deployment verification remains for email delivery and concurrent requests in PostgreSQL.

How completed: auth_service.login() verifies the password and increments UserAccount.failed_login_attempts when an existing unlocked account receives an incorrect password. On the fifth failure, it revokes all sessions. Later logins are rejected even with the correct password. A successful login before the fifth failure resets the count. Lockout has no automatic timeout.

The login query uses with_for_update() to serialize attempts for the same account in PostgreSQL. Unknown emails, incorrect passwords, and locked accounts share the same 401 message. get_current_session() also checks the account failure count so locked accounts cannot use active tokens.

Where to look: backend/app/services/auth_service.py, login(); backend/app/security.py, MAX_LOGIN_ATTEMPTS and get_current_session(); backend/app/db/models.py, UserAccount.failed_login_attempts; backend/app/services/notification_service.py, notify_manager_lockout().

Evidence: In backend/tests/test_auth_and_patients.py, test_lockout_revokes_tokens_notifies_once_and_requires_manager checks the fifth failure, blocked correct credentials, revoked tokens, and notification invocation. test_success_resets_sequential_failures checks counter reset. test_lockout_email_uses_configured_smtp checks email construction and SMTP interaction with a mock.

## SXFT2 46 Unlock Accounts

Status: Done backend. Manager-only account recovery is implemented and tested.

How completed: POST /api/accounts/{account_id}/unlock requires a manager whose initial password change is complete. unlock_account() finds and locks the account row, resets failed_login_attempts to zero, removes any remaining sessions, and commits. It returns 200 with an account summary. A nonexistent ID returns 404. Unlocking does not change the password or clear an outstanding initial-password requirement.

Where to look: backend/app/routers/accounts.py exposes unlock_account() and applies require_manager to the router. backend/app/services/auth_service.py implements recovery. backend/app/security.py defines the manager dependency.

Evidence: test_lockout_revokes_tokens_notifies_once_and_requires_manager checks that anonymous users and cashiers cannot unlock, managers can unlock, old tokens remain invalid, and a fresh login succeeds afterward.

## SXFT2 7 View Patient Information

Status: Done backend for laboratory staff list and detail retrieval. The GET endpoints existed before our work; we secured them and expanded their response fields.

What overlaps: GET /api/patients/ lists patient records. GET /api/patients/{patient_id} retrieves one patient and returns 404 if missing. The router now requires an authenticated manager, collector, technician, or cashier who has completed the initial password change. Patient and provider roles cannot use these endpoints.

PatientSummary now includes address and insurance_policy alongside the existing patient fields. PatientOut can include the linked account ID, email, and role. It never returns password hashes. Legacy records may return a null address because the migration does not invent values.

Where to look: backend/app/routers/patients.py, list_patients() and get_patient(); backend/app/services/patient_service.py, list_patients() and get_patient(); backend/app/schemas.py, PatientSummary and PatientOut; backend/app/security.py, require_lab_staff.

Evidence: test_role_access_and_patient_creation exercises role restrictions, patient creation, and a detail read. test_anonymous_and_forged_tokens_denied covers anonymous and invalid-token access to the patient list. test_first_login_requires_new_password_and_revokes_sessions checks the list before and after the required password change.

## SXFT2 23 Staff Accounts

Status: Done backend for manager-controlled staff creation and retrieval. Creation, list, and detail functions already existed; our work added authorization and validation around them.

What overlaps: Only managers may access /api/staff/. POST /api/staff/ creates a staff profile and linked login, returning 201. The nested role must be manager, collector, technician, or cashier. Login email is normalized, and duplicate account emails return 409. A duplicate detected during commit rolls back the transaction. New credentials require an initial password change.

GET /api/staff/ and GET /api/staff/{staff_id} remain available to managers. POST /api/accounts/ creates credentials without a staff profile. bootstrap_manager.py provisions the first manager locally and refuses to run when a manager already exists.

Where to look: backend/app/routers/staff.py; backend/app/services/staff_service.py, create_staff(), list_staff(), get_staff(); backend/app/schemas.py, StaffAccountCreate and StaffOut; backend/app/services/account_service.py; backend/app/bootstrap_manager.py.

Evidence: test_only_manager_can_create_accounts_and_staff checks manager-only creation, role validation, and duplicate handling. test_legacy_mixed_case_email_cannot_be_duplicated checks older mixed-case addresses. test_role_access_and_patient_creation also checks staff-list permissions for all six roles.

## SXFT2 2 Update Patient Information

Laboratory staff can edit an existing profile from **Patients → Edit**. `savePatient()` in [forms.js](../frontend/public/js/forms.js) includes the patient ID in a PATCH request. The [patients router](../backend/app/routers/patients.py) validates the `PatientUpdate` payload and requires a laboratory staff role. [update_patient()](../backend/app/services/patient_service.py) changes only fields supplied, commits and refreshes the row. The browser reloads the directory after saving.

In [test_auth_and_patients.py](../backend/tests/test_auth_and_patients.py), `test_update_patient_information` and `test_update_patient_validation` cover persisted changes and rejected input. Patient profiles and manual test records have different IDs. Manager soft deletion applies to the test record.

## Clinical workflow handoff

1. A manager creates a physician and test definition. In [clinical.js](../frontend/public/js/clinical.js), `openPhysicianOrderForm()` sends patient, physician and test-definition IDs to [physician_orders.py](../backend/app/routers/physician_orders.py). The order response contains the run ID for each test.
2. A collector uses `openSampleCollection()` on that run. The [samples router](../backend/app/routers/samples.py) enforces the collector role. `openBarcodeIssuance()` requests a PNG by specimen ID. Download it while the dialog is open.
3. A manager starts the existing run. [lab_test_service.py](../backend/app/services/lab_test_service.py) checks stock and expiry and records consumption. Technicians and managers can then record the machine and result receipt. Laboratory staff can open the patient's linked specimens and visible manual records through `openPatientLabHistory()`.

The [frontend guide](../frontend/docs/frontend-guide.md#final-demonstration) follows these IDs through checkout. The [repository README](../README.md#implementation-limits) lists project requirements that are still open.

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
