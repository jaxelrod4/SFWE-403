// AI assistance: OpenAI ChatGPT (https://chatgpt.com/) helped draft portions of the browser checkout and receipt workflow.

function getPurchasesHtml() {
  return renderHeading("Point of sale", "Record a simulated purchase and print its receipt.",
    renderButton("pos-new", "New purchase") + renderButton("pos-open", "Open receipt", "arrow", true),
    "TEST PURCHASES");
}

function resetPurchaseSignature() {
  document.querySelector("#modal-form [name=signature_confirmed]").checked = false;
}

function addPurchaseLine() {
  const lines = document.getElementById("purchase-lines");
  if (lines.children.length >= 30) return;
  const id = Number(lines.dataset.next);
  lines.dataset.next = id + 1;
  resetPurchaseSignature();
  lines.insertAdjacentHTML("beforeend", `
    <fieldset class="pos-line">
      <legend>Test item</legend>
      <div class="form-grid">
        ${createInput("run_" + id, "Run ID", "number", "", true, 'min="1" step="1" data-pos-run')}
        ${createInput("amount_" + id, "Price (USD)", "number", "", true, 'min="0.01" max="9999999999.99" step="0.01" data-pos-amount')}
      </div>
      <div class="page-actions">
        <button type="button" class="button secondary" data-action="pos-check">Look up test</button>
        <button type="button" class="button secondary" data-action="pos-remove">Remove item</button>
      </div>
      <p data-pos-label aria-live="polite">Enter and look up a run ID.</p>
    </fieldset>`);
}

async function checkPurchaseLine(button) {
  const line = button.closest(".pos-line");
  const input = line.querySelector("[data-pos-run]");
  if (!input.reportValidity()) return;
  const runId = input.valueAsNumber;
  const run = await sendRequest("GET", "/api/purchases/runs/" + runId);
  if (input.valueAsNumber !== runId) return;
  line.dataset.checkedRun = runId;
  line.querySelector("[data-pos-label]").textContent = run.test_name +
    (run.sample_number ? " · Specimen " + run.sample_number : " · Specimen pending or unlinked");
}

function openPurchaseForm() {
  // Reuse the ID if the same form submission must be retried.
  const requestId = crypto.randomUUID();
  showDialog("New test purchase", "Classroom simulation. Select a payment method for the receipt.",
    '<div id="purchase-lines" data-next="1"></div>' +
    '<button type="button" class="button secondary" data-action="pos-add">Add test item</button>' +
    '<div class="field"><label for="pos-method">Payment method</label>' +
    '<select id="pos-method" name="method"><option value="cash">Cash</option>' +
    '<option value="debit">Debit</option><option value="credit">Credit</option></select></div>' +
    createInput("signature_name", "Customer signature (type full name)", "text", "", true, 'maxlength="120" autocomplete="off"') +
    '<div class="field"><label><input type="checkbox" name="signature_confirmed" required> ' +
    'I sign for all tests and specimens listed in this purchase.</label></div>' +
    renderFormButtons("Record simulated purchase"),
    async (form) => {
      const items = Array.from(form.querySelectorAll(".pos-line"), (line) => {
        const runId = line.querySelector("[data-pos-run]").valueAsNumber;
        if (Number(line.dataset.checkedRun) !== runId) {
          throw new Error("Look up each test before recording the purchase.");
        }
        return { run_id: runId, amount: line.querySelector("[data-pos-amount]").value };
      });
      if (new Set(items.map((item) => item.run_id)).size !== items.length) {
        throw new Error("Add each test run only once.");
      }
      const receipt = await sendRequest("POST", "/api/purchases/", {
        request_id: requestId,
        items,
        method: form.elements.method.value,
        signature_name: form.elements.signature_name.value,
        signature_confirmed: form.elements.signature_confirmed.checked,
      });
      closeDialog();
      showPurchaseReceipt(receipt);
    }, true);
  addPurchaseLine();
}

function openPurchaseReceiptForm() {
  showDialog("Open receipt", "Enter the receipt number from a recorded purchase.",
    createInput("purchase_id", "Receipt number", "number", "", true, 'min="1" step="1"') +
    renderFormButtons("Open receipt"),
    async (form) => {
      const receipt = await sendRequest("GET", "/api/purchases/" + form.elements.purchase_id.valueAsNumber);
      closeDialog();
      showPurchaseReceipt(receipt);
    });
}

function showPurchaseReceipt(receipt) {
  const rows = reportTableRows(receipt.items.map((item) =>
    [item.run_id, item.test_name, item.sample_number, "$" + item.amount]
  ));
  showDialog("Purchase receipt", "Use Print receipt to print or save as PDF.",
    `<section class="pos-receipt">
      <h2>CLMS test purchase #${escapeHtml(receipt.id)}</h2>
      <p>Simulated transaction · ${escapeHtml(reportTime(receipt.created_at))} UTC</p>
      ${renderTable(["Run ID", "Test", "Specimen", "Price (USD)"], rows)}
      <p><strong>Total (USD) $${escapeHtml(receipt.total)}</strong></p>
      <p>Selected payment method: ${escapeHtml(receipt.method)} · Signature recorded</p>
    </section>
    <div class="form-footer"><button type="button" class="button" data-action="pos-print">Print receipt</button></div>`,
    null, true);
}
