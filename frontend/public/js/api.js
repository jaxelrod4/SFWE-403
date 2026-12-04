// All live HTTP requests go through this file.
// The backend still decides whether a user is allowed to perform an action.

function hideSecrets(value) {
  if (Array.isArray(value)) {
    return value.map(hideSecrets);
  }
  if (value !== null && typeof value === "object") {
    const safeCopy = {};
    for (const key of Object.keys(value)) {
      const name = key.toLowerCase();
      if (name.includes("password") || name.includes("token")) {
        safeCopy[key] = "[redacted]";
      } else {
        safeCopy[key] = hideSecrets(value[key]);
      }
    }
    return safeCopy;
  }
  return value;
}

function getErrorMessage(responseData) {
  // FastAPI uses a list of errors when individual form fields are invalid.
  if (Array.isArray(responseData?.detail)) {
    const messages = [];
    for (const error of responseData.detail) {
      const field = error.loc.filter((part) => part !== "body").join(" → ");
      messages.push(field + ": " + error.msg);
    }
    return messages.join("; ");
  }
  if (typeof responseData?.detail === "string") {
    return responseData.detail;
  }
  return "The request could not be completed.";
}

function resetSession() {
  sessionStorage.removeItem("clms.token");
  sessionStorage.removeItem("clms.password-required");
  appState.accessToken = null;
  appState.currentUser = null;
  appState.sampleMode = false;
  appState.currentPage = "overview";
  appState.patients = [];
  appState.inventoryItems = [];
  appState.availability = [];
  appState.patientRecords = [];
  appState.supplyOrders = [];
  appState.staffMembers = [];
  appState.accounts = [];
  appState.testDefinitions = [];
  appState.testRuns = [];
  appState.searchText = "";
  passwordChangeRequired = false;
  closeDialog();
}

async function sendRequest(method, path, requestData, expectsPng = false) {
  const startTime = performance.now();
  const wasSampleRequest = appState.sampleMode;
  const restricted = path.startsWith("/api/purchases/") || path.startsWith("/api/samples/")
    || path.startsWith("/api/physician-orders/") || path.includes("/lab-history")
    || path.startsWith("/api/reports/test-activity?");
  let status = 0;
  let responseData = null;

  try {
    if (wasSampleRequest) {
      // Sample mode does not call fetch or change the real database.
      const sampleResponse = getSampleResponse(method, path, requestData);
      status = sampleResponse.status;
      responseData = sampleResponse.data;
    } else {
      const headers = {};
      const options = { method: method, headers: headers };

      if (appState.accessToken) {
        headers.Authorization = "Bearer " + appState.accessToken;
      }
      if (requestData !== undefined) {
        headers["Content-Type"] = "application/json";
        options.body = JSON.stringify(requestData);
      }

      // Stop waiting after 15 seconds if the backend cannot respond.
      const controller = new AbortController();
      const timeout = setTimeout(() => controller.abort(), 15000);
      options.signal = controller.signal;
      try {
        const response = await fetch(path, options);
        status = response.status;
        if (expectsPng && response.ok) {
          if (response.headers.get("content-type")?.split(";")[0] !== "image/png") {
            throw new Error("The API returned an unexpected barcode format.");
          }
          appState.apiConnected = true;
          return await response.blob();
        }
        const text = await response.text();
        if (text) {
          try {
            responseData = JSON.parse(text);
          } catch {
            responseData = {
              detail: "The server returned an unexpected response.",
            };
          }
        }
        appState.apiConnected = status !== 502;
      } finally {
        clearTimeout(timeout);
      }
    }

    if (status < 200 || status >= 300) {
      // A wrong current password also returns 401; that should not end a valid session.
      if (
        status === 401 &&
        path !== "/api/auth/login" &&
        path !== "/api/auth/change-password"
      ) {
        resetSession();
        renderLogin("Your session has ended. Please sign in again.");
      }
      throw new Error(getErrorMessage(responseData));
    }
    return responseData;
  } catch (error) {
    if (status === 0) {
      appState.apiConnected = false;
      responseData = {
        detail: "Cannot reach the API. Check that the backend is running.",
      };
      throw new Error(responseData.detail);
    }
    throw error;
  } finally {
    // Keep only a small, redacted history for the presentation panel.
    appState.requestHistory.unshift({
      method: method,
      path: path,
      status: status,
      body: restricted ? undefined : hideSecrets(requestData),
      data: restricted ? "[Restricted response]" : hideSecrets(responseData),
      ms: Math.round(performance.now() - startTime),
      sample: wasSampleRequest,
      time: new Date().toLocaleTimeString(),
    });
    appState.requestHistory = appState.requestHistory.slice(0, 40);
    const connectionBadge = document.getElementById("connection");
    if (connectionBadge) connectionBadge.outerHTML = renderConnectionStatus();
  }
}

async function checkApiConnection() {
  if (appState.sampleMode) return;
  try {
    const response = await fetch("/db-check", {
      signal: AbortSignal.timeout(5000),
    });
    appState.apiConnected = response.ok;
  } catch {
    appState.apiConnected = false;
  }
  const badge = document.getElementById("connection");
  if (badge) badge.outerHTML = renderConnectionStatus();
}

async function refreshPageData() {
  appState.loading = true;
  renderPage();
  const page = appState.currentPage;

  try {
    appState.currentUser = await sendRequest("GET", "/api/auth/me");
    if (isLabStaff() && (page === "overview" || page === "patients")) {
      appState.patients = await sendRequest("GET", "/api/patients/");
    }
    if (isLabStaff() && page === "records") {
      for (const record of [...appState.patientRecords]) {
        try {
          rememberPatientRecord(await sendRequest("GET", "/api/patient-records/" + record.id));
        } catch (error) {
          const lastRequest = appState.requestHistory[0];
          if (lastRequest.status !== 404) throw error;
          appState.patientRecords = appState.patientRecords.filter((item) => item.id !== record.id);
        }
      }
    }
    if (isManager()) {
      if (page === "overview" || page === "inventory" || page === "tests") {
        appState.inventoryItems = await sendRequest("GET", "/api/inventory/");
        appState.availability = await sendRequest("GET", "/api/inventory/availability");
      }
      if (page === "overview" || page === "access") {
        appState.staffMembers = await sendRequest("GET", "/api/staff/");
      }
      if (page === "access") {
        appState.accounts = await sendRequest("GET", "/api/accounts/");
      }
      if (page === "tests") {
        for (let index = 0; index < appState.testRuns.length; index++) {
          const runId = appState.testRuns[index].id;
          appState.testRuns[index] = await sendRequest(
            "GET",
            "/api/lab-tests/runs/" + runId,
          );
        }
      }
    }
  } catch (error) {
    showMessage(error.message, true);
  } finally {
    appState.loading = false;
    if (appState.currentUser) renderPage();
  }
}
