# CLMS frontend walkthrough

This is a limited demo frontend written with HTML, CSS, and JavaScript. It lets
the team demonstrate the existing FastAPI endpoints without entering JSON in
Swagger for every action.

Use the [current frontend guide](docs/frontend-guide.md). It includes the screen
walkthrough, file map, request flow, JavaScript explanations, and troubleshooting.

## Start and use the demo

1. Start Docker Desktop and wait for its engine to be ready.
2. For an existing database, run `docker compose up -d db`, then
   `docker compose run --build --rm backend python -m app.migrate`.
   Existing materials receive a capacity of 100 for compatibility; review that
   value before relying on low-stock thresholds for those materials.
3. Run `docker compose up -d --build backend frontend`.
4. Open http://localhost:3000.
5. Choose **Explore sample workspace** to practice with browser-only sample data,
   or enter your real manager account credentials to use the API.

Open the localhost URL in a browser. Do not double-click `public/index.html` or
open its `file://` URL: its script paths and API requests require the web server.
If you only see a blank page, check the address before changing the code.

Use a manager login to demonstrate all six screens. Other roles see only the
functions they may use. The backend checks permissions even if someone changes
the browser code. For a new account, replace its temporary password when prompted,
then sign in again. Existing setup and manager bootstrap instructions are in the
repository's main README.

Sample mode shows a banner and uses simulated responses. It never changes the
database and resets when you leave it or reload. Use a live login when demonstrating
actual authentication, validation, or permission rules.

## A short presentation sequence

1. **Overview**: explain that the cards summarize the records loaded for this
   account. Test runs shown here are only those opened in this browser session.
2. **Patients**: click New patient, fill in the required fields, and create a
   profile. Use View, then Edit to update its phone number. Optional linked login
   fields create patient credentials in the same request.
3. **Patient records**: create a test record using a patient ID, update its result,
   then demonstrate manager soft deletion. The patient profile stays intact.
4. **Inventory**: create Demo reagent with unit mL, capacity 100, and an expiry
   date in the future. Receive 20. Order supplies to record a request without
   changing stock. Removal below 20 generates a low-stock notification.
   Remove 2 with a reason, then open History. Show the remaining quantity and the
   recorded removal. Live changes persist, so use demonstration records.
5. **Test runs**: click Define assay. Give it a name and select the material with a
   requirement of 1. Create a new run using the returned definition ID. Start the
   run, then click View usage. Starting consumes its required materials once.
6. **Team and access**: show staff profiles and login accounts. Managers can add
   staff, create standalone credentials, and unlock an account. An account ID is
   different from a staff or patient ID. The API does not expose lock state, so the
   screen does not claim to show which accounts are locked.
6. **Request activity**: open this panel to show the method, endpoint, HTTP status,
   request body, and response. Passwords and tokens are redacted. Sample requests
   are explicitly labeled simulated.

The lock icon opens the password form. The sign-out icon revokes the current live
session. After a password change, all of that user's sessions end, so sign in again.

## Read the code in this order

| File | Responsibility |
| --- | --- |
| `public/index.html` | Provides the page containers and loads scripts in order. |
| `public/app.js` | Starts the app, handles clicks, changes screens, and handles login/logout. |
| `public/js/state.js` | Holds `appState`: the current account, current page, and loaded record arrays. |
| `public/js/api.js` | Uses `fetch()` to call the backend, adds the token, handles errors, and records redacted request history. |
| `public/js/pages.js` | Builds the login/workspace layout and one HTML function per screen. |
| `public/js/forms.js` | Opens forms, reads their inputs, and submits patient, inventory, staff, and test-run requests. |
| `public/js/helpers.js` | Contains small shared helpers for tables, inputs, dialogs, formatting, and messages. |
| `public/styles.css` | Controls colors, spacing, cards, tables, dialogs, and responsive layouts. |
| `public/js/sample-data.js` | Contains the optional sample records and simulated responses. It is separate from live HTTP requests. |
| `public/js/icons.js` | Contains SVG icon shapes; no business logic. |

The JavaScript files share a browser scope. `index.html` uses `defer` to load them
in a known order after the HTML has been parsed. `app.js` loads last, registers the
event listeners, and calls `startApp()`. No bundling step is required.

## Follow a click through the app

Take New patient as an example:

```text
New patient button
  -> handleButtonClick() in app.js
  -> handleAction() selects the patient-new case
  -> openPatientForm() in forms.js displays the form
  -> the user submits it
  -> handleDialogForm() calls savePatient()
  -> sendRequest() in api.js calls POST /api/patients/
  -> the backend validates and saves the patient
  -> refreshPageData() loads updated records
  -> renderPage() draws the updated screen
```

This is the core pattern for the other forms too: read the inputs, create a plain
JavaScript object, send it to the API, then redraw the screen with updated data.

### What the main functions do

`handleButtonClick()` looks for the clicked button's `data-action` or `data-page`
attribute. For example, `data-action="patient-new"` matches the `patient-new` case
in `handleAction()`. Using a single listener on the main container keeps buttons
working when `renderPage()` replaces the HTML.

`appState` is an ordinary object. For example, `appState.currentPage` stores the
selected screen and `appState.patients` stores the most recently loaded patient
array. These arrays are a temporary browser copy; PostgreSQL remains the source
of truth for live records. The login token is kept in this tab's session storage
so a refresh can restore the session. Passwords are not stored there.

`renderPage()` uses a switch to choose `getOverviewHtml()`, `getPatientsHtml()`,
`getInventoryHtml()`, `getTestsHtml()`, or `getTeamHtml()`. It places that HTML in
the `main` element. HTML strings use backticks so they can span lines. `${value}`
inserts a JavaScript value into the string. `escapeHtml()` protects user/API text
before it is inserted into HTML.

`showDialog()` puts a form into the overlay container and remembers its submit
function in `currentFormHandler`. It also keeps keyboard focus inside the dialog.
`createInput()` creates a consistently styled input. Its arguments are the field
name, visible label, input type, initial value, whether it is required, and optional
extra HTML attributes. It does not call the backend or save a record.

`savePatient()` reads values such as `form.elements.name.value` and creates a
`patient` object. A form with a patient ID edits that record; a form without an ID
creates one:

```javascript
const patientId = form.dataset.patientId;
if (patientId) {
  await sendRequest('PATCH', '/api/patients/' + patientId, patient);
} else {
  await sendRequest('POST', '/api/patients/', patient);
}
```

`sendRequest()` adds `Authorization: Bearer ...` when the user is signed in.
`JSON.stringify()` turns a JavaScript object into the text sent over HTTP.
The response is parsed back into an object. A non-success status throws an Error;
the caller catches it and displays its message. `async` and `await` let the code
wait for network responses before continuing. A 204 response has no JSON body.

`refreshPageData()` requests only the lists the current role and screen need.
It uses ordinary `if` statements and `await` calls, then calls `renderPage()`.
API endpoints determine permissions; disabling a navigation button is a visual
convenience rather than the access-control mechanism.

## Explain the infrastructure briefly

`nginx.conf` serves the static frontend and forwards `/api/` requests to the
backend container. The frontend therefore calls paths such as `/api/patients/`
on the same origin; a CORS change is unnecessary.

`server.mjs` is an optional local development server that does the same forwarding.
It is not browser code. To use it, keep the backend on port 8000, stop the Docker
frontend if it occupies port 3000, and run `npm start` inside `frontend`.

To stop only the Docker frontend from the repository root, run
`docker compose stop frontend`. Keep the backend running. The Node development
server proxies the same API requests and uses port 3000 by default. Press Ctrl+C
in its terminal when finished.

Run `npm run check` inside `frontend` to check script syntax and shared variable
declarations. It does not replace browser or backend tests. After changing files
under `public`, rebuild the Docker frontend to see them in that container.

## Suggested explanation to the team

The frontend uses plain HTML, CSS, and JavaScript. Each screen has a rendering
function, each form reads inputs into an object, and one request function sends
that object to FastAPI. The backend handles validation, permissions, and database
changes. After a successful request, the frontend reloads the relevant records
and redraws the screen. Sample mode is separate and is only for rehearsal.

## New release controls

`public/js/release-features.js` contains patient test records, supply orders,
availability labels, and the notifications dialog. It uses the existing shared
request function and modal/table helpers. The `records` page allows lab staff to
create, open by ID, and edit records. Only managers can delete them. Deletion hides
the test record from normal API access without deleting the patient profile.

Inventory now requires a positive integer `max_quantity`. The backend uses 20%
of that value as its low-stock threshold, not as a hard storage limit. Availability
comes from `GET /api/inventory/availability`. Expired materials are blocked when a
test run starts. Receiving may replace the item's single expiry date; separate
lots are not supported. An order is an internal record, not a supplier payment or
automatic delivery.

Managers open Notifications in the header. It reads their own account via
`GET /api/accounts/{account_id}`. Low-stock messages trigger on a removal crossing
below the threshold. Expiry checks run on backend startup and at 6 AM Phoenix time.
Newly dated materials may need the next check before their message appears.
There is no mark-as-read API exposed by the merged backend.

Patient records, orders, and runs displayed by the demo are session-scoped lists.
The backend persists their changes; it does not expose list-all endpoints for
these resources. Keep returned IDs to reopen records and runs after reloading.

## Operational Reports

In the live workspace, sign in as a technician or manager and open **Operational Reports**. Start with a run ID supplied by a manager through **Test runs**, then record its result receipt. Log a maintenance event using the same machine ID and generate a report that covers both events. Date filters use UTC. A linked specimen provides the collection timestamp for turnaround. See the [frontend guide](docs/frontend-guide.md#operational-reports) for a complete walkthrough.

## Reports and audit

In the live workspace, open **Reports & audit**. For managers it offers financial reports, inventory movement, and the transaction audit log. All laboratory roles can review test activity. Cashiers and managers can record a completed payment against a test run. Select inclusive UTC report dates. See the [frontend guide](docs/frontend-guide.md#reports-and-audit) for steps and the [Sprint 5 report](../SPRINT-5-REPORT.md) for code locations.

## Point of sale

In the live workspace, laboratory staff can open **Point of sale** to look up test runs, set prices, record the customer's typed signature, and select cash, debit, or credit for a simulated purchase. The screen shows the itemized receipt after saving and can reopen receipts by number. See the [Sprint 6 POS code guide](../SPRINT-6-POS.md) for the code flow.

## Clinical workflow

Open **Clinical workflow** in the live workspace for physician orders, specimen collection and barcodes, patient history, and the laboratory profile. Available actions depend on the signed-in role. See the [frontend guide](docs/frontend-guide.md#clinical-workflow-demo) for the walkthrough.
