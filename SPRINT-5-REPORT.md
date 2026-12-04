# Sprint 5 Reporting and Audit

The Clinical Laboratory Management System now includes Operational Reports, Financial Reports, Inventory Reports, a transaction audit log, and a test activity view. The live demo exposes them through **Operational Reports** and **Reports & audit**. Run the standard database migration from the [README](README.md) before using the updated backend.

## Features

| Jira story | Where to find it | What it does |
| --- | --- | --- |
| SXFT2-32 Operational Reports | Technician or manager → Operational Reports | Records a machine ID and result receipt time for a started run. Measures collection-to-receipt turnaround for linked specimens and start-to-receipt duration by machine. Records calibration, preventive maintenance, repair, and downtime. |
| SXFT2-39 Audit Log | Manager → Reports & audit → Audit log | Shows the time, action, account ID when known, route, and resource ID when available. Records committed API writes such as successful logins, logouts, inventory changes, and payments. Also records rejected login attempts. Audit entries omit credentials, request bodies, and patient result values. |
| SXFT2-24 Financial Reports | Manager → Reports & audit → Financial report | Shows count, gross USD receipts, average payment, and a breakdown for cash, debit, and credit. A cashier or manager records each completed payment against a test run. The entry records an external payment and stores no card data. One payment per run is supported. |
| SXFT2-26 Inventory Reports | Manager → Reports & audit → Inventory report | Shows supplies received, manual removals, test consumption, and net recorded movement by material. Displays current on-hand quantity and expiry alongside the period totals. Receipts are recorded from this release onward. Earlier removals and consumption remain available. |
| SXFT2-37 All Test Activity Logged | Laboratory staff → Reports & audit → Test activity | Shows a run's test, specimen number, collector, patient name, collection and run times, machine, and receipt time when available. Lists unlinked specimens and shows timestamped create, edit, and soft-delete events for manually entered patient test records. |

All report periods use inclusive UTC dates. Test activity includes a run if its recorded creation, collection, start, or result receipt falls in the period, then shows the known timestamps for that run. Older runs with no recorded activity timestamp only appear after a trackable event. Manual record activity, audit entries, and supply receipt history begin when this release is installed. Manual record events show the current test label associated with the record, plus the original action, time, and account ID.

## Code changes

| Location | Responsibility |
| --- | --- |
| `backend/app/db/models.py` | Adds result-receipt, maintenance, audit, and payment tables. Standard migration creates the tables without replacing existing records. |
| `backend/app/routers/operations.py`, `services/operations_service.py` | Validates operational events and calculates turnaround and machine metrics. |
| `backend/app/routers/reporting.py`, `services/reporting_service.py` | Enforces report roles, parses UTC periods, records payments, aggregates financial and inventory data, and retrieves audit and test activity. Paths under `services/` are relative to `backend/app/`. |
| `backend/app/services/audit_service.py`, `main.py`, `security.py` | Stages audit metadata in the request database session and writes it at commit with the underlying change. Authentication identifies the acting account. |
| `backend/app/services/` and `routers/inventory.py` | Records supply receipts with stock updates and associates new test runs, orders, specimens, and manual records with audit entries. |
| `frontend/public/js/reporting.js`, `release-features.js`, `pages.js`, `state.js`, `api.js`, `app.js` | Adds live reporting navigation, payment entry, date filters, report tables, audit pagination, and redaction of test activity from the browser request inspector. The JavaScript files are under `frontend/public/js/` except `app.js`, which is directly under `frontend/public/`. |
| `backend/tests/test_operational_reports.py`, `test_sprint5_reports.py` | Tests permissions, date ranges, payment replay, audit entries, inventory calculations, and specimen-to-machine traceability. |

## Demo sequence

1. As manager, create a patient, physician and test definition. Submit a **New physician order** under **Clinical workflow** and note the generated run ID. As collector, use **Collect specimen** with that patient and run, then **Issue barcode** with the specimen ID.
2. Receive supplies, remove a quantity with a reason, then open and start the existing run as manager to deduct its materials. Open **Inventory report** and check the three movement columns.
3. In **Operational Reports**, record the run's result receipt and log a maintenance event using the same machine ID. Generate the report for both events.
4. As a cashier or manager, record a test payment against the run. As a manager, confirm its amount and payment method in **Financial report**.
5. Open **Audit log** for the recorded actions. From **Test activity**, check the linked specimen, patient, machine, and timestamps. Use fictional records for the demo.

The financial report covers recorded test receipts. It has no source for refunds, expenses, insurer remittances, or payment processing. Inventory on hand and expiry reflect values at query time. The classroom workflow relies on staff-entered machine and payment data.

## How the code runs

```mermaid
sequenceDiagram
    participant UI as Browser
    participant API as FastAPI router
    participant S as Python service
    participant DB as PostgreSQL
    UI->>API: Send form values or report dates
    API->>API: Validate input and check account role
    API->>S: Call service with the database session
    S->>DB: Query data or commit changes
    DB-->>S: Return records or totals
    S-->>API: Return response data
    API-->>UI: Return JSON or a success status
    UI->>UI: Render the result or show a message
```

The browser loads the JavaScript listed in [`index.html`](frontend/public/index.html). [`pages.js`](frontend/public/js/pages.js) picks the screen to render. [`state.js`](frontend/public/js/state.js) uses `canAccess()` to decide which pages the signed-in role can open. In [`app.js`](frontend/public/app.js), `handleButtonClick()` reads the clicked button's `data-action` and passes it to `handleAction()`. Each dialog registers its own submit callback with `showDialog()`. `handleDialogForm()` runs that callback, temporarily disables the submit button, and shows validation errors in the form.

[`sendRequest()`](frontend/public/js/api.js) sends JSON for writes and puts the session token in the authorization header for live requests. FastAPI registers the routers in [`main.py`](backend/app/main.py). The router parses the input, applies the role dependency from [`security.py`](backend/app/security.py), and hands the shared database session to the service. The role check runs on the server even if someone calls the endpoint directly. The services query SQLAlchemy models in [`models.py`](backend/app/db/models.py). The normal [migration](backend/app/migrate.py) creates the new tables.

### Financial Reports and payment entry

1. In [`reporting.js`](frontend/public/js/reporting.js), `openTestPaymentForm()` collects the run ID, amount, payment method, and local time. Its submit callback converts the time to an ISO timestamp and sends `PUT /api/reports/payments/{run_id}`.
2. In [`routers/reporting.py`](backend/app/routers/reporting.py), `PaymentEntry` validates a positive decimal amount with up to two decimal places, one of the three supported methods, and a timestamp with an offset. The endpoint requires a cashier or manager.
3. In [`reporting_service.py`](backend/app/services/reporting_service.py), `record_payment()` locks the existing run row, checks that the payment time is in the past or present, and looks for a saved `TestPayment` with that run ID. The database allows one payment per run. Repeating the same entry succeeds without adding a row. Submitting conflicting details returns HTTP 409.
4. For a manager's report, `openReportingPeriod("financial")` passes the date inputs to `loadReportingView()`. The router calls `financial_report()`, which groups saved payments by method and calculates the count, gross receipts, and average. The browser displays those values in a summary and table.

For example, a $40 cash payment and a $60 debit payment on separate runs produce two payments, $100 in gross receipts, a $50 average, and one row per method. The period uses the payment time entered by staff.

### Inventory Reports

1. Receiving material calls `receive_supplies()` in [`inventory_service.py`](backend/app/services/inventory_service.py). This updates the quantity and saves a `received` transaction in the same commit. `remove_inventory()` already saves a `removed` transaction with the reason. `start_run()` in [`lab_test_service.py`](backend/app/services/lab_test_service.py) saves `LabTestConsumption` rows for the items used.
2. The manager runs `GET /api/reports/inventory` from the date dialog. `inventory_report()` groups dated warehouse transactions by material and transaction type, then groups run consumption separately. It combines these totals with the current material record.
3. The browser shows `received − removed − consumed` as **Net recorded**. For example, 20 mL received, 3 mL removed, and 2 mL consumed give 15 mL of net movement. If 10 mL was already on hand, the current quantity is 25 mL. Current expiry also comes from the material record at query time.

### Audit Log

1. For write requests, `prepare_audit()` in [`audit_service.py`](backend/app/services/audit_service.py) stages an action name, HTTP method, route pattern, and numeric resource ID when available in `db.info`. `get_current_session()` adds the authenticated account ID. During login, `identify_login()` sets the action to `login` or `login_rejected` and stores the account ID when the authentication code identified it.
2. A new record may receive its ID only after `db.flush()`. For example, specimen creation calls `identify_resource()` after flushing the specimen and before committing. The SQLAlchemy `before_commit` listener `save_audit_event()` adds the `AuditEvent` to the same database transaction. If the transaction rolls back, its event rolls back too. Rejected logins deliberately commit their audit event before returning HTTP 401.
3. `audit_report()` orders events newest first and queries one more row than requested to determine whether another page exists. `loadReportingView()` displays the current page. The page buttons pass the original dates and a new offset to the same function.

For example, receiving material 7 records the `receive_supplies` action, the manager's account ID, the route pattern `/api/inventory/{item_id}/receive`, and resource ID 7. The stored event omits the request body.

### Test Activity

`test_activity()` in [`reporting_service.py`](backend/app/services/reporting_service.py) starts from `LabTestRun`. It joins `LabTestDefinition` for the test name, `Sample` for the barcode and collection time, the sample or physician order for the patient, and `OperationalRunResult` for the machine and receipt time. The collector name comes from the staff profile when available, with the account email as a fallback. Outer joins let pending or partially documented runs appear with blank fields.

A run qualifies if its recorded creation, collection, start, or result receipt falls within the selected period. A second query adds specimens that have no run. A third query joins manual record audit events to the patient test records, including soft-deleted records, so the screen can show create, edit, and delete events. `loadReportingView()` sends the run and record data to separate tables. The request inspector stores a placeholder for successful test activity responses because the report contains patient names.

### Operational Reports

[`release-features.js`](frontend/public/js/release-features.js) supplies `openResultReceiptForm()`, `openMachineMaintenanceForm()`, and `openOperationalReport()`. The first two send writes to [`routers/operations.py`](backend/app/routers/operations.py). [`operations_service.py`](backend/app/services/operations_service.py) verifies that the run was started and that the receipt falls between its start and the current time. Maintenance entries save a machine ID, event type, performed time, and downtime. The router trims and uppercases the machine ID so the same machine groups together across events.

`generate_report()` reads dated receipts and maintenance events. `minutes_between()` converts timestamp differences to minutes. For each completed run, the machine duration is **receipt time minus run start**. When a valid specimen collection timestamp is available, turnaround is **receipt time minus collection**. `average()` returns an empty value when there are no measurements. `showOperationalReport()` renders the averages, run counts, and maintenance history.

For a specimen collected at 09:00, started at 09:10, and received at 09:40, the report shows 40 minutes of specimen turnaround and 30 minutes of machine duration. Another completed run without a specimen still counts toward its machine's completion count and average run duration.

### Date filtering and checks

For the four additional reports, `utc_period()` converts the start date to midnight UTC and the end date to midnight UTC on the following day. `in_period()` applies an inclusive lower bound and exclusive upper bound, which includes the entire selected end date. Operational Reports uses the same boundaries inside its own `generate_report()`.

The [Sprint 5 tests](backend/tests/test_sprint5_reports.py) show concrete request and response examples for payments, audit pagination, inventory movement, and specimen tracing. The [Operational Reports tests](backend/tests/test_operational_reports.py) cover repeated result receipts, dates, roles, and the difference between completed runs and measured specimen turnarounds.

## Sprint 6 point of sale

The [Sprint 6 POS code guide](SPRINT-6-POS.md) describes signed checkout and printable receipts. Simulated POS purchases have their own records and appear in the audit log. Sprint 5 Financial Reports continue to summarize the existing external-payment ledger.
