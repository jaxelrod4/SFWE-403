# CLMS Frontend User and Code Guide

Prepared for Brandon Sisco and the SFWE 403 project team.

Use this guide to run the ten-screen workspace and follow a browser action into the API and database. The [Word edition](CLMS-Frontend-Guide.docx) covers the same workflows.

## Start the workspace

Follow the [build and first-login instructions](../../README.md#build-and-run) on the final project branch. They cover Docker Compose, the schema migration, and the first manager account. Open [the workspace](http://localhost:3000), change the temporary password, and sign in again. Create role-specific staff accounts under **Team & access** and complete their first-login password changes before a multi-role demo. For a local rehearsal without Docker, use the [SQLite setup](../../README.md#run-a-local-demo-without-docker).

Open [the database check](http://localhost:3000/db-check) to verify that the frontend can reach the API and its database. Swagger is at [API documentation](http://localhost:8000/docs).

## Live login, sample mode, and roles

Use a live manager login for the main demonstration. Explore sample workspace is
only for rehearsal: it simulates requests in browser memory, never writes to the
real database, and resets when you leave or reload it. It does not reproduce every
validation/authentication rule or run the backend expiry scheduler.

| Live account | Screens and actions |
| --- | --- |
| Manager | All ten screens. Manages inventory, test definitions and run starts, accounts, laboratory profile and physicians. Can enter orders, run all reports, record an external payment, and use checkout. |
| Collector | Patients, Patient records, physician directory and orders, patient history, test activity, and checkout. Only collectors can register a specimen and issue its barcode. |
| Technician | Patients, Patient records, physician directory and orders, patient history, test activity, checkout, and Operational Reports for result receipts and maintenance. |
| Cashier | Patients, Patient records, patient history, test activity, external payment entry, and checkout. |
| Patient or provider | Overview, password change, and sign-out. |

All roles have Overview and personal session controls. The live clinical, operational reporting, reporting and audit, and point-of-sale screens are unavailable in the sample workspace.

## Overview

Show the API connected badge, signed-in role, and loaded patient/inventory/staff
counts. The refresh icon reloads data. Test-run counts describe this browser
session, not every run in the database. Inventory bars show quantities with units;
they are not stock-health scores.

## Patients: the person's profile

1. Click Patients, then New patient.
2. Enter a name, past birth date, address, and phone number. Email and insurance
   information are optional. Click Create patient and keep the returned patient ID.
3. Click View to inspect details. Click Edit patient or the row's Edit button,
   change the phone number, and click Update patient.
4. Optionally select Create a patient login too while creating a profile. Enter
   its login email and temporary password. The backend creates both together.

Creating uses `POST /api/patients/`. The directory uses `GET /api/patients/`.
Viewing and updating use `GET` and `PATCH /api/patients/{patient_id}`. A profile
email by itself does not create login credentials. A future birth date returns a
validation error. A duplicate linked login returns a conflict without leaving a
partially created profile. Search filters records already loaded in the browser.

Code: `public/app.js` dispatches the action; `public/js/forms.js` contains
`openPatientForm()` and `savePatient()`; `public/js/pages.js` builds patient rows.
Backend: `backend/app/routers/patients.py` and `services/patient_service.py`.
Frontend code paths below are relative to `frontend/`; backend paths start at
the repository root.

## Patient records: test information linked to a patient

Patient profiles and patient test records are separate. The profile describes
the person; a test record contains its patient ID, test type/date, result, and status.

1. Click Patient records, then New test record.
2. Enter an existing patient ID, test type `Demo CBC`, today's date, and status
   `Pending`. Click Create record and note its returned record ID.
3. Click View / edit. Enter `Demo result recorded`, set status to `Complete`, and
   click Update record. Show the changed row.
4. As a manager, select a disposable record, click Delete record, and confirm
   Delete test record. The row disappears.
5. Enter that record ID in Open a record and click Open record. It returns 404.
   Go to Patients to show that the patient's profile remains.

| Action | Endpoint | Success |
| --- | --- | --- |
| Create test record | `POST /api/patient-records/` | 201 |
| Open by ID | `GET /api/patient-records/{record_id}` | 200 |
| Save edits | `PATCH /api/patient-records/{record_id}` | 200 |
| Manager soft deletion | `DELETE /api/patient-records/{record_id}` | 204, no body |

Soft deletion sets `is_deleted` and `deleted_at`, retaining the database row while
hiding it from normal GET/PATCH requests. There is no restore control. Other lab
staff can create/read/edit, but cannot delete these records. There is no patient
profile deletion endpoint.

The table remembers records created or opened in this browser session. Reloading
clears that list, not the live database records. Use a known ID to reopen one.
Refresh data rechecks known IDs; there is no list-all test-record endpoint.

Code: `public/js/release-features.js` contains `getPatientRecordsHtml()`,
`openPatientRecordForm()`, `rememberPatientRecord()`, and
`openDeletePatientRecord()`. `public/app.js` handles the actions and lookup form.
Backend: `backend/app/routers/patient_records.py`,
`backend/app/services/patient_record_service.py`, and the PatientRecord schemas
and model in `backend/app/schemas.py` and `backend/app/db/models.py`.

## Inventory: create, receive, remove, and inspect history

1. As a manager, click Inventory, then New material.
2. Enter `Demo reagent`, unit `mL`, Maximum stock quantity `100`, and an expiration
   date more than 30 days in the future. Create material starts its quantity at zero.
3. Click Receive, enter `20`, and click Receive supplies. Leave the optional
   replacement expiration date blank to preserve its existing date.
4. Click Remove, enter `2`, and enter reason `Damaged packaging`. Click Remove
   quantity. Stock becomes 18 mL.
5. Click History. Show the removal's quantity, reason, manager ID, and date.
6. Optionally try removing more than the available amount. The backend rejects it
   without changing the quantity. Close or correct the form.

| Action | Endpoint |
| --- | --- |
| Create material / load directory | `POST` / `GET /api/inventory/` |
| Receive supplies | `POST /api/inventory/{item_id}/receive` |
| Remove quantities | `POST /api/inventory/{item_id}/remove` |
| Removal history | `GET /api/inventory/{item_id}/transactions` |
| Stock/expiry availability | `GET /api/inventory/availability` |

Maximum stock quantity sends the required positive integer `max_quantity`. It sets
the reference for the 20% low-stock threshold, not an enforced capacity limit.
Create/receive support an optional expiry date. Each item has one date, rather
than separate dates for delivery lots.

**History** shows manual removals and their reasons. Receiving stock writes a receipt transaction, which appears in **Reports & audit → Inventory report**. Starting a run writes consumption rows shown in **View usage** and counted in that report.

Availability labels come from the backend. A material needs positive stock and
an expiry date that is not earlier than today to be available. No expiry date is
also allowed. A date equal to today is not expired under the current rule.

To dispose of expired supplies, Remove the available quantity with a reason such
as `Expired supplies`. This reduces quantity to zero but keeps the material in
the directory. There is no archive/delete-material control.

Code: `public/js/forms.js`, `openMaterialForm()`, `saveMaterial()`,
`openInventoryForm()`, and `openRecordDetails()`; `public/js/pages.js`,
`getInventoryHtml()`; `public/js/release-features.js`, `renderAvailability()`;
`public/js/api.js`, `refreshPageData()`. Backend:
`backend/app/routers/inventory.py` and `backend/app/services/inventory_service.py`.

### Supply orders

1. Click Order supplies on the Demo reagent row.
2. Enter `25` and click Place order.
3. Show its order ID and `ordered` status under Supply orders.
4. Point out that stock stays at 18 mL. Receive supplies separately when a delivery
   arrives.

`POST /api/inventory/orders` returns 201 and saves an internal order request. It
does not contact suppliers, process payments, or automatically add stock. The
frontend displays orders created this session; there is no list-all orders
endpoint. Reloading clears the display list, not saved database orders.

Code: `public/js/release-features.js`, `openSupplyOrderForm()` and
`getSupplyOrdersHtml()`; backend `inventory_service.create_supply_order()`.

## Test runs: use materials once

1. In Test runs, click Define assay. Enter `Demo assay`, select Demo reagent, and
   require `1` mL. Each material may appear only once in a definition.
2. Create definition and keep its ID. Click New run and use that definition ID.
3. Click Create run. It starts with pending status.
4. Click Start run, then Start run & consume materials.
5. Show started status and click View usage. Return to Inventory and show 17 mL:
   20 received, minus 2 removed, minus 1 consumed.

Definitions and run creation return 201; successful reads/starts return 200.

| Action | Endpoint |
| --- | --- |
| Define assay | `POST /api/lab-tests/definitions` |
| Create run | `POST /api/lab-tests/runs` |
| Open existing run by ID | `GET /api/lab-tests/runs/{run_id}` |
| Start and consume | `POST /api/lab-tests/runs/{run_id}/start` |
| View usage | `GET /api/lab-tests/runs/{run_id}/consumption` |

The backend rejects insufficient stock, expired required materials, and repeated
starts. A run can consume its materials only once. Run/definition lists are
session-scoped because the API has no list-all endpoints for them. Keep IDs to
open an existing run after reloading.

Code: `public/js/forms.js`, `openAssayForm()`, `saveAssay()`, `saveNewRun()`,
`openStartRunForm()`, and `rememberTestRun()`. Backend:
`backend/app/routers/lab_tests.py` and `backend/app/services/lab_test_service.py`.
Patient test records and material-consuming runs are separate workflows; a run
does not automatically create a patient's result record.

### Prepare and show the expiry block

Before recording, create `Expired demo`, unit mL, capacity 100, and an expiry date
before today. Receive 5 mL without replacing its date. Define an assay requiring
1 mL of it, create a pending run, and keep the run ID.

During recording, enter the ID in Open run and click Open. Click Start run and
confirm. Show the error: the backend blocks use of the expired material. The run
stays pending and stock stays at 5. Inventory labels the material Expired.
`lab_test_service.start_run()` enforces this rule on the server.

## Manager notifications

Click Notifications in the header. Close and reopen it to refresh. The dialog
loads saved messages from `GET /api/accounts/{manager_account_id}`.
`GET /api/auth/me` returns identity information, not notifications.

- **Low stock:** with capacity 100, removing 2 from 20 crosses below the 20%
  threshold. That removal creates a manager message. A further removal while
  already below the threshold does not create another crossing message.
- **Expiry:** the backend checks items expiring within 30 days or already expired
  at startup and daily at 6 AM Phoenix time. A per-item flag prevents repeated
  messages. Receiving a replacement expiry date resets the flag for a later check.

To prepare an expiry message, create a separate material dated within the next
30 days, then run this before recording:

```powershell
docker compose restart backend
```

Wait for the API to reconnect, then reopen Notifications. Creating an item alone
does not immediately run the scheduled check. Existing messages remain after stock
or expiry changes. There is no mark-as-read/dismissal control. Test consumption
does not currently trigger the removal-based low-stock message. Sample mode can
show removal alerts but does not run the expiry scheduler.

Code: `public/js/release-features.js`, `openNotifications()`;
`backend/app/services/inventory_service.py`, `remove_inventory()` and
`check_expiring_items()`; `backend/app/services/notification_service.py`,
`notify_role()`; `backend/app/main.py`, `run_expiry_check()` and `lifespan()`.

## Team & access, password changes, and logout

Team & access is manager-only. New staff member creates a staff profile and linked
login. Create standalone account creates credentials without a staff/patient
profile and also supports patient and provider roles. New accounts must change
their temporary password before using protected features.

Unlock account uses the login account ID, not the staff/patient ID. It resets
failed attempts and revokes sessions without changing the password. Lock state
is not exposed by the API, so the table does not display a lock-status badge.

The header lock icon opens Change password. A successful change signs out every
session for that account. Sign out revokes only the current session. Five
consecutive incorrect passwords lock an account until a manager unlocks it. Keep
a manager available if demonstrating lockout on a staff account.

Code: `public/js/forms.js`, `openStaffForm()`, `openUnlockForm()`, and
`openPasswordForm()`; `public/app.js`, `signIn()` and `signOut()`; backend
`routers/auth.py`, `routers/accounts.py`, `routers/staff.py`, `services/auth_service.py`,
`services/account_service.py`, `services/staff_service.py`, and `security.py` under
`backend/app/`.

## Request activity and the login token

Request activity displays up to 40 recent methods, endpoints, statuses, request
bodies, and responses. Expand an entry to show its details. Passwords/tokens are
redacted; sample entries say SIMULATED. A 201 means creation, 200 means success
with returned data, and 204 means success without a body. Failed requests show
their status. For purchases, specimens, physician orders, patient lab history and test activity, the inspector omits request bodies and substitutes a restricted-response label. Opening this panel does not send another request.

After a live login, find the token in Developer Tools under Application
(Chrome/Edge) or Storage (Firefox), then Session Storage for
`http://localhost:3000`, key `clms.token`. You can also read it in the Console:

```javascript
sessionStorage.getItem("clms.token")
```

Paste only the token into Swagger's Authorize dialog. Treat it like a password
and keep it out of recordings and Git. Tokens expire after 30 minutes; logout,
lockout, or a password change can revoke them sooner.

Code: `public/js/api.js`, `sendRequest()` and `hideSecrets()`;
`public/js/forms.js`, `openRequestHistory()`. Search, opening/closing dialogs,
adding assay material rows, and some form validation happen in the browser and
may not create a request entry.


## Remaining capabilities to describe honestly

| Current limit | What the demo can show today |
| --- | --- |
| Item History filters by movement type | Item History shows manual removals. Inventory report aggregates receipts, removals and test consumption. |
| No material archive/delete control | Remove expired quantities with a reason; the item stays in the directory |
| Basic order creation only | Internal ordered requests; no supplier integration, payment, cancellation, or complete delivery tracking |
| Session-scoped display lists | Create/open known records and runs, retaining their IDs for later lookup |
| Basic notifications | Saved low-stock/expiry messages without dismissal/read controls; expiry checks at scheduled times |
| One expiry per material | Item-level date; no delivery-lot tracking |
| Manual patient test records | Ordered runs link patients, specimens and inventory usage. Staff enter manual result records separately. |
| Limited patient/provider interface | Login and personal session/password controls, without dedicated portals |

These describe the current code, not confirmed future assignments or live Jira
statuses. A manager demonstration covers the main workflows. A brief technician
login shows the access difference without requiring all six roles in one video.

## Final demonstration

Prepare staff accounts and save the patient, run, specimen, and receipt IDs as each is created. Reuse the same run to show how one order appears across the application.

1. As **manager**, create a fictional patient and physician. Receive 20 mL of a reagent and define a test that uses 2 mL. Under **Clinical workflow → New physician order**, select the patient, physician and test by ID. Save the returned run ID.
2. As **collector**, use **Clinical workflow → Collect specimen** with the patient and run IDs. Use the returned specimen ID in **Issue barcode** and save the PNG before closing. The server issues it once.
3. As **manager**, open the existing run under **Test runs**, start it and inspect **View usage**. The run consumes 2 mL once, leaving 18 mL. In **Inventory report**, select the UTC dates of receipt and run start to see the two movements.
4. As **technician** or **manager**, open **Operational Reports**. Record the result receipt for the started run, log maintenance for the same machine, then generate the report. Show collection-to-receipt turnaround and start-to-receipt machine time.
5. As **cashier**, look up that run in **Point of sale**, enter a price, select a method, type a fictional signature and confirm. Reopen the receipt by number. As **manager**, find the purchase ID in **Audit log** and the specimen and machine in **Test activity**. **Financial report** totals payments entered separately via **Record test payment**.

## Restart the demo while keeping records

Run `docker compose down` and later `docker compose up -d` from the repository root. The named database volume retains accounts and records. Sign in again and use the saved IDs to reopen a run or receipt. For a new demonstration, create a fresh fictional order and run. Each run can be started and checked out only once.

## Understand the file structure

Read public/app.js first. It connects the user interface to named functions. Then read public/js/forms.js and public/js/api.js to follow how an input reaches the backend. Use public/js/pages.js when explaining how the results appear on screen.

| File relative to frontend | Responsibility |
| --- | --- |
| public/index.html | Creates the app, overlay, and message containers. Loads scripts in order with defer. |
| public/app.js | Starts the app; handles clicks, navigation, form events, login, and logout. |
| public/js/state.js | Holds the current account, page, record lists, and role helper functions. |
| public/js/api.js | Sends requests, adds authentication headers, handles errors, and refreshes data. |
| public/js/pages.js | Builds the login layout and HTML for Overview, Patients, Inventory, Test runs, and Team, and selects the Patient records screen. |
| `public/js/release-features.js` | Handles patient test records, supply orders, availability indicators, notifications and operational reporting. |
| `public/js/clinical.js` | Handles laboratory profile, physicians, orders, specimen collection, barcode downloads and patient lab history. |
| `public/js/reporting.js` | Handles report dates, external payments, financial and inventory summaries, audit pagination and test activity. |
| `public/js/purchases.js` | Handles the cart, run lookup, signature confirmation, receipt retrieval and browser printing. |
| public/js/forms.js | Opens forms and contains named saving functions for each feature. |
| public/js/helpers.js | Shares inputs, dialog layout, tables, text formatting, safe HTML escaping, and messages. |
| public/js/sample-data.js | Supplies browser-only practice records and simulated API responses. |
| public/js/icons.js | Stores SVG icon shapes used by the interface. |
| public/styles.css | Defines colors, spacing, typography, tables, dialogs, and responsive layouts. |
| nginx.conf and Dockerfile | Serve the frontend in Docker and forward API requests to FastAPI. |
| server.mjs and check.mjs | Provide an optional local development server and script syntax checks. |

index.html uses defer, so the scripts load in their listed order after HTML parsing. They share a browser scope. app.js loads last, attaches listeners, and calls startApp(). The app, overlay, and toasts elements provide places to draw the main screen, dialogs, and temporary messages.

appState is a plain JavaScript object. currentPage stores the selected screen; patients and inventoryItems hold the loaded arrays. These records are temporary browser copies. PostgreSQL remains the source of truth for live data. sessionStorage keeps the token in the current tab so a refresh can restore the login; it does not store the password.

renderPage() chooses a screen function using a switch. Each function returns HTML that is placed in the main element. CSS controls its appearance. Browser role checks disable inappropriate controls; server checks enforce authorization regardless of what is displayed.

## Follow one patient request through the code

This path connects a visible action to a database result. Show these functions in order while presenting:

```text
New patient button with data-action="patient-new"
  -> handleButtonClick() in app.js reads the action
  -> handleAction() selects its matching switch case
  -> openPatientForm() in forms.js displays inputs
  -> the user submits the form
  -> handleDialogForm() calls savePatient()
  -> sendRequest() calls the FastAPI endpoint
  -> FastAPI validates, authorizes, and saves the record
  -> refreshPageData() loads the current records
  -> renderPage() displays them
```

handleButtonClick() looks for data-action or data-page on the clicked button. A single listener on the app container handles buttons even after the screen is redrawn. This is called event delegation: the surrounding container handles clicks from its children.

showDialog() builds the shared dialog and stores its saving function in currentFormHandler. It keeps keyboard focus inside the open dialog. openPatientForm() passes savePatient as that function and stores the patient ID on the form when editing an existing record.

savePatient() reads inputs into an ordinary object. For example, the code starts with these fields and also includes email and insurance information:

```javascript
const patient = {
  name: form.elements.name.value,
  date_of_birth: form.elements.date_of_birth.value,
  address: form.elements.address.value,
  phone_number: form.elements.phone_number.value,
  // Optional fields follow in the actual function.
};
```

The form's stored ID determines whether the request creates or updates a record:

```javascript
const patientId = form.dataset.patientId;
if (patientId) {
  await sendRequest("PATCH", "/api/patients/" + patientId, patient);
} else {
  await sendRequest("POST", "/api/patients/", patient);
}
```

sendRequest() adds the Bearer token, converts the object to JSON text, and calls fetch(). It parses the response back into a JavaScript value. On success, the form closes, a message appears, and refreshPageData() reloads the relevant records. On failure, the form stays open and shows the error. The backend performs validation and the database write.

### Follow a new test-record request

```text
New test record button with data-action="record-new"
  -> handleAction() in app.js
  -> openPatientRecordForm() in release-features.js
  -> handleDialogForm() calls its savePatientRecord() callback
  -> sendRequest() posts the form object to /api/patient-records/
  -> patient_records.py checks laboratory-staff access and request schemas
  -> patient_record_service.py saves the linked test record
  -> rememberPatientRecord() adds the response to the browser list
  -> renderPage() displays it
```

Editing reuses that form and sends PATCH to its record ID. Soft deletion follows
`openDeletePatientRecord()`, sends DELETE, and removes that ID from the browser
list after the backend confirms success. These flows update the session list
directly because there is no list-all test-record route to refresh.

The same pattern applies to supply orders: `openSupplyOrderForm()` sends an object
with `inventory_item_id` and `quantity`, receives the saved order, and adds it to
`appState.supplyOrders`. Availability comes from the backend and renders through
`renderAvailability()`. `openNotifications()` reads the manager account's saved
messages. None of these display arrays replaces the live PostgreSQL database.

## Explain the JavaScript in plain language

A function groups reusable instructions. An object groups named values, such as a patient or appState. An array holds a list of records. A switch chooses the code for an action or screen. A callback is a function passed to another function, such as savePatient passed to showDialog.

Backticks create a template string that can span lines. The expression ${value} inserts a JavaScript value into that string. escapeHtml() converts special characters in user or API text so the browser displays the text safely. createInput() returns a consistently styled input; it does not save data.

async marks a function that can wait for asynchronous work. await waits for a request to finish before the next instruction continues. JSON.stringify() turns an object into text for HTTP; JSON.parse() turns response text into a value. try and catch let a caller display errors instead of silently failing. The finally block records the request history even if the request fails.

## Troubleshoot and make small changes

| Symptom | What to check |
| --- | --- |
| Blank screen after opening a file | Use http://localhost:3000, not a file:// URL. |
| Docker engine cannot be found | Start Docker Desktop; wait until docker info shows a Server section. |
| Frontend or API is unreachable | Run docker compose ps and inspect docker compose logs --tail 100 backend. |
| HTTP 401 or 403 | Sign in again for an expired token; check the account role and required initial password change. |
| HTTP 409 or 422 | Read the form error: duplicate login or invalid input needs correction. |
| HTTP 404 when opening a test record | Check its record ID, not the patient ID; deleted records are hidden from normal access. |
| Receive changes stock but not History | Open Inventory report for receipts. Item History filters for manual removals. |
| A new expiry message is missing | The expiry job runs at startup and 6 AM Phoenix time; prepare the item and restart backend before recording. |
| An order or run disappears after reload | The display list is session-scoped. The database row persists; use a known run/record ID where lookup is supported. |
| Docker still shows older code | Rebuild with docker compose up -d --build --no-deps frontend, then refresh the browser. |

For a color or spacing change, edit public/styles.css. For screen wording or
columns, edit the matching function in public/js/pages.js or the Patient records
and supply-order rendering functions in public/js/release-features.js. For a new
or changed form field, inspect forms.js or release-features.js together with the
backend schema. For the destination of a button, find its case in public/app.js.

Run these commands from the repository root after frontend edits:

```powershell
npm --prefix frontend run check
docker compose up -d --build --no-deps frontend
```

The syntax check reads the browser scripts, checks their shared declarations, and checks server.mjs. It does not call the API or replace browser testing. For optional development without rebuilding, stop the Docker frontend with docker compose stop frontend, keep the backend running, and run npm start inside frontend. Ctrl+C stops that development server.

Presenter summary: Our frontend draws screens from loaded records, reads form inputs into objects, and sends those objects to FastAPI. FastAPI checks permissions and validates and saves the data. The frontend then refreshes its lists and redraws the screen. Sample mode is only for rehearsal; a live login demonstrates the actual endpoints.

## Operational Reports

1. Run the normal backend migration. Sign in to the live workspace as a technician or manager.
2. Have a manager create and start a test run in **Test runs**. To demonstrate collection-to-result turnaround, have a collector use **Clinical workflow → Collect specimen** with the same patient and run IDs before the run starts.
3. Open **Operational Reports → Record result receipt**. Enter the started run ID, machine ID, and receipt time at or after the run start. Enter the time in your browser's local time zone.
4. Open **Log maintenance**. Use the same machine ID, choose calibration, preventive maintenance, or repair, and enter the performed time and actual downtime in minutes.
5. Open **Generate report**. Pick inclusive UTC dates that cover both events. Check the completed-run count, measured specimen turnaround count and average, per-machine run counts and durations, and maintenance history and downtime.

A run without a linked specimen contributes to machine performance. The specimen turnaround measurement requires a valid collection-to-receipt interval. An empty date range shows zero counts and no duration averages. The report uses manually recorded events. This page is available in the live workspace.

`public/js/release-features.js` provides the dialogs and report tables. `public/js/state.js` controls navigation visibility. The FastAPI router enforces access for technicians and managers and calculates no metrics in the browser.

## Reports and audit

- **Financial report** is manager-only. First have a cashier or manager use **Record test payment** with a run ID, the USD amount received, the payment method, and local payment time. Generate the report to view totals, the average payment, and the method breakdown.
- **Inventory report** is manager-only. Receive stock, record a manual removal, and start a run that uses the item. The report shows each movement separately and displays current stock and expiry.
- **Audit log** is manager-only. Select the dates and use **Next page** to browse older events. The database records committed actions and rejected login attempts.
- **Test activity** is available to laboratory staff. Use a period that covers run creation, collection, testing, or result receipt. The report also displays manual patient test record changes. Use fictional patients when demonstrating this screen.

Report dates are inclusive UTC dates. The **Request activity** drawer is a browser troubleshooting aid. **Audit log** is the persistent server view. The report forms and tables live in `public/js/reporting.js`. The backend handles role enforcement and calculations.

## Point of sale

1. Sign in with a laboratory staff account. Get a run ID for each test from the **Test runs** workflow, then open **Point of sale → New purchase**.
2. Enter a run ID, select **Look up test**, and enter a price. Add lines as needed. The customer types their name and confirms that the signature covers the cart.
3. Choose cash, debit, or credit. Select **Record simulated purchase**, then select **Print receipt** to print or save as PDF. **Open receipt** retrieves a saved receipt by its number for the employee who recorded it or a manager.

`public/js/purchases.js` builds the cart and receipt. `public/app.js` dispatches its actions, `public/js/api.js` sends the protected requests, and `public/styles.css` formats the print view. The request inspector hides POS inputs and responses. The signed checkout uses example prices and payment method labels. See the [Sprint 6 guide](../../SPRINT-6-POS.md) for the backend flow.

## Clinical workflow demo

- Managers can edit the laboratory profile and add physicians. Managers, collectors, and technicians can find physicians and enter or find telephone orders. Each order displays its generated run IDs.
- Collectors can register a specimen against a patient and run, then issue and download its barcode PNG. The backend permits one issuance for each specimen.
- Laboratory staff can open patient lab history with a patient ID. The screen shows linked specimens and visible manual test records.
- Use the same run ID in **Test runs**, **Operational Reports**, and **Point of sale**. Use **Reports & audit → Test activity** to trace it.

`public/js/clinical.js` renders these forms and tables. `handleAction()` in `public/app.js` routes clicks. `sendRequest()` in `public/js/api.js` handles normal JSON responses and accepts a PNG for barcode issuance. The browser request inspector omits clinical order bodies, specimen payloads, and patient lab history responses.
