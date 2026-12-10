// AI assistance: OpenAI ChatGPT (https://chatgpt.com/) helped draft portions of the browser startup and action dispatch code.

// Start here when presenting the JavaScript.
// This file connects button clicks and form submissions to named functions.

async function handleButtonClick(event) {
  const button = event.target.closest("[data-action], [data-page]");
  if (!button || button.disabled) return;
  try {
    if (button.dataset.page) {
      await changePage(button.dataset.page);
    } else {
      await handleAction(button.dataset.action, button);
    }
  } catch (error) {
    showMessage(error.message, true);
  }
}

async function changePage(pageName) {
  if (!canAccess(pageName)) return;
  appState.currentPage = pageName;
  appState.searchText = "";
  renderWorkspace();
  await refreshPageData();
}

// Each data-action attribute in the HTML has a matching case here.
async function handleAction(action, button) {
  const recordId = Number(button.dataset.id);
  switch (action) {
    case "close":
      closeDialog();
      break;
    case "activity":
      openRequestHistory();
      break;
    case "sample":
      startSampleMode();
      break;
    case "live":
      resetSession();
      appState.requestHistory = [];
      renderLogin();
      break;
    case "logout":
      await signOut();
      break;
    case "refresh":
      await refreshPageData();
      break;
    case "password":
      openPasswordForm();
      break;
    case "clinical-physicians":
      await openPhysicianDirectory();
      break;
    case "clinical-add-physician":
      openPhysicianForm();
      break;
    case "clinical-order":
      openPhysicianOrderForm();
      break;
    case "clinical-orders":
      openFindOrders();
      break;
    case "clinical-sample":
      openSampleCollection();
      break;
    case "clinical-barcode":
      openBarcodeIssuance();
      break;
    case "clinical-history":
      openPatientLabHistory();
      break;
    case "clinical-lab":
      await openLaboratoryProfile();
      break;
    case "pos-new":
      openPurchaseForm();
      break;
    case "pos-open":
      openPurchaseReceiptForm();
      break;
    case "pos-add":
      addPurchaseLine();
      break;
    case "pos-remove":
      if (document.getElementById("purchase-lines").children.length > 1) {
        button.closest(".pos-line").remove();
        resetPurchaseSignature();
      }
      break;
    case "pos-check":
      await checkPurchaseLine(button);
      break;
    case "pos-print":
      window.print();
      break;
    case "report-financial":
    case "report-inventory":
    case "report-audit":
    case "report-test-activity":
      openReportingPeriod(action.slice("report-".length));
      break;
    case "report-payment":
      openTestPaymentForm();
      break;
    case "report-audit-page":
      await loadReportingView("audit", new URLSearchParams({
        start: button.dataset.start, end: button.dataset.end, offset: button.dataset.offset,
      }));
      break;
    case "operations-report":
      openOperationalReport();
      break;
    case "operations-result":
      openResultReceiptForm();
      break;
    case "operations-maintenance":
      openMachineMaintenanceForm();
      break;
    case "notifications":
      await openNotifications();
      break;
    case "record-new":
      openPatientRecordForm();
      break;
    case "record-edit":
      openPatientRecordForm(await sendRequest("GET", "/api/patient-records/" + recordId));
      break;
    case "record-delete":
      openDeletePatientRecord(recordId);
      break;
    case "order":
      openSupplyOrderForm(recordId);
      break;
    case "patient-new":
      openPatientForm();
      break;
    case "patient-edit":
      const patient = await sendRequest("GET", "/api/patients/" + recordId);
      openPatientForm(patient);
      break;
    case "patient-view":
      await openRecordDetails("patient-view", recordId);
      break;
    case "item-new":
      openMaterialForm();
      break;
    case "receive":
      openInventoryForm(recordId, "receive");
      break;
    case "remove":
      openInventoryForm(recordId, "remove");
      break;
    case "history":
      await openRecordDetails("history", recordId);
      break;
    case "consumption":
      await openRecordDetails("consumption", recordId);
      break;
    case "staff-new":
      openStaffForm(false);
      break;
    case "account-new":
      openStaffForm(true);
      break;
    case "unlock":
      openUnlockForm(recordId);
      break;
    case "definition-new":
      openAssayForm();
      break;
    case "run-new":
      openNewRunForm();
      break;
    case "run-start":
      openStartRunForm(recordId);
      break;
    case "material-add":
      document
        .getElementById("materials")
        .insertAdjacentHTML("beforeend", createMaterialRow());
      break;
    case "material-remove":
      if (document.querySelectorAll(".material").length > 1) {
        button.closest(".material").remove();
      }
      break;
  }
}

async function signIn(form) {
  const credentials = {
    email: form.elements.email.value,
    password: form.elements.password.value,
  };
  appState.requestHistory = [];
  const session = await sendRequest("POST", "/api/auth/login", credentials);
  appState.accessToken = session.access_token;
  passwordChangeRequired = session.password_change_required;
  sessionStorage.setItem("clms.token", appState.accessToken);
  sessionStorage.setItem(
    "clms.password-required",
    String(passwordChangeRequired),
  );

  appState.currentUser = await sendRequest("GET", "/api/auth/me");
  appState.currentPage = "overview";
  renderWorkspace();
  if (passwordChangeRequired) {
    openPasswordForm(true);
  } else {
    await refreshPageData();
  }
}

async function signOut() {
  if (!appState.sampleMode) {
    try {
      await sendRequest("POST", "/api/auth/logout");
    } catch (error) {
      showMessage(error.message, true);
    }
  }
  resetSession();
  appState.requestHistory = [];
  renderLogin();
}

async function handlePageForm(event) {
  event.preventDefault();
  const form = event.target;
  const formId = form.getAttribute("id");
  const submitButton = form.querySelector('button[type="submit"]');

  if (submitButton.disabled) return;
  submitButton.disabled = true;

  try {
    if (formId === "login-form") {
      await signIn(form);
    } else if (formId === "find-run") {
      const runId = Number(form.elements.id.value);
      const run = await sendRequest(
        "GET",
        "/api/lab-tests/runs/" + runId,
      );
      rememberTestRun(run);
      renderPage();
    } else if (formId === "find-record") {
      const record = await sendRequest(
        "GET",
        "/api/patient-records/" + Number(form.elements.id.value),
      );
      rememberPatientRecord(record);
      renderPage();
    }
  } catch (error) {
    if (formId === "login-form") {
      resetSession();
      renderLogin(error.message);
    } else {
      showMessage(error.message, true);
    }
  } finally {
    submitButton.disabled = false;
  }
}

async function handleDialogForm(event) {
  event.preventDefault();
  if (!currentFormHandler) return;
  const form = event.target;
  const submitButton = form.querySelector('button[type="submit"]');
  if (submitButton.disabled) return;
  submitButton.disabled = true;
  try {
    await currentFormHandler(form);
  } catch (error) {
    const errorBox = document.getElementById("form-error");
    if (errorBox) {
      errorBox.className = "error";
      errorBox.textContent = error.message;
    } else {
      showMessage(error.message, true);
    }
  } finally {
    submitButton.disabled = false;
  }
}

function handleSearch(event) {
  if (event.target.id !== "search") return;
  const cursorPosition = event.target.selectionStart;
  appState.searchText = event.target.value;
  renderPage();
  const input = document.getElementById("search");
  input.focus();
  input.setSelectionRange(cursorPosition, cursorPosition);
}

function togglePatientLoginFields(event) {
  if (event.target.id !== "linked-login") return;
  const fields = document.getElementById("linked-fields");
  fields.hidden = !event.target.checked;
  for (const input of fields.querySelectorAll("input")) {
    input.required = event.target.checked;
  }
}

function handleDialogKeyboard(event) {
  if (!overlay.innerHTML) return;
  const passwordChangeIsRequired = overlay.querySelector("[data-required]");
  if (event.key === "Escape" && !passwordChangeIsRequired) closeDialog();
  if (event.key !== "Tab") return;

  // Keep keyboard focus inside an open dialog instead of behind it.
  const controls = Array.from(
    overlay.querySelectorAll(
      "button:not(:disabled), input, select, textarea, summary",
    ),
  );
  const visibleControls = controls.filter(
    (element) => element.getClientRects().length > 0,
  );
  const first = visibleControls[0];
  const last = visibleControls[visibleControls.length - 1];
  if (event.shiftKey && document.activeElement === first) {
    event.preventDefault();
    last?.focus();
  } else if (!event.shiftKey && document.activeElement === last) {
    event.preventDefault();
    first?.focus();
  }
}

// Event listeners are attached once. data-action still works after a screen redraw.
app.addEventListener("click", handleButtonClick);
app.addEventListener("submit", handlePageForm);
app.addEventListener("input", handleSearch);
overlay.addEventListener("click", handleButtonClick);
overlay.addEventListener("submit", handleDialogForm);
overlay.addEventListener("change", togglePatientLoginFields);
overlay.addEventListener("input", (event) => {
  if (event.target.closest("#purchase-lines") || event.target.id === "pos-method") resetPurchaseSignature();
});
overlay.addEventListener("click", function (event) {
  if (event.target.matches("[data-dismiss]")) closeDialog();
});
document.addEventListener("keydown", handleDialogKeyboard);

async function startApp() {
  renderLogin();
  if (appState.accessToken) {
    try {
      appState.currentUser = await sendRequest("GET", "/api/auth/me");
      renderWorkspace();
      if (passwordChangeRequired) openPasswordForm(true);
      else await refreshPageData();
    } catch {
      resetSession();
      renderLogin("Please sign in to continue.");
    }
  }
  checkApiConnection();
}
startApp();
