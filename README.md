# Clinical Laboratory Management System

CLMS helps laboratory staff manage patient profiles and test records, track specimens and reagent stock, and review laboratory activity. A physician order creates a test run that staff can follow through specimen collection, barcode issuance, and result receipt. Staff can also record a simulated checkout, retrieve an itemized receipt, and review financial, inventory, operational, and audit reports.

Nginx serves the HTML, CSS, and JavaScript frontend and forwards API requests to FastAPI. The backend enforces role permissions and uses SQLAlchemy to store records in PostgreSQL.

The [submission source is on `main`](https://github.com/jaxelrod4/SFWE-403/tree/main). The [repository file guide](#repository-file-guide) covers the application source, build files, tests, and guides included in that branch.

[Build and run](#build-and-run) · [Verify the installation](#verify-the-installation) · [Example workflow](#example-workflow) · [Run the automated checks](#run-the-automated-checks) · [Team contributions](#team-contributions) · [AI attribution](#ai-attribution)

## Build and run

Use Git and Docker Desktop, or Docker Engine with the Compose v2 plugin. Start Docker and make sure host ports `3000`, `8000`, and `5432` are available. The first build downloads the base images and Python packages. Docker supplies Python, PostgreSQL, and Nginx.

**1. Clone the repository.** Use a GitHub account with read access. Clone the repository on `main`, then enter the directory containing `docker-compose.yml`.

~~~sh
git clone --branch main --single-branch https://github.com/jaxelrod4/SFWE-403.git
cd SFWE-403
~~~

**2. Build the application and prepare the database.** Run these commands at the repository root. The first command builds the backend and frontend images from their Dockerfiles. The database uses the PostgreSQL 16 Alpine image. Wait for `docker compose ps db` to show `healthy` before the migration.

~~~sh
docker compose build backend frontend
docker compose up -d db
docker compose ps db
docker compose run --rm backend python -m app.migrate
~~~

**3. Create the first manager on a fresh database.** The interactive prompt asks for an email and a temporary password, then asks you to confirm the password. Use at least eight characters and at most 72 UTF-8 bytes. On an existing database, use the existing manager account and skip this step.

~~~sh
docker compose run --rm backend python -m app.bootstrap_manager
~~~

**4. Start the web application.** Open the laboratory workspace, sign in with the manager account, change the temporary password when prompted, and sign in again. Managers can create staff accounts under **Team & access**. [Open the workspace](http://localhost:3000)

~~~sh
docker compose up -d backend frontend
docker compose ps
~~~

To stop the stack while keeping records, run `docker compose down`. To reopen it, run `docker compose up -d`. The named `db-data` volume holds the records. After changing the source, rebuild with `docker compose up -d --build`. Run the migration before starting a version with schema changes.

### Verify the installation

| Open | Expected result |
| --- | --- |
| [Laboratory workspace](http://localhost:3000) | The CLMS sign-in page opens. After the password change and second login, the manager sees the workspace. |
| [Database check through the frontend](http://localhost:3000/db-check) | `{"database":"connected"}` confirms a request passed through the web server and the API queried its database. |
| [FastAPI documentation](http://localhost:8000/docs) | Swagger UI lists the clinical, inventory, reporting, and purchase routes. |

If the page opens but the database check fails, run `docker compose ps` and `docker compose logs db backend frontend` from the repository root. **Explore sample workspace** uses temporary browser data. Use a live login to verify saved records and role permissions.

### Example workflow

1. As **manager**, create a fictional patient, register a physician under **Clinical workflow**, and create an inventory material measured in mL. Receive 20 mL and define a test that uses 2 mL.
2. Enter a **New physician order** with that patient, physician, and test definition. Copy the resulting **run ID**. As **collector**, attach a specimen to that same patient and run, then issue its barcode PNG once.
3. As **manager**, open and start the run in **Test runs**. **View usage** shows the 2 mL consumed. As **technician** or **manager**, record the result receipt for the run and log maintenance for the same machine under **Operational Reports**. Generate the report for the inclusive UTC dates containing both events.
4. As **cashier** or **manager**, look up the same run in **Point of sale**, enter a price, choose cash, debit, or credit, and confirm a fictional typed signature. Reopen the saved receipt by number. As **manager**, compare the receipt’s specimen and run with **Test activity** and its purchase ID with **Audit log**.

Checkout records a simulated purchase. **Financial report** totals payments entered separately through **Record test payment**. **Operational Reports** measures specimen collection to result receipt, run start to result receipt by machine, and logged maintenance downtime.

### Implementation limits

- Staff enter instrument result receipts manually. The automatic instrument-file reader is unfinished.
- The laboratory profile stores name, address, phone, and email. Owner, website, and working hours remain open. Patient test records store the result value, with units and reference ranges still open.
- Managers can soft-delete a patient’s test record. Patient-profile deletion remains open.
- The current API requires a manager for reagent availability and run start. The project description assigns the availability check and the test step that consumes inventory to specimen collectors.
- Checkout simulates tender types. The receipt can be reopened and sent to the browser’s print dialog. Physical printing and end-to-end delivery of lockout email depend on the local printer and SMTP configuration.

### Optional lockout email

To deliver lockout notices, copy `.env.example` to `.env` at the repository root and fill in `SMTP_HOST`, `SMTP_PORT`, and `SMTP_FROM`. Set `SMTP_USER` and `SMTP_PASSWORD` if the SMTP relay requires them. The relay must support STARTTLS. Run `docker compose up -d --force-recreate backend` to reload the settings. Account lockout itself works with the default empty email configuration.

## Run the automated checks

The backend tests create isolated SQLite databases. Use Python 3.12 for the commands below. Choose the block for your operating system and start at the repository root.

**Windows PowerShell**

~~~powershell
cd backend
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest -q
~~~

**macOS or Linux**

~~~sh
cd backend
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements-dev.txt
.venv/bin/python -m pytest -q
~~~

From the repository root, use Node.js with npm to check the browser scripts individually and in their shared scope, plus the Node development server. The expected last line is `All frontend syntax checks passed.`

~~~sh
npm --prefix frontend run check
~~~

The Python suite uses FastAPI's test client to exercise API behavior and persistence with isolated SQLite databases. The Node check verifies script syntax and the shared browser scope. Use the installation and example workflow checks above for the running stack and browser. Physical printing and SMTP delivery require local equipment and configuration.

<a name="run-a-local-demo-without-docker"></a>

### Run locally without Docker

This path runs the live API and browser interface with a local SQLite file. Use this setup for local development with a file-backed database. The Compose setup above uses PostgreSQL.

In the `backend` directory, use the virtual environment from the test instructions. Create the `tmp` directory once with `mkdir tmp`. Select the block for your terminal.

**Windows PowerShell**

~~~powershell
$env:DATABASE_URL = "sqlite:///./tmp/clms-demo.sqlite3"
.\.venv\Scripts\python.exe -m app.migrate
.\.venv\Scripts\python.exe -m app.bootstrap_manager
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
~~~

**macOS or Linux**

~~~sh
export DATABASE_URL=sqlite:///./tmp/clms-demo.sqlite3
.venv/bin/python -m app.migrate
.venv/bin/python -m app.bootstrap_manager
.venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
~~~

Leave the API running. In a second terminal at the repository root, run `npm --prefix frontend start` and open the same workspace and database-check URLs above. The Node server serves the static files and proxies requests to port 8000. Use the existing manager on later starts. Stop each process with Ctrl+C.

## Team contributions

All five team members have source-code commits in the history of `main`. These commits are examples of each member's work.

| Team member | Example source contribution |
| --- | --- |
| Brandon Sisco | [Authentication and patient account workflows](https://github.com/jaxelrod4/SFWE-403/commit/eda1a30), [frontend foundation](https://github.com/jaxelrod4/SFWE-403/commit/1ca5bfc), and [operational report calculations](https://github.com/jaxelrod4/SFWE-403/commit/11bddc5). |
| Julia Axelrod | [Manual physician test orders](https://github.com/jaxelrod4/SFWE-403/commit/afe425f) and [inventory removal and test material consumption](https://github.com/jaxelrod4/SFWE-403/commit/5e7df68). |
| Gavin Hernandez | [Reagent availability, expiry validation, and supply ordering](https://github.com/jaxelrod4/SFWE-403/commit/4961b70). |
| Jeriah Garcia | [Patient lab history](https://github.com/jaxelrod4/SFWE-403/commit/c55ece5) and [persistence and validation fixes](https://github.com/jaxelrod4/SFWE-403/commit/9280cff). |
| Griffith Wiele | [Specimen collection and barcode issuance](https://github.com/jaxelrod4/SFWE-403/commit/5001ea3) and [inventory expiry notifications](https://github.com/jaxelrod4/SFWE-403/commit/1ed0902). |

## AI attribution

The team used [OpenAI ChatGPT](https://chatgpt.com/) to draft and revise portions of the code and tests, including authentication, the browser interface, reporting and audit, and simulated checkout. Source comments identify files with known ChatGPT-assisted contributions. The Git history records the team's contributions to the repository.

## Project documents

| Document | Contents |
| --- | --- |
| [Final MVP 2 presentation](https://docs.google.com/presentation/d/1yG_rf1M-hGlStOncaxvmCUIOX4Gr2YFTFeeuJAEtPso/edit) | Final status review, requirement coverage, project metrics, risks, and the product demonstration. |
| [MVP 1 presentation](https://docs.google.com/presentation/d/1sFD-yKGiqr22k68nBrgqkmlRdnznZlW0ya5UODnRAo8/edit) | First-release review and recorded demonstration. |
| [Semester release plan](https://docs.google.com/document/d/1elGyO2bCb9kod126PnP7rMVunjc4Lg56BCcwBgMbuBs/edit) | Original release objectives, sprint scope, and schedule. |
| [Resource estimate](https://docs.google.com/document/d/1KUd7tKKZeZs7wN0rti-hZZtWEAeD02-C9XMwbDoG2PU/edit) | Original effort assumptions and person-month estimate. |
| [Risks and opportunities register](https://docs.google.com/document/d/1MlxDV7wjpbIMgdzFiHwcVxE87nU7_zIzNNdQIp0ca7M/edit) | Planning ratings, mitigation actions, and opportunities to save project time. |

## Repository file guide

For click-by-click instructions and role permissions, use the [frontend user and code guide](frontend/docs/frontend-guide.md). For story coverage and implementation details, use the [team handoff](task-handoff-guide/README.md), [reporting and audit guide](SPRINT-5-REPORT.md), and [checkout guide](SPRINT-6-POS.md). Each path in the inventory below opens the file on this branch.

### Build, configuration, and project documents

| File | What it contains |
| --- | --- |
| [README.md](README.md) | Project overview, build and startup instructions, verification steps, and this file index. |
| [docker-compose.yml](docker-compose.yml) | Defines the database, backend, and frontend services, build contexts, health dependency, ports, database volume, and instrument-output mount. |
| [.env.example](.env.example) | Optional SMTP settings read by Compose for manager lockout emails. |
| [.gitignore](.gitignore) | Excludes local environments, caches, generated files, editor settings, and the local environment file from Git. |
| [backend/Dockerfile](backend/Dockerfile) | Builds the Python 3.12 image, installs runtime dependencies, copies the application, and starts Uvicorn. |
| [backend/.dockerignore](backend/.dockerignore) | Empty Docker build-context exclusions file for the backend. |
| [backend/requirements.txt](backend/requirements.txt) | Runtime Python packages for FastAPI, Uvicorn, SQLAlchemy, PostgreSQL, password hashing, scheduling, and barcode images. |
| [backend/requirements-dev.txt](backend/requirements-dev.txt) | Includes the runtime requirements and adds HTTPX and pytest for the test suite. |
| [frontend/Dockerfile](frontend/Dockerfile) | Builds the Nginx image with the proxy configuration and the browser assets. |
| [frontend/.dockerignore](frontend/.dockerignore) | Empty Docker build-context exclusions file for the frontend. |
| [frontend/nginx.conf](frontend/nginx.conf) | Serves the workspace on port 80 and forwards API and database-check requests to the backend. |
| [frontend/package.json](frontend/package.json) | Defines the Node development-server and syntax-check npm commands. |
| [frontend/server.mjs](frontend/server.mjs) | Runs the local static web server and API proxy. PORT and CLMS_API_URL override the development defaults. |
| [frontend/check.mjs](frontend/check.mjs) | Parses each browser script and their combined scope, then checks the Node server syntax. |
| [frontend/README.md](frontend/README.md) | Frontend startup, development commands, and browser code overview. |
| [frontend/docs/frontend-guide.md](frontend/docs/frontend-guide.md) | Detailed user and code guide for the screens, buttons, request flow, reporting, checkout, and clinical workflow. |
| [frontend/docs/CLMS-Frontend-Guide.docx](frontend/docs/CLMS-Frontend-Guide.docx) | Word edition of the ten-screen frontend guide, including the order-to-checkout example and code walkthrough. |
| [task-handoff-guide/README.md](task-handoff-guide/README.md) | Maps overlapping Jira stories to code, checks, and handoff notes, including reporting and checkout. |
| [task-handoff-guide/CLMS-Team-Task-Handoff.docx](task-handoff-guide/CLMS-Team-Task-Handoff.docx) | Word edition of the team’s story and implementation handoff guide. |
| [SPRINT-5-REPORT.md](SPRINT-5-REPORT.md) | Connects the five reporting and audit stories to endpoints, browser controls, services, and tests. |
| [SPRINT-6-POS.md](SPRINT-6-POS.md) | Connects the four checkout stories to cart validation, signature capture, simulated payment methods, and receipts. |

### Application startup and data model

| File | What it contains |
| --- | --- |
| [__init__.py](backend/app/__init__.py) | Package marker for the FastAPI application. |
| [main.py](backend/app/main.py) | Registers the routers and audit dependency, creates missing tables, schedules expiry checks, and exposes the API and database health endpoints. |
| [migrate.py](backend/app/migrate.py) | Creates missing tables and updates older database schemas while preserving existing records. Run with python -m app.migrate. |
| [bootstrap_manager.py](backend/app/bootstrap_manager.py) | Interactive command that creates the first manager and checks whether one already exists. |
| [schemas.py](backend/app/schemas.py) | Shared Pydantic request and response models, including validation for accounts, patient data, inventory, tests, orders, and specimens. |
| [security.py](backend/app/security.py) | Hashes and verifies passwords, checks expiring bearer sessions, and supplies role requirements to routes. |
| [db/__init__.py](backend/app/db/__init__.py) | Package marker for the database layer. |
| [db/database.py](backend/app/db/database.py) | Reads DATABASE_URL, creates the SQLAlchemy engine and session factory, and provides each request with a database session. |
| [db/enums.py](backend/app/db/enums.py) | Declares the accepted user roles, notification types, and specimen types. |
| [db/models.py](backend/app/db/models.py) | Defines the relational tables, keys, and relationships for accounts, clinical records, inventory, operations, audits, payments, and purchases. |

### HTTP routes and services

Each router in `backend/app/routers` defines the HTTP interface. The corresponding module in `backend/app/services` implements the database operations and business rules.

| Workflow | Router and responsibility | Service and responsibility |
| --- | --- | --- |
| Accounts | [accounts.py](backend/app/routers/accounts.py) — Manager endpoints for creating, viewing, listing, and unlocking accounts. | [account_service.py](backend/app/services/account_service.py) — Creates accounts and retrieves them with their linked profiles and notifications. |
| Authentication | [auth.py](backend/app/routers/auth.py) — Login, current account, password change, and logout. | [auth_service.py](backend/app/services/auth_service.py) — Verifies credentials, issues sessions, tracks failed attempts, and handles password changes and unlocks. |
| Staff | [staff.py](backend/app/routers/staff.py) — Manager endpoints for creating and retrieving laboratory staff. | [staff_service.py](backend/app/services/staff_service.py) — Links staff profiles to login accounts and reads staff details. |
| Patients | [patients.py](backend/app/routers/patients.py) — Creates, lists, and updates patient profiles and returns laboratory history. | [patient_service.py](backend/app/services/patient_service.py) — Stores patient details and optional logins and assembles history scoped to one patient. |
| Patient test records | [patient_records.py](backend/app/routers/patient_records.py) — Adds, lists, retrieves, edits, and soft-deletes test records. | [patient_record_service.py](backend/app/services/patient_record_service.py) — Validates patient links, lists active records, records changes, and marks deleted test records. |
| Physicians | [physician.py](backend/app/routers/physician.py) — Registers physicians and exposes the physician directory. | [physician_service.py](backend/app/services/physician_service.py) — Creates physician records and lists directory entries. |
| Physician orders | [physician_orders.py](backend/app/routers/physician_orders.py) — Accepts and retrieves telephone orders by order or patient. | [physician_order_service.py](backend/app/services/physician_order_service.py) — Saves the order and creates one linked pending run per ordered test definition. |
| Specimens and barcodes | [samples.py](backend/app/routers/samples.py) — Collector endpoints to register a specimen and issue its PNG label. | [sample_service.py](backend/app/services/sample_service.py) — Links a specimen to its patient and run, assigns a barcode, and enforces one-time image issuance. |
| Laboratory profile | [laboratory.py](backend/app/routers/laboratory.py) — Creates, views, and updates the laboratory profile. | [laboratory_service.py](backend/app/services/laboratory_service.py) — Stores one laboratory profile and rejects duplicate creation. |
| Inventory | [inventory.py](backend/app/routers/inventory.py) — Handles material creation, receipts, removals, availability, removal history, and supply orders. | [inventory_service.py](backend/app/services/inventory_service.py) — Updates stock, records movements, places supply orders, and triggers low-stock and expiry notifications. |
| Tests and reagent use | [lab_tests.py](backend/app/routers/lab_tests.py) — Creates and lists assay definitions, creates, lists, and starts runs, and retrieves run details and usage. | [lab_test_service.py](backend/app/services/lab_test_service.py) — Checks material quantities and expiry, consumes supplies on start, and records usage against the run. |
| Operational reports | [operations.py](backend/app/routers/operations.py) — Accepts result receipts and maintenance events and takes an inclusive date range for the report. | [operations_service.py](backend/app/services/operations_service.py) — Joins result times to runs and specimens, calculates turnaround and machine averages, and totals maintenance downtime. |
| Financial, inventory, and audit reports | [reporting.py](backend/app/routers/reporting.py) — Records test payments and exposes financial, inventory, transaction audit, and test activity views. | [reporting_service.py](backend/app/services/reporting_service.py) — Aggregates payments and stock movements, pages through audit events, and traces clinical activity by date. |
| Point of sale | [purchases.py](backend/app/routers/purchases.py) — Validates a signed cart, looks up a run for checkout, and returns receipts to authorized staff. | [purchase_service.py](backend/app/services/purchase_service.py) — Saves purchase lines and tender type, handles repeated checkout requests, and reconstructs itemized receipts. |
| Notifications | [notifications.py](backend/app/routers/notifications.py) — Empty placeholder for a separate notification router. The current UI reads notifications through the account endpoint. | [notification_service.py](backend/app/services/notification_service.py) — Creates and retrieves saved notifications, tracks read state, and sends configured lockout emails. |

### Shared backend modules

| File | What it contains |
| --- | --- |
| [routers/__init__.py](backend/app/routers/__init__.py) | Package marker for the HTTP routers. |
| [services/__init__.py](backend/app/services/__init__.py) | Package marker for the service layer. |
| [services/audit_service.py](backend/app/services/audit_service.py) | Stages audit details for write requests and adds the event when the database transaction commits. |
| [services/instrument_reader.py](backend/app/services/instrument_reader.py) | Empty placeholder for future automated instrument-file ingestion. |

### Browser interface

| File | What it contains |
| --- | --- |
| [index.html](frontend/public/index.html) | Entry page with the application, dialog, and notice containers. Loads the stylesheet and the browser scripts in dependency order. |
| [styles.css](frontend/public/styles.css) | Layout, typography, navigation, forms, dialogs, responsive views, and receipt print styles. |
| [app.js](frontend/public/app.js) | Starts the workspace and dispatches navigation, login, and other user actions to the relevant screen or form. |
| [js/state.js](frontend/public/js/state.js) | Holds session and screen state, cached records, and helpers that control which screens a role can open. |
| [js/api.js](frontend/public/js/api.js) | Sends authenticated HTTP requests, handles errors and PNG responses, refreshes data, and redacts the request history. |
| [js/pages.js](frontend/public/js/pages.js) | Renders the sign-in screen, navigation, and the main workspace views. |
| [js/forms.js](frontend/public/js/forms.js) | Builds and submits patient, inventory, staff, password, assay, and run forms and displays request history. |
| [js/clinical.js](frontend/public/js/clinical.js) | Connects the physician directory, orders, specimen collection, barcode download, patient history, and laboratory profile to the API. |
| [js/release-features.js](frontend/public/js/release-features.js) | Implements patient test-record forms, supply orders, notifications, operational result and maintenance entry, and the operational report view. |
| [js/reporting.js](frontend/public/js/reporting.js) | Displays the financial, inventory, audit, and test activity reports and provides the test payment form. |
| [js/purchases.js](frontend/public/js/purchases.js) | Manages the simulated cart, run lookups, typed signature, receipt lookup, and printing. |
| [js/helpers.js](frontend/public/js/helpers.js) | Shared form controls, dialogs, table rendering, escaping, and formatting functions. |
| [js/icons.js](frontend/public/js/icons.js) | Defines the inline SVG icons used by navigation and controls. |
| [js/sample-data.js](frontend/public/js/sample-data.js) | Supplies in-memory example records and simulated responses for the optional sample workspace. |

### Backend tests

| File | What it contains |
| --- | --- |
| [conftest.py](backend/tests/conftest.py) | Sets up isolated SQLite sessions, fictional accounts for all six roles, the FastAPI test client, and sign-in helpers. |
| [test_auth_and_patients.py](backend/tests/test_auth_and_patients.py) | Tests sessions, password changes, lockout and recovery, account permissions, patient data validation, and migrations. |
| [test_inventory_release.py](backend/tests/test_inventory_release.py) | Tests receiving versus ordering, expiry and stock thresholds, notifications, manager permissions, and inventory migration. |
| [test_laboratory.py](backend/tests/test_laboratory.py) | Tests creation, retrieval, validation, and update of the laboratory profile and its access rules. |
| [test_operational_reports.py](backend/tests/test_operational_reports.py) | Checks report roles and date validation, specimen turnaround, machine run averages, and maintenance downtime. |
| [test_patient_lab_history.py](backend/tests/test_patient_lab_history.py) | Checks linked and unlinked specimens, test history, deleted record filtering, role restrictions, and separation between patients. |
| [test_patient_records.py](backend/tests/test_patient_records.py) | Tests creation, lookup, updates, soft deletion, and permissions for patient test records. |
| [test_purchases.py](backend/tests/test_purchases.py) | Tests signed multi-item checkout, simulated payment methods, receipt access, repeat requests, audit entries, and invalid cart handling. |
| [test_sprint5_reports.py](backend/tests/test_sprint5_reports.py) | Checks payment totals, stock movement, persistent audit entries, and test activity linking specimens, machines, and record edits. |
