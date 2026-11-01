// New MVP features use the same forms, request helper, and table layout.
function renderAvailability(itemId) {
  const result = appState.availability.find((item) => item.id === itemId);
  if (!result) return '<span class="pill neutral">Not checked</span>';
  const label = result.is_expired ? "Expired" : result.is_available ? "Available" : "Out of stock";
  return `<span class="pill ${result.is_available ? "" : "pending"}">${label}</span>`;
}

function getSupplyOrdersHtml() {
  const rows = appState.supplyOrders.map((order) => `<tr>
    <td>#${order.id}</td><td>Material #${order.inventory_item_id}</td>
    <td>${formatQuantity(order.quantity)}</td><td>${escapeHtml(order.status)}</td>
    <td>${formatDate(order.created_at)}</td></tr>`).join("");
  return `<section class="card"><div class="card-head"><div><h2>Supply orders</h2>
    <p>Orders created in this browser session. Ordering does not receive stock.</p></div></div>
    ${renderTable(["Order", "Material", "Quantity", "Status", "Created"], rows, "No orders in this session")}</section>`;
}

function openSupplyOrderForm(itemId) {
  const item = appState.inventoryItems.find((item) => item.id === itemId);
  showDialog("Order supplies", escapeHtml(item.name),
    createInput("quantity", "Quantity to order", "number", "", true, 'min="0.001" max="999999999.999" step="0.001"') +
    '<p class="note">This records an order. Use Receive after the delivery arrives.</p>' + renderFormButtons("Place order"),
    async function saveSupplyOrder(form) {
      const order = await sendRequest("POST", "/api/inventory/orders", {
        inventory_item_id: itemId, quantity: form.elements.quantity.value,
      });
      appState.supplyOrders.unshift(order);
      closeDialog();
      renderPage();
      showMessage("Supply order #" + order.id + " recorded. Stock has not changed.");
    });
}

function rememberPatientRecord(record) {
  appState.patientRecords = appState.patientRecords.filter((item) => item.id !== record.id);
  appState.patientRecords.unshift(record);
}

function getPatientRecordsHtml(refreshButton) {
  const rows = filterRecords(appState.patientRecords).map((record) => `<tr>
    <td>#${record.id}</td><td>Patient #${record.patient_id}</td>
    <td>${escapeHtml(record.test_type)}</td><td>${formatDate(record.test_date)}</td>
    <td>${escapeHtml(record.result || "—")}</td><td>${escapeHtml(record.status)}</td>
    <td><div class="row-actions"><button data-action="record-edit" data-id="${record.id}">View / edit</button>
    ${isManager() ? `<button data-action="record-delete" data-id="${record.id}">Delete record</button>` : ""}</div></td></tr>`).join("");
  return renderHeading("Patient test records", "Create results, update their status, and remove records from normal access.",
    refreshButton + renderButton("record-new", "New test record"), "PATIENT RECORDS") +
    `<section class="card"><div class="card-head"><div><h2>Open a record</h2><p>Records created or opened in this browser session.</p></div>
    <form id="find-record" class="inline-form">${createInput("id", "Record ID", "number", "", true, 'min="1" step="1"')}
    <button type="submit" class="button secondary">Open record</button></form></div>
    ${renderTable(["Record", "Patient", "Test", "Date", "Result", "Status", "Actions"], rows, "No records opened", "Create a test record or open a known record ID.")}
    <div class="table-bottom"><span>Deleting a test record keeps the patient profile.</span><span>Manager deletion only</span></div></section>`;
}

function openPatientRecordForm(record = null) {
  const editing = record !== null;
  const data = record || {};
  showDialog(editing ? "Update test record" : "New patient test record", "Patient profiles and test records are separate.",
    '<div class="form-grid">' +
    createInput("patient_id", "Patient ID", "number", data.patient_id, true, editing ? 'readonly' : 'min="1" step="1"') +
    createInput("test_type", "Test type", "text", data.test_type, true) +
    createInput("test_date", "Test date", "date", data.test_date, true) +
    createInput("status", "Status", "text", data.status || "Pending", true) +
    createInput("result", "Result", "text", data.result) + '</div>' +
    renderFormButtons(editing ? "Update record" : "Create record"),
    async function savePatientRecord(form) {
      const body = {test_type: form.elements.test_type.value, test_date: form.elements.test_date.value,
        status: form.elements.status.value, result: form.elements.result.value || null};
      if (!editing) body.patient_id = Number(form.elements.patient_id.value);
      const saved = await sendRequest(editing ? "PATCH" : "POST", "/api/patient-records/" + (editing ? record.id : ""), body);
      rememberPatientRecord(saved);
      closeDialog();
      renderPage();
      showMessage("Test record #" + saved.id + " saved.");
    }, true);
}

function openDeletePatientRecord(recordId) {
  showDialog("Delete test record #" + recordId + "?", "The patient profile stays in the system.",
    '<p class="note">The backend keeps this record for retention but hides it from normal viewing and editing. This screen has no restore action.</p>' + renderFormButtons("Delete test record"),
    async function deletePatientRecord() {
      await sendRequest("DELETE", "/api/patient-records/" + recordId);
      appState.patientRecords = appState.patientRecords.filter((record) => record.id !== recordId);
      closeDialog();
      renderPage();
      showMessage("Test record hidden. Its patient profile remains.");
    });
}

async function openNotifications() {
  const account = await sendRequest("GET", "/api/accounts/" + appState.currentUser.id);
  const notifications = account.notifications || [];
  const rows = [...notifications].reverse().map((notice) => `<tr>
    <td>${escapeHtml(notice.notification_type)}</td><td style="white-space:normal">${escapeHtml(notice.msg)}</td>
    <td>${formatDate(notice.created_at)}</td></tr>`).join("");
  showDialog("Notifications", "Saved messages for your account. Close and reopen to refresh.",
    '<p class="note">Low-stock messages appear when a removal crosses below 20% of capacity. Expiry messages are checked at backend startup and daily at 6 AM Phoenix time. Messages stay visible; there is no mark-as-read control.</p>' +
    renderTable(["Type", "Message", "Created"], rows, "No notifications yet"), null, true);
}
