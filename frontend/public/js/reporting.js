// AI assistance: OpenAI ChatGPT (https://chatgpt.com/) helped draft portions of the browser report views.

const reportingViews = {
  financial: { title: "Financial report", columns: ["Payment method", "Payments", "Total (USD)"] },
  inventory: { title: "Inventory report", columns: ["Material", "Unit", "Received", "Removed", "Consumed", "Net recorded", "Current on hand", "Current expiry"] },
  audit: { title: "Audit log", columns: ["Time (UTC)", "Account ID", "Action", "Method", "Route", "Resource ID"] },
  "test-activity": { title: "Test activity", columns: ["Run", "Test", "Patient", "Specimen", "Collector", "Collected (UTC)", "Created (UTC)", "Started (UTC)", "Machine", "Result received (UTC)"] },
};

function getReportingHtml() {
  const managerActions = isManager()
    ? renderButton("report-financial", "Financial report", "arrow", true)
      + renderButton("report-inventory", "Inventory report", "arrow", true)
      + renderButton("report-audit", "Audit log", "arrow", true)
    : "";
  const paymentAction = isManager() || appState.currentUser?.role === "cashier"
    ? renderButton("report-payment", "Record test payment", "plus", true)
    : "";
  return renderHeading("Reports and audit", "Choose a report or record a completed test payment.", "", "LAB REPORTS")
    + `<section class="card"><div class="card-head"><div>
       <h2>Reporting tools</h2><p>Report periods use inclusive UTC dates.</p>
       </div><div class="page-actions">
       ${renderButton("report-test-activity", "Test activity", "arrow")}
       ${managerActions}${paymentAction}</div></div></section>`;
}

function openReportingPeriod(kind) {
  const today = new Date().toISOString().slice(0, 10);
  showDialog(reportingViews[kind].title, "Both dates are inclusive and use UTC.",
    '<div class="form-grid">' +
    createInput("start", "Start date", "date", today, true) +
    createInput("end", "End date", "date", today, true) + '</div>' +
    renderFormButtons("Run report"),
    async (form) => {
      const dates = new URLSearchParams(new FormData(form));
      await loadReportingView(kind, dates);
    });
}

function reportTableRows(rows) {
  return rows.map((row) => "<tr>" + row.map((value) =>
    "<td>" + escapeHtml(value ?? "—") + "</td>"
  ).join("") + "</tr>").join("");
}

function reportTime(timestamp) {
  return timestamp ? new Date(timestamp).toISOString().replace("T", " ").slice(0, 19) : null;
}

function actionLabel(action) {
  return action.replaceAll("_", " ");
}

async function loadReportingView(kind, dates) {
  const data = await sendRequest("GET", "/api/reports/" + kind + "?" + dates);
  const { title, columns } = reportingViews[kind];
  let rows = [];
  let summary = "";
  let details = "";
  if (kind === "financial") {
    summary = `<p>Payments: <strong>${data.payment_count}</strong> · Gross receipts:
      <strong>$${escapeHtml(data.gross_receipts)}</strong> · Average payment:
      <strong>${data.average_payment === null ? "—" : "$" + escapeHtml(data.average_payment)}</strong></p>`;
    rows = data.by_method.map((entry) => [entry.method, entry.count, entry.total]);
  } else if (kind === "inventory") {
    summary = "<p>Movement columns cover the selected period. On-hand stock and expiry are current values.</p>";
    rows = data.items.map((item) => [item.name, item.unit, item.received, item.removed, item.consumed,
      item.net_recorded, item.current_quantity, item.expiration_date]);
  } else if (kind === "audit") {
    rows = data.events.map((event) => [reportTime(event.occurred_at), event.actor_id,
      actionLabel(event.action), event.method, event.route, event.resource_id]);
    const paging = [["Previous page", Math.max(0, Number(dates.get("offset")) - 100), Number(dates.get("offset")) > 0],
      ["Next page", data.next_offset, data.next_offset !== null]];
    details = '<div class="form-footer">' + paging.filter(([, , enabled]) => enabled)
      .map(([label, offset]) => `<button class="button secondary" data-action="report-audit-page"
       data-start="${escapeHtml(dates.get("start"))}" data-end="${escapeHtml(dates.get("end"))}"
       data-offset="${offset}">${label}</button>`).join("") + "</div>";
  } else {
    rows = data.runs.map((run) => [run.run_id, run.test_name, run.patient_name, run.sample_number,
      run.collector, reportTime(run.collected_at), reportTime(run.created_at), reportTime(run.started_at),
      run.machine_id, reportTime(run.received_at)]);
    details = "<h3>Manual patient test record activity</h3>" +
      renderTable(["Record", "Test", "Patient", "Action", "Time (UTC)", "Account ID"],
        reportTableRows(data.record_events.map((event) => [event.record_id, event.test_name, event.patient_name,
          actionLabel(event.action), reportTime(event.occurred_at), event.actor_id])), "No manual record changes");
  }
  closeDialog();
  showDialog(title, `${escapeHtml(dates.get("start"))} through ${escapeHtml(dates.get("end"))} (UTC)`,
    summary + renderTable(columns, reportTableRows(rows), "No matching records", "Try another date range.") + details,
    null, true);
}

function openTestPaymentForm() {
  showDialog("Record test payment", "Enter a payment already received for a test run. Use your local time.",
    '<div class="form-grid">' +
    createInput("run_id", "Test run ID", "number", "", true, 'min="1" step="1"') +
    createInput("amount", "Amount (USD)", "number", "", true, 'min="0.01" max="9999999999.99" step="0.01"') +
    '<div class="field"><label for="payment-method">Payment method</label>' +
    '<select id="payment-method" name="method"><option value="cash">Cash</option>' +
    '<option value="debit">Debit</option><option value="credit">Credit</option></select></div>' +
    createInput("paid_at", "Payment received", "datetime-local", "", true, 'step="1"') +
    '</div>' + renderFormButtons("Record payment"),
    async (form) => {
      const f = form.elements;
      await sendRequest("PUT", "/api/reports/payments/" + f.run_id.valueAsNumber, {
        amount: f.amount.value, method: f.method.value, paid_at: new Date(f.paid_at.value).toISOString(),
      });
      closeDialog();
      showMessage("Payment recorded.");
    });
}
