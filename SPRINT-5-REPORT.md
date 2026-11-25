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

1. As a manager, create a test definition and test run and note the run ID. For a complete trace, use a collector account in Swagger to create a specimen linked to that run.
2. Receive supplies, remove a quantity with a reason, then start the run to deduct its materials. Open **Inventory report** and check the three movement columns.
3. In **Operational Reports**, record the run's result receipt and log a maintenance event using the same machine ID. Generate the report for both events.
4. As a cashier or manager, record a test payment against the run. As a manager, confirm its amount and payment method in **Financial report**.
5. Open **Audit log** for the recorded actions. From **Test activity**, check the linked specimen, patient, machine, and timestamps. Use fictional records for the demo.

The financial report covers recorded test receipts. It has no source for refunds, expenses, insurer remittances, or payment processing. Inventory on hand and expiry reflect values at query time. The classroom workflow relies on staff-entered machine and payment data.
