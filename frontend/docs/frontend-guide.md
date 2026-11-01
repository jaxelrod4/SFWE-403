# CLMS Frontend User and Code Guide

Prepared for Brandon Sisco and the SFWE 403 project team

Use this guide to run the demo frontend, present its workflows, and explain how the JavaScript connects the screens to FastAPI. The frontend uses plain HTML, CSS, and JavaScript. Each screen draws records loaded from the API; forms send changes back to the API. FastAPI handles permissions, validation, and database writes.

## Start the workspace correctly

Start Docker Desktop and wait until its engine is ready. Open PowerShell or Git Bash in the SFWE-403 repository and run:

```powershell
docker compose up -d --build frontend
docker compose ps
```

This builds the frontend and starts its backend and database dependencies. Open http://localhost:3000 in your browser. Swagger remains available separately at http://localhost:8000/docs.

Do not open frontend/public/index.html by double-clicking it. A file:// address does not load the application through the web server, so its root-relative scripts and API paths will not work correctly. Use localhost:3000 even when the source files are on your computer.

For an older database, run the migration before starting the updated backend. If the project has no manager account, create the first one interactively. Run these setup commands from the repository root as needed:

```powershell
docker compose up -d db
docker compose run --build --rm backend python -m app.migrate
docker compose run --rm backend python -m app.bootstrap_manager
docker compose up -d --build frontend
```

The bootstrap command refuses to create another initial manager when one already exists. Use the existing credentials in that case. Password input is hidden in the terminal.

## Choose sample mode or a live login

Explore sample workspace opens labeled, browser-only records. Its requests are simulated and never change the database. Leaving or reloading sample mode discards its changes. Use it to rehearse the screen sequence; it does not reproduce every backend validation or authentication rule.

A live login uses a manager-created account. Use a manager to demonstrate all screens. Laboratory staff can access patient functions; patients and providers can manage their own identity and password functions but cannot list laboratory records. Restricted navigation is disabled, and the backend independently enforces these permissions.

On a new account's first login, the password form opens automatically. Replace the temporary password, then sign in again. A new password needs at least eight characters, non-whitespace text, and at most 72 UTF-8 bytes. It must differ from the current password. Successful password changes revoke all of the account's sessions.

<!-- pagebreak -->

## Demonstrate patient records

1. Open Patients and click New patient. Enter a name, date of birth, address, and phone number. Email and insurance information are optional. Click Create patient.
2. Show the new profile in the directory. The returned patient ID identifies the database record. The search field filters the records already loaded in the browser.
3. Click View to inspect the full details. Click Edit, change the phone number, and click Update patient. Show the updated value in the directory.
4. For an optional patient login, create a second profile and select Create a patient login too. Enter a login email and temporary password. The backend creates the profile and credentials together, with the patient role.

The creation endpoint is POST /api/patients/. Viewing one profile uses GET /api/patients/{patient_id}; saving changes uses PATCH /api/patients/{patient_id}. Profile deletion is separate from test-record deletion. The new Patient records page manages the patient's test results and supports manager soft deletion of those records.

For a live error demonstration, submit a future birth date or a duplicate linked login email. The backend rejects the request and the form shows its message. A duplicate login rolls back the linked creation so it does not leave a partial patient record. A profile email alone does not create credentials.

Code to show: public/app.js, handleAction(); public/js/forms.js, openPatientForm() and savePatient(); public/js/pages.js, getPatientsHtml() and renderPatientRows(). All paths in this guide's code walkthrough are relative to frontend unless stated otherwise.

## Demonstrate inventory

1. Open Inventory as a manager. Click New material. Use Demo reagent as the name and mL as its unit. Creating the material starts its quantity at zero.
2. Click Receive for that item. Enter 20 and submit. The quantity becomes 20 mL.
3. Click Remove. Enter 2 and a reason such as Damaged packaging. Submit and show the remaining 18 mL.
4. Click History. Show the removal quantity, reason, manager account ID, and date. This history lists recorded removals; it does not include receipts or test consumption.
5. For a live failure case, try removing more than the available amount. The form should display the insufficient-stock message and remain open for correction.

Receiving calls POST /api/inventory/{item_id}/receive. Removing calls POST /api/inventory/{item_id}/remove. History calls GET /api/inventory/{item_id}/transactions. Positive quantities are required. The backend saves a removal and its history record in the same transaction.

Code to show: public/js/forms.js, openMaterialForm(), saveMaterial(), openInventoryForm(), and openRecordDetails(); public/js/pages.js, getInventoryHtml().

The overview chart displays item quantities with their units. Its bars do not indicate stock health. The updated Inventory screen includes capacity, expiry, availability, and supply orders. Enter capacity 100 when creating the demo material. Removing 2 from 20 crosses below the 20% threshold and creates a manager notification. Live changes persist, so use demonstration records when presenting to the team.

<!-- pagebreak -->

## Demonstrate test runs

1. Make sure an inventory item has stock. In Test runs, click Define assay. Enter a name and select the material with a requirement of 1. Add another material row only if needed; each inventory item may appear once.
2. Create the definition and note its returned ID. Click New run. The most recently created definition ID is filled in automatically; you can also enter an existing definition ID.
3. Create the run. It appears with pending status. Click Start run and review the confirmation explaining that materials will be consumed.
4. Confirm the start. Show the started status and click View usage to see the materials and quantities recorded for that run.
5. Return to Inventory and verify that the quantity decreased. After the example on the previous page, consuming 1 mL changes 18 mL to 17 mL.

The screen remembers only runs opened or created during the current page session. It is not a list of every database run. Enter a known Run ID in Open run to fetch another record. The API currently has no list-definitions or list-runs endpoint for this screen to call.

The definition endpoint is POST /api/lab-tests/definitions. Run creation uses POST /api/lab-tests/runs, starting uses POST /api/lab-tests/runs/{run_id}/start, and usage uses GET /api/lab-tests/runs/{run_id}/consumption. The backend rejects insufficient stock and a second start of the same run. These routes currently require a manager.

Code to show: public/js/forms.js, openAssayForm(), saveAssay(), saveNewRun(), and openStartRunForm(). rememberTestRun() updates the temporary browser list. The backend performs the actual deductions.

## Demonstrate team and session controls

Team and access is manager-only. New staff member creates a profile and linked credentials. Staff roles are manager, collector, technician, and cashier. Create standalone account creates credentials without a staff or patient profile; patient and provider roles are available there too.

Unlock account uses the login account ID. It resets failed attempts and revokes remaining sessions without changing the password. An account ID is different from a staff or patient ID. The API does not expose lock state, so this screen does not claim to identify which accounts are locked.

The lock icon opens the password form. The sign-out icon revokes the current live session. A token lasts 30 minutes; sign in again if the session ends. Five consecutive wrong passwords lock an account until a manager unlocks it. Use a staff account for that demonstration while retaining access to a manager.

Open Request activity to show the method, path, status, request, and response for the last 40 calls. Password and token fields are redacted. Sample-mode calls are labeled simulated. Explain a 201 creation response, a 200 retrieval, a 204 response with no content, and a failed request with its error message.

<!-- pagebreak -->

## Understand the file structure

Read public/app.js first. It connects the user interface to named functions. Then read public/js/forms.js and public/js/api.js to follow how an input reaches the backend. Use public/js/pages.js when explaining how the results appear on screen.

| File relative to frontend | Responsibility |
| --- | --- |
| public/index.html | Creates the app, overlay, and message containers. Loads scripts in order with defer. |
| public/app.js | Starts the app; handles clicks, navigation, form events, login, and logout. |
| public/js/state.js | Holds the current account, page, record lists, and role helper functions. |
| public/js/api.js | Sends requests, adds authentication headers, handles errors, and refreshes data. |
| public/js/pages.js | Builds the login layout and HTML for Overview, Patients, Inventory, Test runs, and Team, and selects the Patient records screen. |
| public/js/release-features.js | Builds patient test-record forms, soft deletion, supply orders, availability labels, and manager notifications. |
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

<!-- pagebreak -->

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

<!-- pagebreak -->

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
| Docker still shows older code | Rebuild with docker compose up -d --build --no-deps frontend, then refresh the browser. |

For a color or spacing change, edit public/styles.css. For screen wording or columns, edit the matching function in public/js/pages.js. For a new or changed form field, inspect public/js/forms.js and the backend schema together. For the destination of a button, find its case in public/app.js.

Run these commands from the repository root after frontend edits:

```powershell
npm --prefix frontend run check
docker compose up -d --build --no-deps frontend
```

The syntax check reads the browser scripts, checks their shared declarations, and checks server.mjs. It does not call the API or replace browser testing. For optional development without rebuilding, stop the Docker frontend with docker compose stop frontend, keep the backend running, and run npm start inside frontend. Ctrl+C stops that development server.

Presenter summary: Our frontend draws screens from loaded records, reads form inputs into objects, and sends those objects to FastAPI. FastAPI checks permissions and validates and saves the data. The frontend then refreshes its lists and redraws the screen. Sample mode is only for rehearsal; a live login demonstrates the actual endpoints.
